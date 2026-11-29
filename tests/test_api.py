"""API tests using FastAPI's TestClient (no server needed)."""

import pytest
from fastapi.testclient import TestClient

from api.app import SAMPLE_DIR, app


@pytest.fixture
def client():
    c = TestClient(app)
    c.post("/api/reset")          # every test starts from the sample data
    return c


def test_health(client):
    assert client.get("/api/health").json()["status"] == "ok"


def test_summary_matches_cli_numbers(client):
    data = client.get("/api/summary").json()
    k = data["kpis"]
    assert (k["processed"], k["passed"], k["failed"], k["exceptions"], k["sla_breaches"]) == (75, 56, 19, 20, 6)
    assert k["accuracy"] == pytest.approx(56 / 75)
    assert [r["type"] for r in data["by_type"]] == ["Invoice", "Loan", "Mortgage", "Total"]


def test_filter_exceptions(client):
    data = client.get("/api/exceptions", params={"type": "Mortgage", "rule": "LTV"}).json()
    assert sorted(e["id"] for e in data["items"]) == ["M4003", "M4017"]
    assert client.get("/api/exceptions", params={"q": "PO9999"}).json()["count"] == 1


def test_resolve_and_reopen_exception(client):
    key = client.get("/api/exceptions").json()["items"][0]["key"]
    resolved = client.patch(f"/api/exceptions/{key}", json={"status": "Resolved"}).json()
    assert resolved["status"] == "Resolved" and resolved["resolved_at"]
    assert client.get("/api/summary").json()["kpis"]["open_exceptions"] == 19
    assert client.patch(f"/api/exceptions/{key}", json={"status": "Open"}).json()["resolved_at"] is None
    assert client.patch("/api/exceptions/EX-999", json={"status": "Resolved"}).status_code == 404
    assert client.patch(f"/api/exceptions/{key}", json={"status": "Maybe"}).status_code == 422


def test_sla_histogram_counts_every_item(client):
    data = client.get("/api/sla").json()
    assert data["count"] == 75
    assert sum(b["count"] for b in data["histogram"]) == 75
    assert sum(b["count"] for b in data["histogram"] if b["breach"]) == 6
    assert client.get("/api/sla", params={"breached": True}).json()["count"] == 6


def test_documents_have_computed_fields(client):
    m = client.get("/api/documents/mortgages").json()["items"]
    m4003 = next(r for r in m if r["app_id"] == "M4003")
    assert m4003["status"] == "Failed" and m4003["rules_failed"] == ["LTV"]
    assert m4003["ltv"] == pytest.approx(0.86, abs=0.001)
    loans = client.get("/api/documents/loans").json()["items"]
    assert all("emi" in r for r in loans)
    assert client.get("/api/documents/unknown").status_code == 422


def test_emi_calculator(client):
    r = client.get("/api/calculator/emi", params={"principal": 100000, "annual_rate": 12, "months": 12,
                                                  "property_value": 200000}).json()
    assert r["emi"] == pytest.approx(8884.88, abs=0.01)
    assert r["ltv"] == 0.5


def test_upload_replaces_one_file(client):
    csv = (SAMPLE_DIR / "loans.csv").read_text().replace("L3016,", "L3016X,")
    data = client.post("/api/analyze", files=[("files", ("loans.csv", csv, "text/csv"))]).json()
    assert data["source"] == "Uploaded: loans.csv"
    ids = [e["id"] for e in client.get("/api/exceptions", params={"type": "Loan"}).json()["items"]]
    assert "L3016X" in ids


def test_upload_rejects_bad_files(client):
    bad_name = client.post("/api/analyze", files=[("files", ("random.csv", "a,b\n1,2", "text/csv"))])
    assert bad_name.status_code == 400
    bad_cols = client.post("/api/analyze", files=[("files", ("loans.csv", "loan_id\nL1", "text/csv"))])
    assert bad_cols.status_code == 400 and "missing columns" in bad_cols.json()["detail"]


def test_report_download(client):
    r = client.get("/api/report.xlsx")
    assert r.status_code == 200 and r.content[:2] == b"PK"   # xlsx is a zip file
