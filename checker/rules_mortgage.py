"""Mortgage origination checks: document checklist, loan-to-value (LTV), EMI-to-income ratio."""

from checker.finance_math import emi, exception

REQUIRED_DOCS = ["id_proof", "income_proof", "bank_statements", "property_papers"]
MAX_LTV = 0.80              # loan can be at most 80% of the property value
MAX_EMI_TO_INCOME = 0.50    # EMI can be at most 50% of monthly income


def mortgage_ratios(app):
    """Return (ltv, emi_amount, emi_to_income) for one application (a dict-like row)."""
    ltv = app["loan_amount"] / app["property_value"] if app["property_value"] > 0 else None
    monthly_emi = emi(app["loan_amount"], app["interest_rate"], app["tenure_months"])
    ratio = monthly_emi / app["monthly_income"] if app["monthly_income"] > 0 else None
    return ltv, monthly_emi, ratio


def check_mortgages(mortgages):
    """Check every mortgage application. Returns a list of exception dicts."""
    exceptions = []
    for row, app in enumerate(mortgages.to_dict("records"), start=1):
        app_id = app["app_id"]

        def flag(rule, reason):
            exceptions.append(exception(app_id, "Mortgage", rule, reason, row))

        # 1. Document checklist
        missing = [d for d in REQUIRED_DOCS if d not in app["documents_received"]]
        if missing:
            flag("Document checklist", "Missing: " + ", ".join(missing))

        ltv, monthly_emi, ratio = mortgage_ratios(app)

        # 2. Loan-to-value
        if ltv is None:
            flag("LTV", "Property value is missing or zero")
        elif ltv > MAX_LTV:
            flag("LTV", f"LTV {ltv:.1%} > {MAX_LTV:.0%} (loan {app['loan_amount']:,} / "
                        f"property {app['property_value']:,})")

        # 3. EMI-to-income
        if ratio is None:
            flag("EMI-to-income", "Monthly income is missing or zero")
        elif ratio > MAX_EMI_TO_INCOME:
            flag("EMI-to-income", f"EMI {monthly_emi:,.0f} is {ratio:.1%} of monthly income "
                                  f"{app['monthly_income']:,} (limit {MAX_EMI_TO_INCOME:.0%})")

    return exceptions
