# Finance Document Processing & Exception Checker

A Python tool that checks invoices, loan applications and mortgage applications against business rules, flags every exception with a plain-English reason, and writes an Excel report with exception, accuracy and SLA sheets.

**Tech:** Python 3, pandas, pdfplumber, openpyxl (MS Excel), FastAPI, React + TypeScript, Tailwind CSS, Recharts, lucide icons, pytest, Docker

![Dashboard](screenshots/dashboard.png)

---

## What it checks

### Invoice to Pay
| Rule | What is checked | Why it matters |
|---|---|---|
| 3-way match | Invoice qty = PO qty = GRN qty received, and invoice amount = PO qty × unit price (₹1 tolerance) | Pay only for what was ordered **and** delivered, at the agreed price |
| Duplicate invoice | Same vendor + invoice number, **or** same vendor + amount + date under a new number | Stops the same bill being paid twice |
| Unknown vendor | Vendor must exist in the vendor master | Blocks payments to unapproved or fake suppliers |
| Missing PO | Invoice must refer to a real purchase order | No PO means no approval to spend |
| PDF vs register | Fields read from the invoice PDF (pdfplumber) must match what was keyed into the register | Catches data-entry mistakes before payment |

### Loans
| Rule | What is checked | Why it matters |
|---|---|---|
| Mandatory documents | Application form, ID proof, KYC, agreement | An incomplete file cannot be approved or audited |
| KYC | KYC id present and in the format 2 letters + 8 digits | Regulatory requirement: know your customer |
| Interest rate | Between 7% and 18% | Rates outside policy are pricing errors or need extra approval |
| Repayment | EMI, total payable and total interest computed for each loan | Basis for the repayment schedule |

### Mortgage origination
| Rule | What is checked | Why it matters |
|---|---|---|
| Document checklist | ID proof, income proof, bank statements, property papers | Required before underwriting |
| LTV | Loan ÷ property value must be ≤ 80% | The borrower's 20% stake protects the lender if property prices fall |
| EMI-to-income | Monthly EMI ÷ monthly income must be ≤ 50% | Above this, the borrower is likely to struggle with repayments |

### SLA
Each item has `received_at` and `processed_at` timestamps. Anything that took more than 24 hours (configurable) is an SLA breach.

---

## Business context, in short

- **3-way match:** the purchase order (PO) says what we agreed to buy, the goods receipt note (GRN) says what actually arrived, and the invoice says what the vendor is charging. All three must agree before payment. Example from the sample data: PO1007 ordered 2 units, only 1 was received, but the vendor invoiced for 2, so the invoice is held.
- **LTV (loan-to-value):** a ₹53 lakh property with a ₹45.6 lakh loan has an LTV of 86%, which is above the 80% limit.
- **EMI-to-income:** an EMI of ₹72,731 on a monthly income of ₹1,25,000 is 58%, which is above the 50% limit.

---

## How to run

```bash
git clone https://github.com/ashrafali22586-coder/finance-doc-checker.git
cd finance-doc-checker
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt

python main.py
```

The report is written to `output/exception_report.xlsx`.

Options:

```bash
python main.py --data-dir data --out output/exception_report.xlsx --sla-hours 24
python main.py --pdf-dir path/to/invoice_pdfs
python main.py --help
```

Regenerate the sample data (the same data every time):

```bash
python data/generate_sample_data.py
```

Run the tests:

```bash
pytest
```

---

## Sample output

```
Finance Document Processing & Exception Checker
==============================================================
Invoice PDFs read: 3 (cross-checked with invoice register)

Type       Processed  Passed  Failed  Accuracy   Within SLA
Invoice           25      17       8     68.0%        92.0%
Loan              25      19       6     76.0%        92.0%
Mortgage          25      20       5     80.0%        92.0%
--------------------------------------------------------------
Total             75      56      19     74.7%        92.0%

Exceptions found: 20
  Invoice   3-way match             4
  Invoice   Duplicate               2
  Invoice   Missing PO              1
  Invoice   Unknown vendor          1
  Loan      Interest rate           2
  Loan      KYC                     2
  Loan      Mandatory documents     2
  Mortgage  Document checklist      2
  Mortgage  EMI-to-income           2
  Mortgage  LTV                     2
SLA breaches (> 24h): 6

Report written to output/exception_report.xlsx
```

### Excel report

`output/exception_report.xlsx` has three sheets:

- **Exceptions:** one row per exception, with the reason in plain English
- **Summary:** items processed, passed and failed, and accuracy % per document type
- **SLA:** hours taken per item, breaches highlighted in red, and % within SLA per type

---

## Web dashboard

A React dashboard on top of a FastAPI backend. Light and dark themes; every chart has a hover tooltip and a table view.

| Page | What it shows |
|---|---|
| **Dashboard** | KPI tiles (documents, accuracy, open exceptions, SLA), per-type cards, pass/fail, turnaround and exceptions-by-rule charts, open queue |
| **Exceptions** | Filter by type, rule and status, search, and resolve / re-open each exception |
| **SLA monitor** | SLA % per type, turnaround distribution, breaches slowest first |
| **Documents** | Every invoice, loan and mortgage with computed fields (EMI, LTV, EMI-to-income) and pass/fail |
| **Upload & run** | Drag-and-drop your own CSVs and re-run every check |
| **EMI & LTV check** | What-if calculator for a loan or mortgage application |

| | |
|---|---|
| ![Exceptions](screenshots/exceptions-page.png) | ![SLA monitor](screenshots/sla-page.png) |
| ![Documents](screenshots/documents-page.png) | ![Dark mode](screenshots/dashboard-dark.png) |
| ![Upload](screenshots/upload-page.png) | ![Calculator](screenshots/calculator-page.png) |

