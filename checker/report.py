"""Excel report with three sheets: Exceptions, Summary (accuracy %) and SLA."""

from datetime import datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

SLA_TARGET_HOURS = 24

# Item type -> (dataset name from extract.load_all, id column)
SOURCES = {
    "Invoice": ("invoices", "invoice_no"),
    "Loan": ("loans", "loan_id"),
    "Mortgage": ("mortgages", "app_id"),
}

HEADER_FILL = PatternFill("solid", fgColor="1F4E78")
HEADER_FONT = Font(bold=True, color="FFFFFF")
RED_FILL = PatternFill("solid", fgColor="F8CBAD")
GREEN_FILL = PatternFill("solid", fgColor="C6EFCE")
TOTAL_FONT = Font(bold=True)


def summary_rows(exceptions, datasets):
    """Per type: processed, passed, failed, accuracy % (passed / processed)."""
    # Only exceptions tied to a row in the input file count as a failed item
    failed_rows = {(e["type"], e["row"]) for e in exceptions if e["row"] is not None}
    rows = []
    for item_type, (name, _) in SOURCES.items():
        processed = len(datasets[name])
        failed = sum(1 for t, _ in failed_rows if t == item_type)
        rows.append({"type": item_type, "processed": processed, "passed": processed - failed,
                     "failed": failed,
                     "exceptions": sum(1 for e in exceptions if e["type"] == item_type)})
    total = {k: sum(r[k] for r in rows) for k in ("processed", "passed", "failed", "exceptions")}
    rows.append({"type": "Total", **total})
    for r in rows:
        r["accuracy"] = r["passed"] / r["processed"] if r["processed"] else 0
    return rows


def sla_rows(datasets, target_hours=SLA_TARGET_HOURS):
    """One row per item: how long it took from received to processed, and whether that met the SLA."""
    rows = []
    for item_type, (name, id_col) in SOURCES.items():
        df = datasets[name]
        for item_id, received, processed in zip(df[id_col], df["received_at"], df["processed_at"]):
            hours = (processed - received).total_seconds() / 3600
            rows.append({"id": item_id, "type": item_type, "received_at": received,
                         "processed_at": processed, "hours_taken": round(hours, 1),
                         "within_sla": hours <= target_hours})
    return rows


def _write_table(ws, headers, rows, start_row=1):
    """Write a header row plus data rows; returns the next free row number."""
    for col, title in enumerate(headers, start=1):
        cell = ws.cell(row=start_row, column=col, value=title)
        cell.fill, cell.font = HEADER_FILL, HEADER_FONT
        cell.alignment = Alignment(horizontal="center")
    for r, values in enumerate(rows, start=start_row + 1):
        for col, value in enumerate(values, start=1):
            ws.cell(row=r, column=col, value=value)
    return start_row + len(rows) + 1


def _auto_width(ws, max_width=90):
    for col_cells in ws.columns:
        longest = max(len(str(c.value)) if c.value is not None else 0 for c in col_cells)
        ws.column_dimensions[get_column_letter(col_cells[0].column)].width = min(longest + 3, max_width)


def build_report(exceptions, datasets, out_path, target_hours=SLA_TARGET_HOURS):
    """Write the Excel report and return (summary rows, sla rows) for the console summary."""
    wb = Workbook()

    # ---- Sheet 1: Exceptions
    ws = wb.active
    ws.title = "Exceptions"
    _write_table(ws, ["ID", "Type", "Rule", "Reason", "Status", "Source row"],
                 [[e["id"], e["type"], e["rule"], e["reason"], e["status"], e["row"]] for e in exceptions])
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    _auto_width(ws)

    # ---- Sheet 2: Summary
    summary = summary_rows(exceptions, datasets)
    ws = wb.create_sheet("Summary")
    _write_table(ws, ["Type", "Processed", "Passed", "Failed", "Exceptions", "Accuracy %"],
                 [[r["type"], r["processed"], r["passed"], r["failed"], r["exceptions"], r["accuracy"]]
                  for r in summary])
    for row in ws.iter_rows(min_row=2, max_row=ws.max_row):
        row[5].number_format = "0.0%"
    for cell in ws[ws.max_row]:          # Total row
        cell.font = TOTAL_FONT
    note_row = ws.max_row + 2
    ws.cell(row=note_row, column=1, value="Accuracy % = items that passed every rule / items processed")
    ws.cell(row=note_row + 1, column=1,
            value=f"Report generated {datetime.now():%Y-%m-%d %H:%M}")
    ws.freeze_panes = "A2"
    _auto_width(ws, max_width=14)

    # ---- Sheet 3: SLA
    sla = sla_rows(datasets, target_hours)
    ws = wb.create_sheet("SLA")
    next_row = _write_table(
        ws, ["ID", "Type", "Received at", "Processed at", "Hours taken", f"Within {target_hours}h SLA"],
        [[r["id"], r["type"], r["received_at"], r["processed_at"], r["hours_taken"],
          "Yes" if r["within_sla"] else "No"] for r in sla])
    for row in ws.iter_rows(min_row=2, max_row=next_row - 1):
        row[2].number_format = row[3].number_format = "yyyy-mm-dd hh:mm"
        if row[5].value == "No":
            for cell in row:
                cell.fill = RED_FILL

    # SLA % per type, below the item list
    sla_summary = []
    for item_type in list(SOURCES) + ["Total"]:
        items = [r for r in sla if item_type == "Total" or r["type"] == item_type]
        met = sum(r["within_sla"] for r in items)
        sla_summary.append([item_type, len(items), met, len(items) - met, met / len(items)])
    start = next_row + 1
    _write_table(ws, ["Type", "Items", "Within SLA", "Breached", "% within SLA"], sla_summary, start_row=start)
    for row in ws.iter_rows(min_row=start + 1, max_row=start + len(sla_summary)):
        row[4].number_format = "0.0%"
        row[4].fill = GREEN_FILL if row[4].value >= 0.9 else RED_FILL
    for cell in ws[start + len(sla_summary)]:
        cell.font = TOTAL_FONT
    ws.freeze_panes = "A2"
    _auto_width(ws, max_width=22)

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out_path)
    return summary, sla
