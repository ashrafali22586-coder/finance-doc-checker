"""REST API for the Finance Document Processing & Exception Checker.

Run locally:   uvicorn api.app:app --reload
API docs:      http://localhost:8000/docs

The same FastAPI app also serves the built React dashboard (frontend/dist) at "/",
so the whole project deploys as one web service.
"""

import json
import shutil
import tempfile
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Literal, Optional

from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from checker.extract import load_all
from checker.finance_math import emi
from checker.pipeline import run_checks
from checker.report import SOURCES, build_report, sla_rows, summary_rows
from checker.rules_loans import add_repayment_columns
from checker.rules_mortgage import mortgage_ratios
from checker.storage import get_store, status_key

ROOT = Path(__file__).resolve().parent.parent
SAMPLE_DIR = ROOT / "data"
FRONTEND_DIST = ROOT / "frontend" / "dist"
DATASET_NAMES = ["vendors", "purchase_orders", "goods_receipts", "invoices", "loans", "mortgages"]
REQUIRED_COLUMNS = {
    "vendors": ["vendor_id", "vendor_name"],
    "purchase_orders": ["po_no", "vendor_id", "item", "qty", "unit_price"],
    "goods_receipts": ["grn_no", "po_no", "qty_received"],
    "invoices": ["invoice_no", "vendor_id", "po_no", "qty", "amount", "invoice_date", "received_at", "processed_at"],
    "loans": ["loan_id", "borrower", "amount", "interest_rate", "tenure_months", "kyc_id",
              "documents_received", "received_at", "processed_at"],
    "mortgages": ["app_id", "applicant", "monthly_income", "loan_amount", "property_value", "interest_rate",
                  "tenure_months", "documents_received", "received_at", "processed_at"],
}

app = FastAPI(
    title="Finance Document Processing & Exception Checker API",
    description="Checks invoices, loans and mortgages against business rules and reports "
                "exceptions, accuracy and SLA.",
    version="1.0.0",
)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


# ------------------------------------------------------------------ state + storage

class State:
    """Latest run: input data, exceptions (with their workflow status) and SLA rows.

    With a store (Google Sheets) the input data is read from the sheet and every status
    change is written back, so it survives restarts. Without one, sample CSVs are used
    and status lives in memory only.
    """

    def __init__(self, store=None):
        self.store, self.storage_error = store, None
        if store is not None:
            try:
                if not store.has_data():
                    store.seed_from_dir(SAMPLE_DIR)   # first start: copy the sample data in
                self.reload_from_store(keep_status=True)
                return
            except Exception as err:   # keep the app up on CSV data, report the problem
                self.store, self.storage_error = None, f"{type(err).__name__}: {err}"
        self.run(SAMPLE_DIR, source="Sample data")

    @property
    def storage(self):
        return self.store.name if self.store else "Local CSV (in memory)"

    def run(self, data_dir, source, sla_hours=24.0, pdf_dir=None, saved_status=None):
        datasets = load_all(data_dir)
        exceptions, pdf_count = run_checks(datasets, pdf_dir or Path(data_dir) / "invoices")
        saved_status = saved_status or {}
        for n, e in enumerate(exceptions, start=1):
            e["key"] = f"EX-{n:03d}"
            e["status"], e["resolved_at"] = saved_status.get(status_key(e), ("Open", None))
        self.datasets, self.exceptions, self.pdf_count = datasets, exceptions, pdf_count
        self.sla_hours, self.source = sla_hours, source
        self.ran_at = datetime.now()
        self.sla = sla_rows(datasets, sla_hours)

    def reload_from_store(self, keep_status, sla_hours=24.0):
        """Read every tab from the sheet, run the checks, write the exceptions tab back."""
        with tempfile.TemporaryDirectory(prefix="fdc-sheet-") as tmp:
            self.store.export_to_dir(tmp)
            # cross-check the sample PDFs only while the sheet still holds the sample invoices
            same_invoices = (Path(tmp) / "invoices.csv").read_text().strip() == \
                (SAMPLE_DIR / "invoices.csv").read_text().strip()
            pdf_dir = SAMPLE_DIR / "invoices" if same_invoices else Path(tmp) / "no-pdfs"
            saved = self.store.load_statuses() if keep_status else {}
            self.run(tmp, source="Google Sheets", sla_hours=sla_hours, pdf_dir=pdf_dir, saved_status=saved)
        self.store.save_exceptions(self.exceptions)

    def persist(self):
        if self.store:
            self.store.save_exceptions(self.exceptions)


def _make_store():
    try:
        return get_store(), None
    except Exception as err:
        return None, f"{type(err).__name__}: {err}"


_store, _store_error = _make_store()
state = State(_store)
state.storage_error = state.storage_error or _store_error


def records(df):
    """DataFrame -> JSON-safe list of dicts (dates as ISO strings, NaN as null)."""
    return json.loads(df.to_json(orient="records", date_format="iso"))


def iso(value):
    return value.isoformat() if hasattr(value, "isoformat") else value


