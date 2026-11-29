"""Unit tests for the rule modules, using tiny in-memory tables (one good row, one bad row)."""

import re
from pathlib import Path

import pandas as pd
import pytest

from checker.extract import load_all
from checker.finance_math import emi
from checker.report import build_report, summary_rows
from checker.rules_i2p import check_invoices
from checker.rules_loans import check_loans
from checker.rules_mortgage import check_mortgages

DATA_DIR = Path(__file__).parent.parent / "data"


def rules_hit(exceptions, item_id=None):
    return {e["rule"] for e in exceptions if item_id is None or e["id"] == item_id}


# ------------------------------------------------------------------ finance math

def test_emi_matches_known_value():
    # 1,00,000 at 12% for 12 months -> EMI 8,884.88 (standard textbook value)
    assert emi(100000, 12, 12) == pytest.approx(8884.88, abs=0.01)


def test_emi_zero_interest_is_simple_division():
    assert emi(12000, 0, 12) == 1000


# ------------------------------------------------------------------ invoices

@pytest.fixture
def i2p_masters():
    vendors = pd.DataFrame({"vendor_id": ["V1"], "vendor_name": ["Test Vendor"]})
    pos = pd.DataFrame({"po_no": ["PO1", "PO2"], "vendor_id": ["V1", "V1"],
                        "item": ["Pen", "Ink"], "qty": [10, 5], "unit_price": [100, 40]})
    grns = pd.DataFrame({"grn_no": ["G1", "G2"], "po_no": ["PO1", "PO2"], "qty_received": [10, 4]})
    return pos, grns, vendors


def make_invoices(*rows):
    cols = ["invoice_no", "vendor_id", "po_no", "qty", "amount", "invoice_date"]
    return pd.DataFrame([dict(zip(cols, r)) for r in rows])


def test_clean_invoice_has_no_exceptions(i2p_masters):
    invoices = make_invoices(("I1", "V1", "PO1", 10, 1000, "2026-10-01"))
    assert check_invoices(invoices, *i2p_masters) == []


def test_three_way_match_catches_amount_and_short_delivery(i2p_masters):
    invoices = make_invoices(("I1", "V1", "PO1", 10, 1200, "2026-10-01"),   # overbilled
                             ("I2", "V1", "PO2", 5, 200, "2026-10-02"))     # GRN has only 4
    exc = check_invoices(invoices, *i2p_masters)
    assert rules_hit(exc, "I1") == {"3-way match"}
    assert "GRN qty received 4" in [e for e in exc if e["id"] == "I2"][0]["reason"]


def test_amount_within_rounding_tolerance_passes(i2p_masters):
    invoices = make_invoices(("I1", "V1", "PO1", 10, 1000.6, "2026-10-01"))
    assert check_invoices(invoices, *i2p_masters) == []


def test_duplicate_by_number_flags_only_the_second_copy(i2p_masters):
    row = ("I1", "V1", "PO1", 10, 1000, "2026-10-01")
    exc = check_invoices(make_invoices(row, row), *i2p_masters)
    assert [(e["rule"], e["row"]) for e in exc] == [("Duplicate", 2)]


def test_duplicate_by_vendor_amount_date(i2p_masters):
    invoices = make_invoices(("I1", "V1", "PO1", 10, 1000, "2026-10-01"),
                             ("I9", "V1", "PO1", 10, 1000, "2026-10-01"))
    assert rules_hit(check_invoices(invoices, *i2p_masters), "I9") == {"Duplicate"}


def test_unknown_vendor_and_missing_po(i2p_masters):
    invoices = make_invoices(("I1", "V99", "PO1", 10, 1000, "2026-10-01"),
                             ("I2", "V1", "PO404", 1, 10, "2026-10-02"))
    exc = check_invoices(invoices, *i2p_masters)
    assert rules_hit(exc, "I1") == {"Unknown vendor"}
    assert rules_hit(exc, "I2") == {"Missing PO"}


# ------------------------------------------------------------------ loans

