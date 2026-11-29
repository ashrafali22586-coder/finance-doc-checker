"""Invoice to Pay (I2P) checks: 3-way match, duplicate invoices, unknown vendor, missing PO."""

from checker.finance_math import exception

AMOUNT_TOLERANCE = 1.0  # rupees; allows for rounding differences


def check_invoices(invoices, pos, grns, vendors):
    """Check every invoice against the PO, the goods receipt (GRN) and the vendor master.

    Returns a list of exception dicts (see finance_math.exception).
    `row` is the 1-based data row in invoices.csv, so a re-submitted invoice
    with the same number can still be told apart from the original.
    """
    known_vendors = set(vendors["vendor_id"])
    po_by_no = pos.set_index("po_no").to_dict("index")
    # Total quantity received per PO (a PO can have more than one GRN)
    received_by_po = grns.groupby("po_no")["qty_received"].sum().to_dict()

    exceptions = []
    seen_numbers = {}   # (vendor_id, invoice_no) -> first row
    seen_content = {}   # (vendor_id, amount, invoice_date) -> (first row, invoice_no)

    for row, inv in enumerate(invoices.to_dict("records"), start=1):
        inv_no, vendor = inv["invoice_no"], inv["vendor_id"]

        def flag(rule, reason):
            exceptions.append(exception(inv_no, "Invoice", rule, reason, row))

        # 1. Duplicate invoice: checked first, a duplicate must never be paid twice
        number_key = (vendor, inv_no)
        content_key = (vendor, round(inv["amount"], 2), inv["invoice_date"])
        if number_key in seen_numbers:
            flag("Duplicate", f"Invoice {inv_no} from {vendor} already received in row {seen_numbers[number_key]}")
        elif content_key in seen_content:
            first_row, first_no = seen_content[content_key]
            flag("Duplicate", f"Same vendor, amount {inv['amount']:,} and date as {first_no} (row {first_row})")
        seen_numbers.setdefault(number_key, row)
        seen_content.setdefault(content_key, (row, inv_no))

        # 2. Unknown vendor
        if vendor not in known_vendors:
            flag("Unknown vendor", f"Vendor {vendor} is not in the vendor master")

        # 3. Missing PO: without a PO there is nothing to match against
        po = po_by_no.get(inv["po_no"])
        if po is None:
            flag("Missing PO", f"{inv['po_no']} is not in the purchase order list")
            continue

        # 4. 3-way match: PO vs GRN vs invoice
        problems = []
        po_value = po["qty"] * po["unit_price"]
        if inv["qty"] != po["qty"]:
            problems.append(f"invoice qty {inv['qty']} ≠ PO qty {po['qty']}")
        if abs(inv["amount"] - po_value) > AMOUNT_TOLERANCE:
            problems.append(f"invoice amount {inv['amount']:,} ≠ PO {po['qty']} × {po['unit_price']:,} = {po_value:,}")
        received = received_by_po.get(inv["po_no"])
        if received is None:
            problems.append(f"no goods receipt (GRN) for {inv['po_no']}")
        elif inv["qty"] != received:
            problems.append(f"invoice qty {inv['qty']} ≠ GRN qty received {received}")
        if problems:
            reason = "; ".join(problems)
            flag("3-way match", reason[0].upper() + reason[1:])

    return exceptions


PDF_COMPARE_FIELDS = ["vendor_id", "po_no", "qty", "amount", "invoice_date"]


def check_pdfs_against_register(pdf_invoices, invoices):
    """Compare fields read from invoice PDFs with the invoice register (invoices.csv).

    Catches data-entry mistakes: the PDF says one thing, the register says another.
    """
    exceptions = []
    register = invoices.drop_duplicates("invoice_no").set_index("invoice_no")
    # 1-based row in invoices.csv, so the report counts a PDF problem against that invoice
    row_of = {no: i for i, no in reversed(list(enumerate(invoices["invoice_no"], start=1)))}
    for pdf in pdf_invoices.to_dict("records"):
        inv_no, source = pdf["invoice_no"], pdf["source_file"]
        if inv_no is None:
            exceptions.append(exception(source, "Invoice", "PDF read", "Invoice number not found in PDF"))
            continue
        if inv_no not in register.index:
            exceptions.append(exception(inv_no, "Invoice", "PDF vs register",
                                        f"{source}: invoice is not in the invoice register"))
            continue
        entered = register.loc[inv_no]
        diffs = [f"{f} PDF={pdf[f]} register={entered[f]}" for f in PDF_COMPARE_FIELDS
                 if pdf[f] is None or pdf[f] != entered[f]]
        if diffs:
            exceptions.append(exception(inv_no, "Invoice", "PDF vs register",
                                        f"{source}: " + "; ".join(diffs), row_of[inv_no]))
    return exceptions