# ------------------------------------------------------------------ endpoints

@app.get("/api/health", tags=["System"])
def health():
    return {"status": "ok", "ran_at": state.ran_at.isoformat(), "source": state.source,
            "storage": state.storage, "storage_error": state.storage_error}


@app.get("/api/summary", tags=["Dashboard"])
def summary():
    """KPI tiles, accuracy and SLA per document type, exception counts per rule."""
    rows = summary_rows(state.exceptions, state.datasets)
    for r in rows:
        items = [s for s in state.sla if r["type"] == "Total" or s["type"] == r["type"]]
        met = sum(s["within_sla"] for s in items)
        r["within_sla"], r["sla_pct"] = met, met / len(items) if items else 0
        r["avg_hours"] = round(sum(s["hours_taken"] for s in items) / len(items), 1) if items else 0
    total = rows[-1]
    open_count = sum(e["status"] == "Open" for e in state.exceptions)
    by_rule = Counter((e["type"], e["rule"]) for e in state.exceptions)
    return {
        "source": state.source,
        "storage": state.storage,
        "ran_at": state.ran_at.isoformat(),
        "sla_hours": state.sla_hours,
        "pdf_invoices_read": state.pdf_count,
        "kpis": {
            "processed": total["processed"], "passed": total["passed"], "failed": total["failed"],
            "accuracy": total["accuracy"], "exceptions": len(state.exceptions),
            "open_exceptions": open_count, "resolved_exceptions": len(state.exceptions) - open_count,
            "sla_pct": total["sla_pct"], "sla_breaches": total["processed"] - total["within_sla"],
            "avg_hours": total["avg_hours"],
        },
        "by_type": rows,
        "by_rule": [{"type": t, "rule": r, "count": c}
                    for (t, r), c in sorted(by_rule.items(), key=lambda kv: (-kv[1], kv[0]))],
    }


@app.get("/api/exceptions", tags=["Exceptions"])
def list_exceptions(type: Optional[str] = None, rule: Optional[str] = None,
                    status: Optional[Literal["Open", "Resolved"]] = None,
                    q: Optional[str] = Query(None, description="search id or reason")):
    items = state.exceptions
    if type:
        items = [e for e in items if e["type"] == type]
    if rule:
        items = [e for e in items if e["rule"] == rule]
    if status:
        items = [e for e in items if e["status"] == status]
    if q:
        needle = q.lower()
        items = [e for e in items if needle in e["id"].lower() or needle in e["reason"].lower()]
    return {"count": len(items), "items": items}


class StatusUpdate(BaseModel):
    status: Literal["Open", "Resolved"]


@app.patch("/api/exceptions/{key}", tags=["Exceptions"])
def update_exception(key: str, body: StatusUpdate):
    """Mark an exception Resolved (or re-open it)."""
    for e in state.exceptions:
        if e["key"] == key:
            e["status"] = body.status
            e["resolved_at"] = datetime.now().isoformat(timespec="seconds") if body.status == "Resolved" else None
            try:
                state.persist()
            except Exception as err:
                raise HTTPException(502, f"Status changed but could not be saved to {state.storage}: {err}")
            return e
    raise HTTPException(404, f"Exception {key} not found")


@app.get("/api/sla", tags=["SLA"])
def sla(type: Optional[str] = None, breached: Optional[bool] = None):
    """Hours taken per item, breaches, and a histogram of turnaround time."""
    items = [s for s in state.sla if not type or s["type"] == type]
    if breached is not None:
        items = [s for s in items if (not s["within_sla"]) == breached]
    buckets = [(0, 4), (4, 8), (8, 12), (12, 16), (16, 20), (20, 24), (24, 36), (36, 48), (48, None)]
    histogram = []
    for lo, hi in buckets:
        # (lo, hi] per bucket; the first bucket also takes 0
        count = sum(1 for s in items
                    if (s["hours_taken"] > lo or lo == 0) and (hi is None or s["hours_taken"] <= hi))
        histogram.append({"bucket": f"{lo}-{hi}h" if hi else f"{lo}h+", "from": lo, "to": hi,
                          "count": count, "breach": lo >= state.sla_hours})
    return {
        "sla_hours": state.sla_hours,
        "count": len(items),
        "items": [{**s, "received_at": iso(s["received_at"]), "processed_at": iso(s["processed_at"])}
                  for s in items],
        "histogram": histogram,
    }