def make_loan(**overrides):
    loan = {"loan_id": "L1", "amount": 200000, "interest_rate": 10.0, "tenure_months": 24,
            "kyc_id": "AB12345678", "documents_received": ["application_form", "id_proof", "kyc", "agreement"]}
    loan.update(overrides)
    return pd.DataFrame([loan])


def test_clean_loan_has_no_exceptions():
    assert check_loans(make_loan()) == []


def test_missing_documents_are_named():
    exc = check_loans(make_loan(documents_received=["application_form"]))
    assert exc[0]["reason"] == "Missing: id_proof, kyc, agreement"


@pytest.mark.parametrize("kyc", ["", "12AB34", "ab12345678", "AB1234567"])
def test_bad_kyc_is_flagged(kyc):
    assert rules_hit(check_loans(make_loan(kyc_id=kyc))) == {"KYC"}


@pytest.mark.parametrize("rate,flagged", [(6.99, True), (7.0, False), (18.0, False), (18.01, True)])
def test_interest_rate_boundaries(rate, flagged):
    assert ("Interest rate" in rules_hit(check_loans(make_loan(interest_rate=rate)))) == flagged


# ------------------------------------------------------------------ mortgages

def make_mortgage(**overrides):
    app = {"app_id": "M1", "monthly_income": 100000, "loan_amount": 3000000, "property_value": 5000000,
           "interest_rate": 8.5, "tenure_months": 240,
           "documents_received": ["id_proof", "income_proof", "bank_statements", "property_papers"]}
    app.update(overrides)
    return pd.DataFrame([app])


def test_clean_mortgage_has_no_exceptions():
    assert check_mortgages(make_mortgage()) == []


@pytest.mark.parametrize("loan,flagged", [(4000000, False), (4010000, True)])   # exactly 80% passes
def test_ltv_limit(loan, flagged):
    exc = check_mortgages(make_mortgage(loan_amount=loan, monthly_income=500000))
    assert ("LTV" in rules_hit(exc)) == flagged


def test_high_emi_to_income_is_flagged():
    # EMI on 30 lakh at 8.5% for 20 years is about 26,035; income 50,000 -> 52%
    exc = check_mortgages(make_mortgage(monthly_income=50000))
    assert rules_hit(exc) == {"EMI-to-income"}


def test_missing_property_papers():
    docs = ["id_proof", "income_proof", "bank_statements"]
    exc = check_mortgages(make_mortgage(documents_received=docs))
    assert exc[0]["reason"] == "Missing: property_papers"


# ------------------------------------------------------------------ report

def test_summary_counts_items_not_exceptions():
    datasets = {"invoices": [1, 2], "loans": [1, 2, 3, 4], "mortgages": [1]}
    exceptions = [{"type": "Loan", "row": 2}, {"type": "Loan", "row": 2}]   # two problems, one loan
    loan = [r for r in summary_rows(exceptions, datasets) if r["type"] == "Loan"][0]
    assert (loan["failed"], loan["exceptions"], loan["accuracy"]) == (1, 2, 0.75)


# ------------------------------------------------------------------ end to end on the sample data

def expected_from_markdown():
    rules, sla = set(), set()
    for line in (DATA_DIR / "EXPECTED_ERRORS.md").read_text().splitlines():
        m = re.match(r"\| ([A-Z]+-?\d+) \| ([^|]+) \|", line)
        if m:
            (sla if m.group(2).strip() == "SLA breach" else rules).add((m.group(1), m.group(2).strip()))
    return rules, sla


def test_sample_data_flags_exactly_the_expected_errors(tmp_path):
    d = load_all(DATA_DIR)
    exc = (check_invoices(d["invoices"], d["purchase_orders"], d["goods_receipts"], d["vendors"])
           + check_loans(d["loans"]) + check_mortgages(d["mortgages"]))
    _, sla = build_report(exc, d, tmp_path / "report.xlsx")

    expected_rules, expected_sla = expected_from_markdown()
    assert {(e["id"], e["rule"]) for e in exc} == expected_rules
    assert {(r["id"], "SLA breach") for r in sla if not r["within_sla"]} == expected_sla
    assert (tmp_path / "report.xlsx").exists()