### REST API

Interactive docs at `/docs` (Swagger UI).

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Health check |
| GET | `/api/summary` | KPIs, per-type accuracy and SLA, exceptions per rule |
| GET | `/api/exceptions?type=&rule=&status=&q=` | List and filter exceptions |
| PATCH | `/api/exceptions/{key}` | Mark an exception `Resolved` or `Open` |
| GET | `/api/sla?type=&breached=` | Turnaround per item and histogram |
| GET | `/api/documents/{invoices\|loans\|mortgages}` | Documents with computed fields and status |
| GET | `/api/calculator/emi` | EMI, total interest, LTV, EMI-to-income |
| POST | `/api/analyze` | Upload CSVs and re-run the checks |
| POST | `/api/reset` | Re-run on the sample data |
| GET | `/api/report.xlsx` | Download the Excel report |

![API docs](screenshots/api-docs.png)

### Run the web app locally

```bash
# terminal 1: API on http://localhost:8000
source venv/bin/activate
uvicorn api.app:app --reload

# terminal 2: dashboard on http://localhost:5173 (calls the API through a proxy)
cd frontend
npm install
npm run dev
```

Or build the dashboard once and let FastAPI serve everything on port 8000:

```bash
cd frontend && npm install && npm run build && cd ..
uvicorn api.app:app
```

### Storage: Google Sheets

Input data and exception status can live in a Google Sheet, so "Resolved" survives restarts and business users can see the data directly. Without Google settings the app uses the CSV files in `data/` and keeps status in memory.

Setup (one time):

1. In Google Cloud Console: create a project, enable **Google Sheets API** and **Google Drive API**.
2. Create a **service account** and download its JSON key. Never commit this file. `secrets/` and `*service-account*.json` are git-ignored.
3. Create a Google Sheet and **share** it (Editor) with the service account's email.
4. Set the environment variables:

| Variable | Value |
|---|---|
| `GOOGLE_SHEET_ID` | the id in the sheet URL: `/d/<id>/edit` |
| `GOOGLE_SERVICE_ACCOUNT_JSON` | the JSON key's content (for hosting, e.g. Render) |
| `GOOGLE_SERVICE_ACCOUNT_FILE` | or the key file's path (for local runs) |

For local runs, copy `.env.example` to `.env` (git-ignored), fill in the values, and start the app as usual:

```bash
cp .env.example .env       # then edit GOOGLE_SHEET_ID
uvicorn api.app:app
```

On the first start the app fills the sheet with the sample data: one tab per dataset, plus an `exceptions` tab that is rewritten whenever an exception is resolved or re-opened. Uploads from the dashboard are saved to their tabs, but only after the checks run on them without errors. If Google can't be reached, the app falls back to the CSV data and `/api/health` reports the error.

### Deploy

The whole app (API + dashboard) is one Docker image, so it runs on any container host.

**Render (free tier, easiest):** push the repo to GitHub → on [render.com](https://render.com) choose **New → Blueprint** → select the repo. `render.yaml` sets everything up; the app is live at `https://<name>.onrender.com`.

**Any Docker host:**

```bash
docker build -t finance-doc-checker .
docker run -p 8000:8000 finance-doc-checker
```

On Render, add `GOOGLE_SHEET_ID` and `GOOGLE_SERVICE_ACCOUNT_JSON` under **Environment** so the data is stored in Google Sheets. Without them, status changes are kept in memory and reset on restart.

---

## How accuracy is measured

- **Report accuracy %** = items that passed every rule ÷ items processed. An item with two problems counts as one failed item.
- **Checker accuracy:** the sample data has errors planted on purpose, listed in [`data/EXPECTED_ERRORS.md`](data/EXPECTED_ERRORS.md) (20 rule exceptions + 6 SLA breaches). An end-to-end test checks that the tool flags exactly those, with no misses and no false positives.

---

## Project structure

```
finance-doc-checker/
├── main.py                     run everything, print summary, write Excel report
├── api/app.py                  FastAPI backend; also serves the built dashboard
├── frontend/                   React + TypeScript dashboard (Vite, Tailwind, Recharts, lucide)
├── checker/
│   ├── extract.py              load CSVs; read invoice PDFs with pdfplumber
│   ├── finance_math.py         EMI formula, common exception format
│   ├── pipeline.py             runs every check (used by the CLI and the API)
│   ├── storage.py              Google Sheets storage (datasets + exception status)
│   ├── rules_i2p.py            invoice checks (3-way match, duplicates, vendor, PO, PDF vs register)
│   ├── rules_loans.py          loan checks (documents, KYC, interest rate, EMI)
│   ├── rules_mortgage.py       mortgage checks (checklist, LTV, EMI-to-income)
│   └── report.py               Excel report: Exceptions, Summary, SLA
├── data/
│   ├── generate_sample_data.py builds all sample data (fake names, fixed output)
│   ├── EXPECTED_ERRORS.md      every planted error and why it is wrong
│   ├── vendors.csv, purchase_orders.csv, goods_receipts.csv, invoices.csv
│   ├── loans.csv, mortgages.csv
│   └── invoices/               sample invoice PDFs
├── tests/                      rule, end-to-end and API tests (pytest)
├── screenshots/
├── Dockerfile, render.yaml     one-image deploy
└── requirements.txt
```

Rule limits (LTV 80%, EMI-to-income 50%, interest rate 7–18%, KYC format, SLA 24h) are constants at the top of each module, so a policy change is a one-line edit.

All data in this repository is synthetic. No real customer, vendor or company data is used.
