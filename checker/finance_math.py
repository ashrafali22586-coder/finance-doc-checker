"""Shared finance formulas used by the loan and mortgage checks."""


def emi(principal, annual_rate_pct, months):
    """Monthly instalment (EMI) for a loan, using the standard reducing-balance formula.

    EMI = P x r x (1 + r)^n / ((1 + r)^n - 1)
    where P = principal, r = monthly interest rate (annual % / 12 / 100), n = months.
    """
    if months <= 0:
        raise ValueError("months must be positive")
    r = annual_rate_pct / 12 / 100
    if r == 0:
        return principal / months
    growth = (1 + r) ** months
    return principal * r * growth / (growth - 1)


def exception(item_id, item_type, rule, reason, row=None):
    """One exception record in the common format used by every rule module and the report."""
    return {"id": item_id, "type": item_type, "rule": rule, "reason": reason,
            "status": "Open", "row": row}
