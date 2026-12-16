"""Tax rules helper with intentional partial coverage branches for coverage.py analysis."""


def compute_tax(amount: float, region: str = "US", tax_exempt: bool = False) -> float:
    if amount < 0:
        raise ValueError("Amount cannot be negative")
    if tax_exempt:
        return 0.0
    rates = {"US": 0.08, "EU": 0.20, "UK": 0.20, "IN": 0.18}
    if region not in rates:
        return round(amount * 0.10, 2)
    return round(amount * rates[region], 2)
