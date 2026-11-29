# Expected errors in the sample data

These rows were made wrong on purpose. A correct run of `python main.py` should flag every one of them
and nothing else. SLA target is 24 hours from received_at to processed_at.

## Invoice (invoices.csv)

| ID | Rule | Why it is wrong |
|---|---|---|
| INV-2003 | SLA breach | Processed in 30 hours (target 24h) |
| INV-2004 | 3-way match | Amount is 1500 more than PO qty x unit price |
| INV-2007 | 3-way match | GRN shows 1 fewer unit received than invoiced (short delivery) |
| INV-2011 | 3-way match | Invoice qty is 3 more than PO and GRN qty |
| INV-2014 | Duplicate | Same vendor + invoice number appears twice (rows 14 and 25) |
| INV-2016 | SLA breach | Processed in 41 hours (target 24h) |
| INV-2019 | Duplicate | Same vendor, amount and date as INV-2018 |
| INV-2020 | 3-way match | No goods receipt (GRN) exists for PO1020 |
| INV-2022 | Unknown vendor | Vendor V099 is not in vendors.csv |
| INV-2023 | Missing PO | PO9999 does not exist |

## Loan (loans.csv)

| ID | Rule | Why it is wrong |
|---|---|---|
| L3004 | Mandatory documents | Missing: agreement |
| L3007 | SLA breach | Processed in 28 hours (target 24h) |
| L3009 | KYC | KYC id is empty |
| L3012 | KYC | KYC id '12AB34' is not in the format 2 letters + 8 digits |
| L3016 | Interest rate | 21.5% is above the 18% maximum |
| L3018 | SLA breach | Processed in 52 hours (target 24h) |
| L3020 | Interest rate | 5.0% is below the 7% minimum |
| L3023 | Mandatory documents | Missing: id_proof, kyc |

## Mortgage (mortgages.csv)

| ID | Rule | Why it is wrong |
|---|---|---|
| M4003 | LTV | Loan is about 86% of property value (limit 80%) |
| M4008 | Document checklist | Missing: income_proof |
| M4010 | SLA breach | Processed in 36 hours (target 24h) |
| M4013 | EMI-to-income | EMI is about 58% of monthly income (limit 50%) |
| M4017 | Document checklist | Missing: property_papers |
| M4017 | LTV | Loan is about 90% of property value (limit 80%) |
| M4021 | EMI-to-income | EMI is about 65% of monthly income (limit 50%) |
| M4024 | SLA breach | Processed in 26 hours (target 24h) |

Total: 20 rule exceptions + 6 SLA breaches.
