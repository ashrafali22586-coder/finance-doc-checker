"""Google Sheets storage, tested against an in-memory fake of the gspread spreadsheet."""

import gspread
import pytest
from fastapi.testclient import TestClient

import api.app as api_app
from api.app import SAMPLE_DIR, State
from checker.storage import SheetStore


class FakeWorksheet:
    def __init__(self, title):
        self.title, self.values = title, []

    def clear(self):
        self.values = []

    def update(self, values, range_name="A1", value_input_option="RAW"):
        assert range_name == "A1" and value_input_option == "RAW"
        self.values = [[str(v) for v in row] for row in values]

    def get_all_values(self):
        return [list(r) for r in self.values]


class FakeSpreadsheet:
    def __init__(self):
        self.tabs = {}

    def worksheet(self, title):
        if title not in self.tabs:
            raise gspread.WorksheetNotFound(title)
        return self.tabs[title]

    def add_worksheet(self, title, rows, cols):
        self.tabs[title] = FakeWorksheet(title)
        return self.tabs[title]


@pytest.fixture
def sheet():
    return FakeSpreadsheet()


@pytest.fixture
def client(sheet, monkeypatch):
    monkeypatch.setattr(api_app, "state", State(SheetStore(sheet)))
    return TestClient(api_app.app)


def test_first_start_seeds_the_sheet_and_writes_exceptions(sheet, client):
    assert set(sheet.tabs) >= {"vendors", "purchase_orders", "goods_receipts", "invoices", "loans",
                               "mortgages", "exceptions"}
    assert len(sheet.tabs["invoices"].values) == 26          # header + 25 rows
    assert sheet.tabs["invoices"].values[1][0] == "INV-2001"
    health = client.get("/api/health").json()
    assert health["storage"] == "Google Sheets" and health["storage_error"] is None
    k = client.get("/api/summary").json()["kpis"]
    assert (k["processed"], k["exceptions"]) == (75, 20)      # same results as the CSV run
    assert len(sheet.tabs["exceptions"].values) == 21


def test_resolved_status_survives_a_restart(sheet, client):
    key = client.get("/api/exceptions").json()["items"][0]["key"]
    client.patch(f"/api/exceptions/{key}", json={"status": "Resolved"})
    saved = {r[0]: r[5] for r in sheet.tabs["exceptions"].values[1:]}
    assert saved[key] == "Resolved"

    restarted = State(SheetStore(sheet))                       # new server process, same sheet
    assert [e["status"] for e in restarted.exceptions if e["key"] == key] == ["Resolved"]
    assert sum(e["status"] == "Open" for e in restarted.exceptions) == 19


def test_upload_saves_to_the_sheet(sheet, client):
    csv = (SAMPLE_DIR / "loans.csv").read_text().replace("L3016,", "L3016X,")
    r = client.post("/api/analyze", files=[("files", ("loans.csv", csv, "text/csv"))])
    assert r.status_code == 200 and r.json()["source"].startswith("Google Sheets")
    assert any(row[0] == "L3016X" for row in sheet.tabs["loans"].values)
    assert any(row[1] == "L3016X" for row in sheet.tabs["exceptions"].values)


def test_bad_upload_leaves_the_sheet_unchanged(sheet, client):
    before = [list(r) for r in sheet.tabs["loans"].values]
    bad = "loan_id,borrower,amount,interest_rate,tenure_months,kyc_id,documents_received,received_at,processed_at\n" \
          "L1,X,abc,10,12,AB12345678,kyc,2026-10-01 10:00,2026-10-01 12:00\n"
    r = client.post("/api/analyze", files=[("files", ("loans.csv", bad, "text/csv"))])
    assert r.status_code == 400
    assert sheet.tabs["loans"].values == before


def test_reset_rewrites_sample_data_and_clears_status(sheet, client):
    key = client.get("/api/exceptions").json()["items"][0]["key"]
    client.patch(f"/api/exceptions/{key}", json={"status": "Resolved"})
    sheet.tabs["loans"].values = sheet.tabs["loans"].values[:3]   # someone edited the sheet
    client.post("/api/reset")
    assert len(sheet.tabs["loans"].values) == 26
    assert client.get("/api/summary").json()["kpis"]["open_exceptions"] == 20


def test_broken_google_connection_falls_back_to_csv():
    class Broken(SheetStore):
        def has_data(self):
            raise ConnectionError("no network")
    s = State(Broken(FakeSpreadsheet()))
    assert s.store is None and "no network" in s.storage_error
    assert len(s.exceptions) == 20 and s.storage == "Local CSV (in memory)"


@pytest.mark.parametrize("raw", [
    "1jyl9DUkHc0gCKnA39IUilld1kXUq6clbAG379E_Zhy8",
    '  "1jyl9DUkHc0gCKnA39IUilld1kXUq6clbAG379E_Zhy8"  ',
    "https://docs.google.com/spreadsheets/d/1jyl9DUkHc0gCKnA39IUilld1kXUq6clbAG379E_Zhy8/edit?gid=0#gid=0",
])
def test_sheet_id_is_cleaned(raw):
    from checker.storage import clean_sheet_id
    assert clean_sheet_id(raw) == "1jyl9DUkHc0gCKnA39IUilld1kXUq6clbAG379E_Zhy8"
