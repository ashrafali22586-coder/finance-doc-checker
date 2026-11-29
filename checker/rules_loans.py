"""Loan checks: mandatory documents, KYC id, interest rate range, EMI calculation."""

import re

from checker.finance_math import emi, exception

MANDATORY_DOCS = ["application_form", "id_proof", "kyc", "agreement"]
KYC_PATTERN = re.compile(r"^[A-Z]{2}\d{8}$")   # 2 capital letters + 8 digits, e.g. AP40000000
MIN_RATE, MAX_RATE = 7.0, 18.0                  # allowed annual interest rate, %


def check_loans(loans):
    """Check every loan application. Returns a list of exception dicts."""
    exceptions = []
    for row, loan in enumerate(loans.to_dict("records"), start=1):
        loan_id = loan["loan_id"]

        def flag(rule, reason):
            exceptions.append(exception(loan_id, "Loan", rule, reason, row))

        # 1. Mandatory documents
        missing = [d for d in MANDATORY_DOCS if d not in loan["documents_received"]]
        if missing:
            flag("Mandatory documents", "Missing: " + ", ".join(missing))

        # 2. KYC id: present and in the right format
        kyc = (loan["kyc_id"] or "").strip()
        if not kyc:
            flag("KYC", "KYC id is empty")
        elif not KYC_PATTERN.match(kyc):
            flag("KYC", f"KYC id '{kyc}' is not 2 letters + 8 digits")

        # 3. Interest rate in the allowed range
        rate = loan["interest_rate"]
        if rate < MIN_RATE:
            flag("Interest rate", f"{rate}% is below the {MIN_RATE:g}% minimum")
        elif rate > MAX_RATE:
            flag("Interest rate", f"{rate}% is above the {MAX_RATE:g}% maximum")

        # 4. Repayment must be calculable (positive amount and tenure)
        if loan["amount"] <= 0 or loan["tenure_months"] <= 0:
            flag("Repayment", "Amount and tenure must both be positive to compute EMI")

    return exceptions


def add_repayment_columns(loans):
    """Return a copy of loans with emi, total_payable and total_interest (for the report)."""
    out = loans.copy()
    out["emi"] = [round(emi(a, r, n), 2) if a > 0 and n > 0 else None
                  for a, r, n in zip(out["amount"], out["interest_rate"], out["tenure_months"])]
    out["total_payable"] = (out["emi"] * out["tenure_months"]).round(2)
    out["total_interest"] = (out["total_payable"] - out["amount"]).round(2)
    return out