@app.get("/api/documents/{doc_type}", tags=["Documents"])
def documents(doc_type: Literal["invoices", "loans", "mortgages"]):
    """Every input document with its computed fields and pass/fail status."""
    df = state.datasets[doc_type].copy()
    item_type = {"invoices": "Invoice", "loans": "Loan", "mortgages": "Mortgage"}[doc_type]
    if doc_type == "loans":
        df = add_repayment_columns(df)
    if doc_type == "mortgages":
        ratios = [mortgage_ratios(app_row) for app_row in df.to_dict("records")]
        df["ltv"] = [r[0] for r in ratios]
        df["emi"] = [round(r[1], 2) for r in ratios]
        df["emi_to_income"] = [r[2] for r in ratios]
    if doc_type == "invoices":
        names = dict(zip(state.datasets["vendors"]["vendor_id"], state.datasets["vendors"]["vendor_name"]))
        df["vendor_name"] = df["vendor_id"].map(names)

    rows = records(df)
    sla_by_id = {s["id"]: s for s in state.sla if s["type"] == item_type}
    for row_no, row in enumerate(rows, start=1):
        issues = [e for e in state.exceptions if e["type"] == item_type and e["row"] == row_no]
        row["row"] = row_no
        row["status"] = "Failed" if issues else "Passed"
        row["rules_failed"] = sorted({e["rule"] for e in issues})
        sla_row = sla_by_id.get(row[SOURCES[item_type][1]])
        if sla_row:
            row["hours_taken"], row["within_sla"] = sla_row["hours_taken"], sla_row["within_sla"]
    return {"type": item_type, "count": len(rows), "items": rows}


@app.get("/api/calculator/emi", tags=["Tools"])
def emi_calculator(principal: float = Query(..., gt=0), annual_rate: float = Query(..., ge=0),
                   months: int = Query(..., gt=0), property_value: Optional[float] = Query(None, gt=0),
                   monthly_income: Optional[float] = Query(None, gt=0)):
    """EMI, and optionally LTV and EMI-to-income, for a what-if check."""
    value = emi(principal, annual_rate, months)
    return {
        "emi": round(value, 2),
        "total_payable": round(value * months, 2),
        "total_interest": round(value * months - principal, 2),
        "ltv": principal / property_value if property_value else None,
        "emi_to_income": value / monthly_income if monthly_income else None,
    }


@app.post("/api/analyze", tags=["Run"])
async def analyze(files: list[UploadFile] = File(..., description="CSV files named like the samples, "
                                                                     "e.g. invoices.csv"),
                  sla_hours: float = Query(24, gt=0)):
    """Upload one or more CSVs and re-run every check.

    Files you don't upload keep their current data (the Google Sheet, or the sample CSVs).
    With Google Sheets, the uploaded files are saved to their tabs only after the checks run cleanly.
    """
    tmp = Path(tempfile.mkdtemp(prefix="fdc-"))
    try:
        if state.store:
            state.store.export_to_dir(tmp)
        else:
            for name in DATASET_NAMES:
                shutil.copy(SAMPLE_DIR / f"{name}.csv", tmp / f"{name}.csv")
        uploaded = {}
        for f in files:
            name = Path(f.filename or "").stem
            if name not in DATASET_NAMES:
                raise HTTPException(400, f"'{f.filename}' is not one of: "
                                         + ", ".join(n + ".csv" for n in DATASET_NAMES))
            text = (await f.read()).decode("utf-8-sig")
            header = [h.strip() for h in text.splitlines()[0].split(",")] if text.strip() else []
            missing = [c for c in REQUIRED_COLUMNS[name] if c not in header]
            if missing:
                raise HTTPException(400, f"{f.filename} is missing columns: {', '.join(missing)}")
            (tmp / f"{name}.csv").write_text(text, encoding="utf-8")
            uploaded[name] = text
        label = "Uploaded: " + ", ".join(n + ".csv" for n in uploaded)
        try:
            run_checks(load_all(tmp), None)   # dry run: bad values fail here, nothing saved yet
        except Exception as err:
            raise HTTPException(400, f"Could not process the files: {err}")
        if state.store:
            for name, text in uploaded.items():
                state.store.save_dataset_csv(name, text)
            state.reload_from_store(keep_status=False, sla_hours=sla_hours)
            state.source = f"Google Sheets · {label}"
        else:
            state.run(tmp, source=label, sla_hours=sla_hours)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return summary()


@app.post("/api/reset", tags=["Run"])
def reset(sla_hours: float = Query(24, gt=0)):
    """Go back to the built-in sample data (with Google Sheets: rewrite the tabs with it)."""
    if state.store:
        state.store.seed_from_dir(SAMPLE_DIR)
        state.reload_from_store(keep_status=False, sla_hours=sla_hours)
    else:
        state.run(SAMPLE_DIR, source="Sample data", sla_hours=sla_hours)
    return summary()


@app.get("/api/report.xlsx", tags=["Run"])
def download_report():
    """Download the Excel report (Exceptions, Summary, SLA) for the latest run."""
    out = Path(tempfile.gettempdir()) / "fdc_exception_report.xlsx"
    build_report(state.exceptions, state.datasets, out, state.sla_hours)
    return FileResponse(out, filename="exception_report.xlsx",
                        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


# ------------------------------------------------------------------ frontend (built React app)

if FRONTEND_DIST.is_dir():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        file = (FRONTEND_DIST / path).resolve()
        # serve real files from dist only (no ../ escapes); everything else is the React app
        if path and file.is_file() and file.is_relative_to(FRONTEND_DIST.resolve()):
            return FileResponse(file)
        return FileResponse(FRONTEND_DIST / "index.html")
