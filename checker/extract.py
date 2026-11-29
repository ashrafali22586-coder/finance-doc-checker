"""Read input documents (CSV files and invoice PDFs) into clean Python / pandas data."""

import re
from pathlib import Path

import pandas as pd
import pdfplumber

# Columns read as text so values like "PO1001" or an empty KYC id are kept exactly as written
TEXT_COLUMNS = ["invoice_no", "vendor_id", "po_no", "grn_no", "loan_id", "kyc_id", "app_id",
                "borrower", "applicant", "vendor_name", "item", "documents_received"]
DATE_COLUMNS = ["invoice_date", "date", "received_at", "processed_at"]


def load_csv(path):
    """Load one CSV into a DataFrame.

    - ID and name columns stay as text, and empty cells become "" (not NaN)
    - date / timestamp columns become datetimes
    - documents_received ("a;b;c") becomes a list: ["a", "b", "c"]
    """
    path = Path(path)
    header = pd.read_csv(path, nrows=0).columns
    df = pd.read_csv(path, dtype={c: str for c in TEXT_COLUMNS if c in header},
                     keep_default_na=False)

    for col in DATE_COLUMNS:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce")

    if "documents_received" in df.columns:
        df["documents_received"] = df["documents_received"].apply(
            lambda s: [d.strip() for d in s.split(";") if d.strip()])
    return df


def load_all(data_dir="data"):
    """Load every sample CSV in data_dir. Returns a dict like {"invoices": DataFrame, ...}."""
    data_dir = Path(data_dir)
    names = ["vendors", "purchase_orders", "goods_receipts", "invoices", "loans", "mortgages"]
    return {name: load_csv(data_dir / f"{name}.csv") for name in names}


# Label in the PDF -> (field name, regex for the value)
PDF_FIELDS = {
    "invoice_no": r"Invoice No:\s*([A-Z0-9-]+)",
    "vendor_id": r"Vendor ID:\s*([A-Z0-9]+)",
    "po_no": r"PO Number:\s*([A-Z0-9]+)",
    "invoice_date": r"Invoice Date:\s*(\d{4}-\d{2}-\d{2})",
    "qty": r"Quantity:\s*(\d+)",
    "amount": r"Total Amount:\s*(?:Rs\.?|INR|₹)?\s*([\d,]+(?:\.\d+)?)",
}


def extract_invoice_pdf(path):
    """Read an invoice PDF with pdfplumber and pull out the key fields by regex.

    Returns a dict with invoice_no, vendor_id, po_no, invoice_date, qty, amount.
    A field that is not found is None, so the rule checks can flag it.
    """
    with pdfplumber.open(path) as pdf:
        text = "\n".join(page.extract_text() or "" for page in pdf.pages)

    result = {}
    for field, pattern in PDF_FIELDS.items():
        match = re.search(pattern, text)
        result[field] = match.group(1) if match else None

    if result["qty"] is not None:
        result["qty"] = int(result["qty"])
    if result["amount"] is not None:
        result["amount"] = float(result["amount"].replace(",", ""))
    if result["invoice_date"] is not None:
        result["invoice_date"] = pd.to_datetime(result["invoice_date"])
    result["source_file"] = Path(path).name
    return result


def load_invoice_pdfs(folder):
    """Extract every *.pdf in a folder into one DataFrame (one row per invoice)."""
    rows = [extract_invoice_pdf(p) for p in sorted(Path(folder).glob("*.pdf"))]
    return pd.DataFrame(rows)
