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
