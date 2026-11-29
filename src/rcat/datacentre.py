"""Data centre carbon accounting: Scope 2 (both methods), hourly CFE, embodied carbon.

Scope 2 follows the GHG Protocol Scope 2 Guidance dual-reporting idea:
  location-based = energy x average grid factor
  market-based   = (energy - contracted renewable energy) x residual mix factor
Embodied carbon (Scope 3 category 2, capital goods) is amortised straight-line.
All default parameters are ILLUSTRATIVE.
"""
from dataclasses import dataclass
import numpy as np

HOURS = 8760


@dataclass
class DataCentre:
    it_load_mw: float            # average IT load
    pue: float                   # power usage effectiveness (>= 1.0)
    region: str
    floor_area_m2: float
    building_embodied_kgco2e_per_m2: float = 1200.0   # illustrative
    building_life_years: int = 50
    servers: int = 10_000
    server_embodied_kgco2e: float = 1500.0            # illustrative, per server
    server_refresh_years: int = 5


def operational_energy_mwh(dc: DataCentre) -> float:
    if dc.pue < 1.0:
        raise ValueError("PUE cannot be below 1.0")
    return dc.it_load_mw * dc.pue * HOURS


def scope2_location(dc: DataCentre, grid) -> float:
    """tCO2e/yr, location-based. grid factors in kgCO2e/kWh == tCO2e/MWh."""
    return operational_energy_mwh(dc) * grid.loc[dc.region, "kgco2e_per_kwh_grid"]


def scope2_market(dc: DataCentre, grid, contracted_renewable_mwh: float = 0.0) -> float:
    """tCO2e/yr, market-based. Unmatched energy uses the residual mix factor."""
    energy = operational_energy_mwh(dc)
    unmatched = max(energy - contracted_renewable_mwh, 0.0)
    return unmatched * grid.loc[dc.region, "kgco2e_per_kwh_residual_mix"]


def synthetic_cfe_profile(annual_mwh: float, solar_share: float = 0.5, seed: int = 7) -> np.ndarray:
    """Hourly carbon-free supply (MWh) with a solar-like and wind-like shape, ILLUSTRATIVE."""
    rng = np.random.default_rng(seed)
    h = np.arange(HOURS)
    hod = h % 24
    solar = np.clip(np.sin((hod - 6) / 12 * np.pi), 0, None)
    wind = np.clip(0.5 + 0.3 * np.sin(h / 120) + rng.normal(0, 0.15, HOURS), 0, None)
    shape = solar_share * solar / solar.sum() + (1 - solar_share) * wind / wind.sum()
    return shape * annual_mwh


def hourly_cfe(load_mwh_hourly: np.ndarray, supply_mwh_hourly: np.ndarray) -> float:
    """Hourly carbon-free energy score: sum(min(load, supply)) / sum(load)."""
    load = np.asarray(load_mwh_hourly, dtype=float)
    supply = np.asarray(supply_mwh_hourly, dtype=float)
    if load.shape != supply.shape:
        raise ValueError("load and supply must have the same length")
    return float(np.minimum(load, supply).sum() / load.sum())


def embodied_annual(dc: DataCentre) -> dict:
    """Annualised embodied carbon, tCO2e/yr."""
    building = dc.floor_area_m2 * dc.building_embodied_kgco2e_per_m2 / 1000.0 / dc.building_life_years
    it = dc.servers * dc.server_embodied_kgco2e / 1000.0 / dc.server_refresh_years
    return {"building": building, "it_equipment": it, "total": building + it}
