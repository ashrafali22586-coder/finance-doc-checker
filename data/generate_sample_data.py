"""Generate fake sample data for the Finance Document Processing & Exception Checker.

All names, vendors and IDs are made up. Some rows are wrong on purpose so the
rule checks have something to catch. Every planted error is listed in
data/EXPECTED_ERRORS.md, which this script also writes.

Run:  python data/generate_sample_data.py
"""

import csv
from datetime import datetime, timedelta
from pathlib import Path

DATA_DIR = Path(__file__).parent
FULL_LOAN_DOCS = ["application_form", "id_proof", "kyc", "agreement"]
FULL_MORTGAGE_DOCS = ["id_proof", "income_proof", "bank_statements", "property_papers"]

expected = {"Invoice": [], "Loan": [], "Mortgage": []}


def write_csv(name, fieldnames, rows):
    with open(DATA_DIR / name, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def timestamps(start, i, slow_hours=None):
    """received_at / processed_at. Normal items take 2-20 hours; slow ones breach the 24h SLA."""
    received = start + timedelta(hours=7 * i)
    hours = slow_hours if slow_hours else 2 + (i * 5) % 19
    processed = received + timedelta(hours=hours)
    fmt = "%Y-%m-%d %H:%M"
    return received.strftime(fmt), processed.strftime(fmt)


def emi(principal, annual_rate, months):
    r = annual_rate / 12 / 100
    return principal * r * (1 + r) ** months / ((1 + r) ** months - 1)


# ---------------------------------------------------------------- vendors
vendors = [
    ("V001", "Brightline Office Supplies"), ("V002", "Northgate Logistics"),
    ("V003", "Kaveri Tech Traders"), ("V004", "Bluepeak Stationery"),
    ("V005", "Silverleaf Facilities"), ("V006", "Redstone Hardware"),
    ("V007", "Greenfield Catering"), ("V008", "Oakwood IT Services"),
]
write_csv("vendors.csv", ["vendor_id", "vendor_name"],
          [{"vendor_id": v, "vendor_name": n} for v, n in vendors])

# ---------------------------------------------------------------- purchase orders + GRNs
items = [("Laptop", 52000), ("Printer paper (box)", 450), ("Office chair", 6800),
         ("Monitor 24in", 11500), ("Toner cartridge", 3200), ("Network switch", 8900),
         ("Desk lamp", 1250), ("Whiteboard", 2700)]
pos, grns = [], []
for i in range(25):
    po_no = f"PO{1001 + i}"
    item, price = items[i % len(items)]
    qty = 2 + (i * 3) % 18
    pos.append({"po_no": po_no, "vendor_id": vendors[i % 8][0], "item": item,
                "qty": qty, "unit_price": price})
    if po_no == "PO1020":
        continue  # no goods receipt recorded
    qty_received = qty - 1 if po_no == "PO1007" else qty  # short delivery
    grn_date = datetime(2026, 10, 1) + timedelta(days=i)
    grns.append({"grn_no": f"GRN{5001 + i}", "po_no": po_no,
                 "qty_received": qty_received, "date": grn_date.strftime("%Y-%m-%d")})

write_csv("purchase_orders.csv", ["po_no", "vendor_id", "item", "qty", "unit_price"], pos)
write_csv("goods_receipts.csv", ["grn_no", "po_no", "qty_received", "date"], grns)

# ---------------------------------------------------------------- invoices
inv_start = datetime(2026, 10, 3, 9, 0)
invoices = []
for i, po in enumerate(pos[:24]):
    inv_no = f"INV-{2001 + i}"
    qty, amount = po["qty"], po["qty"] * po["unit_price"]
    vendor_id, po_no = po["vendor_id"], po["po_no"]
    # Invoice is dated the day before it reaches the AP team
    inv_date = (inv_start + timedelta(hours=7 * i) - timedelta(days=1)).strftime("%Y-%m-%d")
    slow = None

    if inv_no == "INV-2004":
        amount += 1500
        expected["Invoice"].append((inv_no, "3-way match", "Amount is 1500 more than PO qty x unit price"))
    elif inv_no == "INV-2007":
        expected["Invoice"].append((inv_no, "3-way match", "GRN shows 1 fewer unit received than invoiced (short delivery)"))
    elif inv_no == "INV-2011":
        qty += 3
        amount = qty * po["unit_price"]
        expected["Invoice"].append((inv_no, "3-way match", "Invoice qty is 3 more than PO and GRN qty"))
    elif inv_no == "INV-2019":
        # Same vendor + amount + date as INV-2018, different invoice number
        prev = invoices[-1]
        vendor_id, po_no, qty, amount, inv_date = (prev["vendor_id"], prev["po_no"],
                                                   prev["qty"], prev["amount"], prev["invoice_date"])
        expected["Invoice"].append((inv_no, "Duplicate", "Same vendor, amount and date as INV-2018"))
    elif inv_no == "INV-2020":
        expected["Invoice"].append((inv_no, "3-way match", "No goods receipt (GRN) exists for PO1020"))
    elif inv_no == "INV-2022":
        vendor_id = "V099"
        expected["Invoice"].append((inv_no, "Unknown vendor", "Vendor V099 is not in vendors.csv"))
    elif inv_no == "INV-2023":
        po_no = "PO9999"
        expected["Invoice"].append((inv_no, "Missing PO", "PO9999 does not exist"))

    if inv_no in ("INV-2003", "INV-2016"):
        slow = 30 if inv_no == "INV-2003" else 41
        expected["Invoice"].append((inv_no, "SLA breach", f"Processed in {slow} hours (target 24h)"))

    received, processed = timestamps(inv_start, i, slow)
    invoices.append({"invoice_no": inv_no, "vendor_id": vendor_id, "po_no": po_no, "qty": qty,
                     "amount": amount, "invoice_date": inv_date,
                     "received_at": received, "processed_at": processed})

# Row 25: the same invoice INV-2014 submitted a second time
dup = dict(invoices[13])
dup["received_at"], dup["processed_at"] = timestamps(inv_start, 24)
invoices.append(dup)
expected["Invoice"].append(("INV-2014", "Duplicate", "Same vendor + invoice number appears twice (rows 14 and 25)"))

write_csv("invoices.csv", list(invoices[0].keys()), invoices)

# ---------------------------------------------------------------- loans
first = ["Arjun", "Meera", "Karthik", "Divya", "Rahul", "Sneha", "Vikram", "Anitha", "Suresh",
         "Priya", "Manoj", "Lakshmi", "Ravi", "Kavya", "Naveen", "Deepa", "Ajay", "Revathi",
         "Gokul", "Nithya", "Harish", "Swathi", "Prakash", "Janani", "Sanjay"]
last = ["Kumar", "Raman", "Iyer", "Nair", "Menon", "Pillai", "Reddy", "Rao", "Shetty", "Das"]
loan_start = datetime(2026, 10, 5, 10, 0)
loans = []
for i in range(25):
    loan_id = f"L{3001 + i}"
    docs = list(FULL_LOAN_DOCS)
    kyc_id = f"{'ABCDEFGHJK'[i % 10]}{'PQRSTUVWXY'[(i * 3) % 10]}{40000000 + i * 137911}"
    rate = round(8.5 + (i * 0.37) % 7, 2)
    slow = None

    if loan_id == "L3004":
        docs.remove("agreement")
        expected["Loan"].append((loan_id, "Mandatory documents", "Missing: agreement"))
    elif loan_id == "L3009":
        kyc_id = ""
        expected["Loan"].append((loan_id, "KYC", "KYC id is empty"))
    elif loan_id == "L3012":
        kyc_id = "12AB34"
        expected["Loan"].append((loan_id, "KYC", "KYC id '12AB34' is not in the format 2 letters + 8 digits"))
    elif loan_id == "L3016":
        rate = 21.5
        expected["Loan"].append((loan_id, "Interest rate", "21.5% is above the 18% maximum"))
    elif loan_id == "L3020":
        rate = 5.0
        expected["Loan"].append((loan_id, "Interest rate", "5.0% is below the 7% minimum"))
    elif loan_id == "L3023":
        docs = ["application_form", "agreement"]
        expected["Loan"].append((loan_id, "Mandatory documents", "Missing: id_proof, kyc"))

    if loan_id in ("L3007", "L3018"):
        slow = 28 if loan_id == "L3007" else 52
        expected["Loan"].append((loan_id, "SLA breach", f"Processed in {slow} hours (target 24h)"))

    received, processed = timestamps(loan_start, i, slow)
    loans.append({"loan_id": loan_id, "borrower": f"{first[i]} {last[i % 10]}",
                  "amount": 100000 + (i * 47000) % 900000, "interest_rate": rate,
                  "tenure_months": [12, 24, 36, 48, 60][i % 5], "kyc_id": kyc_id,
                  "documents_received": ";".join(docs),
                  "received_at": received, "processed_at": processed})
write_csv("loans.csv", list(loans[0].keys()), loans)

# ---------------------------------------------------------------- mortgages
mort_start = datetime(2026, 10, 8, 9, 30)
mortgages = []
for i in range(25):
    app_id = f"M{4001 + i}"
    docs = list(FULL_MORTGAGE_DOCS)
    property_value = 4000000 + (i * 650000) % 8000000
    loan_amount = round(property_value * (0.55 + (i % 5) * 0.04), -4)   # LTV 55-71%
    rate = round(8.4 + (i % 4) * 0.25, 2)
    tenure = [180, 240, 300][i % 3]
    income = round(emi(loan_amount, rate, tenure) / (0.25 + (i % 4) * 0.04), -3)  # ratio 25-37%
    slow = None

    if app_id == "M4003":
        loan_amount = round(property_value * 0.86, -4)
        income = round(emi(loan_amount, rate, tenure) / 0.30, -3)
        expected["Mortgage"].append((app_id, "LTV", "Loan is about 86% of property value (limit 80%)"))
    elif app_id == "M4008":
        docs.remove("income_proof")
        expected["Mortgage"].append((app_id, "Document checklist", "Missing: income_proof"))
    elif app_id == "M4013":
        income = round(emi(loan_amount, rate, tenure) / 0.58, -3)
        expected["Mortgage"].append((app_id, "EMI-to-income", "EMI is about 58% of monthly income (limit 50%)"))
    elif app_id == "M4017":
        loan_amount = round(property_value * 0.90, -4)
        income = round(emi(loan_amount, rate, tenure) / 0.30, -3)
        docs.remove("property_papers")
        expected["Mortgage"].append((app_id, "LTV", "Loan is about 90% of property value (limit 80%)"))
        expected["Mortgage"].append((app_id, "Document checklist", "Missing: property_papers"))
    elif app_id == "M4021":
        income = round(emi(loan_amount, rate, tenure) / 0.65, -3)
        expected["Mortgage"].append((app_id, "EMI-to-income", "EMI is about 65% of monthly income (limit 50%)"))

    if app_id in ("M4010", "M4024"):
        slow = 36 if app_id == "M4010" else 26
        expected["Mortgage"].append((app_id, "SLA breach", f"Processed in {slow} hours (target 24h)"))

    # Safety check: rows we did not break on purpose must pass the LTV and EMI rules
    if app_id not in ("M4003", "M4017"):
        assert loan_amount / property_value <= 0.80, app_id
    if app_id not in ("M4013", "M4021"):
        assert emi(loan_amount, rate, tenure) / income <= 0.50, app_id

    received, processed = timestamps(mort_start, i, slow)
    mortgages.append({"app_id": app_id, "applicant": f"{first[-1 - i]} {last[(i + 3) % 10]}",
                      "monthly_income": int(income), "loan_amount": int(loan_amount),
                      "property_value": property_value, "interest_rate": rate,
                      "tenure_months": tenure, "documents_received": ";".join(docs),
                      "received_at": received, "processed_at": processed})
write_csv("mortgages.csv", list(mortgages[0].keys()), mortgages)

# ---------------------------------------------------------------- invoice PDFs (for pdfplumber)


def write_simple_pdf(path, lines):
    """Write a one-page text PDF without any extra library."""
    text_ops = ["BT", "/F1 12 Tf", "72 760 Td", "16 TL"]
    for line in lines:
        safe = line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        text_ops.append(f"({safe}) Tj T*")
    text_ops.append("ET")
    stream = "\n".join(text_ops).encode("latin-1")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for n, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{n} 0 obj\n".encode() + body + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode()
    for off in offsets:
        out += f"{off:010d} 00000 n \n".encode()
    out += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    path.write_bytes(bytes(out))


pdf_dir = DATA_DIR / "invoices"
pdf_dir.mkdir(exist_ok=True)
vendor_names = dict(vendors)
for inv in (invoices[0], invoices[3], invoices[21]):  # INV-2001 (good), INV-2004, INV-2022
    write_simple_pdf(pdf_dir / f"{inv['invoice_no']}.pdf", [
        "TAX INVOICE",
        f"Vendor: {vendor_names.get(inv['vendor_id'], 'Unregistered Supplier')}",
        f"Vendor ID: {inv['vendor_id']}",
        f"Invoice No: {inv['invoice_no']}",
        f"Invoice Date: {inv['invoice_date']}",
        f"PO Number: {inv['po_no']}",
        f"Quantity: {inv['qty']}",
        f"Total Amount: Rs. {inv['amount']:,}",
    ])

# ---------------------------------------------------------------- EXPECTED_ERRORS.md
md = ["# Expected errors in the sample data", "",
      "These rows were made wrong on purpose. A correct run of `python main.py` should flag every one of them",
      "and nothing else. SLA target is 24 hours from received_at to processed_at.", ""]
for kind, file in (("Invoice", "invoices.csv"), ("Loan", "loans.csv"), ("Mortgage", "mortgages.csv")):
    md += [f"## {kind} ({file})", "", "| ID | Rule | Why it is wrong |", "|---|---|---|"]
    md += [f"| {i} | {r} | {w} |" for i, r, w in sorted(expected[kind])]
    md.append("")
rule_errors = sum(1 for k in expected for e in expected[k] if e[1] != "SLA breach")
md.append(f"Total: {rule_errors} rule exceptions + "
          f"{sum(1 for k in expected for e in expected[k] if e[1] == 'SLA breach')} SLA breaches.")
(DATA_DIR / "EXPECTED_ERRORS.md").write_text("\n".join(md) + "\n")

print(f"Wrote {len(vendors)} vendors, {len(pos)} POs, {len(grns)} GRNs, {len(invoices)} invoices, "
      f"{len(loans)} loans, {len(mortgages)} mortgages, 3 invoice PDFs and EXPECTED_ERRORS.md")
