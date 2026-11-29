"""Simplified PCAF-style financed emissions for commercial real estate (CRE).

Method (simplified from the PCAF Global GHG Accounting and Reporting Standard,
Part A, commercial real estate):

    attribution factor  = outstanding amount / property value at origination
    building emissions  = energy use (kWh/yr) x grid emission factor (kgCO2e/kWh)
    financed emissions  = attribution factor x building emissions

Data quality (DQ) scores here are a simplified 1-5 ladder:
    1 = metered energy data
    3 = energy estimated from floor area x benchmark EUI (building type)
    5 = floor area unknown, estimated from property value (not implemented; raises)
This is a portfolio-analysis teaching tool, not a disclosure-ready calculator.
"""
from dataclasses import dataclass
from typing import Optional
import pandas as pd


@dataclass
class Loan:
    loan_id: str
    outstanding: float            # CAD, outstanding amount at reporting date
    property_value: float         # CAD, value at origination (denominator)
    building_type: str
    region: str
    floor_area_m2: float
    metered_kwh: Optional[float] = None   # actual annual energy, if available


def attribution_factor(outstanding: float, property_value: float) -> float:
    if property_value <= 0:
        raise ValueError("property_value must be positive")
    if outstanding < 0:
        raise ValueError("outstanding must be non-negative")
    # Cap at 1: a lender cannot be attributed more than 100% of an asset.
    return min(outstanding / property_value, 1.0)


def building_emissions(loan: Loan, grid: pd.DataFrame, eui: pd.DataFrame):
    """Return (tCO2e per year, DQ score, kWh used)."""
    ef = grid.loc[loan.region, "kgco2e_per_kwh_grid"]
    if loan.metered_kwh is not None:
        kwh, dq = loan.metered_kwh, 1
    else:
        if loan.floor_area_m2 <= 0:
            raise ValueError("floor_area_m2 required when no metered data")
        kwh = loan.floor_area_m2 * eui.loc[loan.building_type, "eui_kwh_per_m2_year"]
        dq = 3
    return kwh * ef / 1000.0, dq, kwh


def financed_emissions(loan: Loan, grid: pd.DataFrame, eui: pd.DataFrame) -> dict:
    af = attribution_factor(loan.outstanding, loan.property_value)
    tco2e, dq, kwh = building_emissions(loan, grid, eui)
    return {
        "loan_id": loan.loan_id,
        "region": loan.region,
        "building_type": loan.building_type,
        "outstanding": loan.outstanding,
        "attribution_factor": af,
        "building_tco2e": tco2e,
        "financed_tco2e": af * tco2e,
        "floor_area_m2": loan.floor_area_m2,
        "financed_area_m2": af * loan.floor_area_m2,
        "dq_score": dq,
    }


def portfolio_summary(loans, grid: pd.DataFrame, eui: pd.DataFrame):
    """Return (per-loan DataFrame, summary dict)."""
    df = pd.DataFrame([financed_emissions(l, grid, eui) for l in loans])
    total_out = df["outstanding"].sum()
    financed = df["financed_tco2e"].sum()
    financed_area = df["financed_area_m2"].sum()
    summary = {
        "loans": len(df),
        "total_outstanding": total_out,
        "financed_tco2e": financed,
        # physical intensity: kgCO2e per attributed m2
        "intensity_kgco2e_per_m2": financed * 1000.0 / financed_area if financed_area else float("nan"),
        # economic intensity: tCO2e per CAD million outstanding
        "tco2e_per_cad_m": financed / (total_out / 1e6) if total_out else float("nan"),
        # outstanding-weighted DQ score (lower is better)
        "weighted_dq": (df["dq_score"] * df["outstanding"]).sum() / total_out if total_out else float("nan"),
    }
    return df, summary
