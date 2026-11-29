"""Google Sheets storage for input data and exception status.

One Google Sheet holds a tab per dataset (vendors, purchase_orders, goods_receipts,
invoices, loans, mortgages) plus an `exceptions` tab with each exception and its
workflow status, so "Resolved" survives a server restart.

Configuration (environment variables, never committed to git):
    GOOGLE_SHEET_ID                 id from the sheet URL: /d/<this part>/edit
    GOOGLE_SERVICE_ACCOUNT_JSON     the service account key, as JSON text   (for hosting)
    GOOGLE_SERVICE_ACCOUNT_FILE     or: path to the key file                (for local runs)

If GOOGLE_SHEET_ID is not set, get_store() returns None and the app uses the CSV files.
"""

import csv
import io
import json
import os
import re
from datetime import datetime
from pathlib import Path

DATASET_NAMES = ["vendors", "purchase_orders", "goods_receipts", "invoices", "loans", "mortgages"]
EXCEPTION_COLUMNS = ["key", "id", "type", "rule", "reason", "status", "row", "resolved_at", "saved_at"]


def status_key(e):
    """Identifies the same exception across runs (the EX-nnn key can change)."""
    return (str(e["type"]), str(e["id"]), str(e["rule"]), str(e["row"] if e["row"] is not None else ""))


class SheetStore:
    """Reads and writes the datasets and exception status in one Google Sheet."""

    name = "Google Sheets"

    def __init__(self, spreadsheet):
        self.sheet = spreadsheet

    # ---------------------------------------------------------- low level
    def _tab(self, title, create=True):
        import gspread
        try:
            return self.sheet.worksheet(title)
        except gspread.WorksheetNotFound:
            if not create:
                return None
            return self.sheet.add_worksheet(title=title, rows=100, cols=12)

    def _write_rows(self, title, rows):
        ws = self._tab(title)
        ws.clear()
        if rows:
            # RAW keeps "PO1001", dates and numbers exactly as written (no Sheets auto-format)
            ws.update(values=rows, range_name="A1", value_input_option="RAW")

    def _read_rows(self, title):
        ws = self._tab(title, create=False)
        return ws.get_all_values() if ws else []

    # ---------------------------------------------------------- datasets
    def has_data(self):
        return all(len(self._read_rows(n)) > 1 for n in DATASET_NAMES)

    def save_dataset_csv(self, name, csv_text):
        rows = list(csv.reader(io.StringIO(csv_text)))
        self._write_rows(name, rows)

    def seed_from_dir(self, data_dir):
        """Copy every CSV in data_dir into its tab (overwrites)."""
        for name in DATASET_NAMES:
            self.save_dataset_csv(name, (Path(data_dir) / f"{name}.csv").read_text(encoding="utf-8-sig"))

    def export_to_dir(self, out_dir):
        """Write every tab to out_dir/<name>.csv so the normal CSV loader can read it."""
        out_dir = Path(out_dir)
        for name in DATASET_NAMES:
            rows = self._read_rows(name)
            if len(rows) < 2:
                raise ValueError(f"Google Sheet tab '{name}' is empty")
            with open(out_dir / f"{name}.csv", "w", newline="", encoding="utf-8") as f:
                csv.writer(f).writerows(rows)

    # ---------------------------------------------------------- exception status
    def save_exceptions(self, exceptions):
        now = datetime.now().isoformat(timespec="seconds")
        rows = [EXCEPTION_COLUMNS] + [
            [e["key"], e["id"], e["type"], e["rule"], e["reason"], e["status"],
             "" if e["row"] is None else str(e["row"]), e["resolved_at"] or "", now]
            for e in exceptions]
        self._write_rows("exceptions", rows)

    def load_statuses(self):
        """{status_key: (status, resolved_at)} from the exceptions tab."""
        rows = self._read_rows("exceptions")
        if len(rows) < 2:
            return {}
        header = rows[0]
        saved = {}
        for values in rows[1:]:
            rec = dict(zip(header, values))
            key = (rec.get("type", ""), rec.get("id", ""), rec.get("rule", ""), rec.get("row", ""))
            saved[key] = (rec.get("status") or "Open", rec.get("resolved_at") or None)
        return saved


def clean_sheet_id(value):
    """Accept the id, or a pasted sheet URL, with stray quotes or spaces."""
    value = value.strip().strip('"').strip("'").strip()
    match = re.search(r"/spreadsheets/d/([A-Za-z0-9_-]+)", value)
    return match.group(1) if match else value


def get_store():
    """A SheetStore if Google is configured, else None (use CSV files)."""
    try:   # local runs: read a git-ignored .env file if there is one
        from dotenv import load_dotenv
        load_dotenv(Path(__file__).resolve().parent.parent / ".env")
    except ImportError:
        pass
    sheet_id = clean_sheet_id(os.environ.get("GOOGLE_SHEET_ID", ""))
    if not sheet_id:
        return None
    import gspread
    key_json = os.environ.get("GOOGLE_SERVICE_ACCOUNT_JSON", "").strip()
    key_file = os.environ.get("GOOGLE_SERVICE_ACCOUNT_FILE", "").strip()
    if key_json:
        client = gspread.service_account_from_dict(json.loads(key_json))
    elif key_file:
        client = gspread.service_account(filename=key_file)
    else:
        raise RuntimeError("GOOGLE_SHEET_ID is set but no GOOGLE_SERVICE_ACCOUNT_JSON / _FILE was given")
    return SheetStore(client.open_by_key(sheet_id))
