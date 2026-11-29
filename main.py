"""Finance Document Processing & Exception Checker

Reads invoices, loan and mortgage applications, checks them against business rules,
and writes an Excel report with Exceptions, Summary (accuracy %) and SLA sheets.

Usage:
    python main.py
    python main.py --data-dir data --out output/exception_report.xlsx --sla-hours 24
"""

import argparse
import sys
from pathlib import Path

from checker.extract import load_all
from checker.pipeline import run_checks
from checker.report import build_report


def parse_args():
    parser = argparse.ArgumentParser(description="Check finance documents against business rules.")
    parser.add_argument("--data-dir", default="data", help="folder with the input CSV files (default: data)")
    parser.add_argument("--pdf-dir", default=None,
                        help="folder with invoice PDFs to cross-check (default: <data-dir>/invoices)")
    parser.add_argument("--out", default="output/exception_report.xlsx", help="Excel report path")
    parser.add_argument("--sla-hours", type=float, default=24, help="SLA target in hours (default: 24)")
    return parser.parse_args()


def main():
    args = parse_args()
    data_dir = Path(args.data_dir)
    try:
        datasets = load_all(data_dir)
    except FileNotFoundError as err:
        sys.exit(f"Input file missing: {err.filename}. Run: python data/generate_sample_data.py")

    pdf_dir = Path(args.pdf_dir) if args.pdf_dir else data_dir / "invoices"
    exceptions, pdf_count = run_checks(datasets, pdf_dir)

    summary, sla = build_report(exceptions, datasets, args.out, args.sla_hours)

    # ---- console summary
    print("Finance Document Processing & Exception Checker")
    print("=" * 62)
    if pdf_count:
        print(f"Invoice PDFs read: {pdf_count} (cross-checked with invoice register)\n")
    print(f"{'Type':<10}{'Processed':>10}{'Passed':>8}{'Failed':>8}{'Accuracy':>10}{'Within SLA':>13}")
    for row in summary:
        items = [r for r in sla if row["type"] == "Total" or r["type"] == row["type"]]
        sla_pct = sum(r["within_sla"] for r in items) / len(items) if items else 0
        if row["type"] == "Total":
            print("-" * 62)
        print(f"{row['type']:<10}{row['processed']:>10}{row['passed']:>8}{row['failed']:>8}"
              f"{row['accuracy']:>10.1%}{sla_pct:>13.1%}")

    print(f"\nExceptions found: {len(exceptions)}")
    by_rule = {}
    for e in exceptions:
        by_rule[(e["type"], e["rule"])] = by_rule.get((e["type"], e["rule"]), 0) + 1
    for (item_type, rule), count in sorted(by_rule.items()):
        print(f"  {item_type:<10}{rule:<22}{count:>3}")
    breaches = sum(not r["within_sla"] for r in sla)
    print(f"SLA breaches (> {args.sla_hours:g}h): {breaches}")
    print(f"\nReport written to {args.out}")


if __name__ == "__main__":
    main()
