"""Synthetic CRE loan portfolio generator. All data is fabricated for demonstration."""
import numpy as np
from .pcaf import Loan


def synthetic_portfolio(n: int = 50, seed: int = 42):
    rng = np.random.default_rng(seed)
    types = ["Office", "Retail", "Multi-unit residential", "Industrial"]
    regions = ["Ontario", "Alberta", "Quebec"]
    loans = []
    for i in range(n):
        area = float(rng.uniform(2_000, 40_000))
        value = area * float(rng.uniform(3_000, 7_000))          # CAD
        outstanding = value * float(rng.uniform(0.3, 0.75))
        metered = None
        if rng.random() < 0.25:                                   # ~25% have metered data
            metered = area * float(rng.uniform(120, 300))
        loans.append(Loan(
            loan_id=f"SYN-{i + 1:03d}",
            outstanding=round(outstanding, 2),
            property_value=round(value, 2),
            building_type=str(rng.choice(types)),
            region=str(rng.choice(regions)),
            floor_area_m2=round(area, 1),
            metered_kwh=None if metered is None else round(metered, 0),
        ))
    return loans


def synthetic_flawed_records():
    """Fixed, deliberately flawed synthetic loans for demonstrating the QA report.

    Each record carries one typical data-entry problem (see ``rcat.qa.CHECKS``).
    Fabricated for demonstration; not drawn from any real loan book.
    """
    return [
        # duplicate of a generated loan id
        Loan("SYN-001", 4e6, 9e6, "Office", "Ontario", 8_000.0),
        # property value missing (recorded as 0)
        Loan("SYN-F02", 3e6, 0.0, "Retail", "Alberta", 6_000.0),
        # region code not in the factor table
        Loan("SYN-F03", 2e6, 5e6, "Office", "Manitoba", 5_000.0),
        # metered energy entered in kWh x 1000 (likely MWh/kWh mix-up)
        Loan("SYN-F04", 2e6, 6e6, "Industrial", "Quebec", 4_000.0, metered_kwh=900_000_000.0),
        # outstanding above property value (e.g. capitalised fees or stale valuation)
        Loan("SYN-F05", 7e6, 6e6, "Multi-unit residential", "Ontario", 9_000.0),
    ]
