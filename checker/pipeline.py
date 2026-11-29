"""Run every check in one place. Used by both main.py (CLI) and the web API."""

from pathlib import Path

from checker.extract import load_invoice_pdfs
from checker.rules_i2p import check_invoices, check_pdfs_against_register
from checker.rules_loans import check_loans
from checker.rules_mortgage import check_mortgages


def run_checks(datasets, pdf_dir=None):
    """Run invoice, PDF, loan and mortgage checks.

    datasets: dict from extract.load_all(). pdf_dir: folder of invoice PDFs, or None to skip.
    Returns (exceptions, pdf_count).
    """
    exceptions = check_invoices(datasets["invoices"], datasets["purchase_orders"],
                                datasets["goods_receipts"], datasets["vendors"])
    pdf_count = 0
    if pdf_dir is not None and Path(pdf_dir).is_dir():
        pdfs = load_invoice_pdfs(pdf_dir)
        pdf_count = len(pdfs)
        if pdf_count:
            exceptions += check_pdfs_against_register(pdfs, datasets["invoices"])
    exceptions += check_loans(datasets["loans"])
    exceptions += check_mortgages(datasets["mortgages"])
    return exceptions, pdf_count
