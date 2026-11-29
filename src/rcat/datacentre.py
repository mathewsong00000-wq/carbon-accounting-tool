"""Data centre carbon accounting: Scope 2 (both methods), hourly CFE, embodied carbon.

Scope 2 follows the GHG Protocol Scope 2 Guidance (2015) dual-reporting method:
  location-based = energy x average grid factor
  market-based   = (energy - contracted renewable energy) x residual mix factor

Embodied carbon is available two ways:
  - ``embodied_annual``: the original flat straight-line amortisation (kept for
    backward compatibility and quick estimates).
  - ``embodied_lifecycle``: EN 15978 life-cycle modules (A1-A3, A4-A5, B4, C,
    and module D reported separately) over a Reference Study Period, with
    component replacement counts from the ISO 15686-1 Factors Method. This is the
    standards-grounded path; ``embodied_annual`` is its special case when only
    product-stage (A1-A3) data is supplied and the RSP equals the component life.

Grid factors come from the sourced data/emission_factors.csv; the default embodied
intensities are representative benchmarks (see data/embodied_factors.csv) to be
replaced with project/product EPDs. Governing standards: see rcat.standards.
"""
from dataclasses import dataclass
import numpy as np

from .lca import Element, embodied_over_rsp

HOURS = 8760


@dataclass
class DataCentre:
    it_load_mw: float            # average IT load
    pue: float                   # power usage effectiveness (>= 1.0)
    region: str
    floor_area_m2: float
    building_embodied_kgco2e_per_m2: float = 1200.0   # representative benchmark; replace with EPD
    building_life_years: int = 50
    servers: int = 10_000
    server_embodied_kgco2e: float = 1500.0            # representative benchmark per server; replace with EPD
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
    """Hourly carbon-free supply (MWh) with a solar-like and wind-like shape, synthetic (not measured)."""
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
    """Annualised embodied carbon, tCO2e/yr (flat straight-line amortisation).

    Simple product-stage estimate kept for backward compatibility. For the
    standards-based assessment (EN 15978 modules over a reference study period,
    with ISO 15686 service-life-driven replacement), use ``embodied_lifecycle``.
    """
    building = dc.floor_area_m2 * dc.building_embodied_kgco2e_per_m2 / 1000.0 / dc.building_life_years
    it = dc.servers * dc.server_embodied_kgco2e / 1000.0 / dc.server_refresh_years
    return {"building": building, "it_equipment": it, "total": building + it}


def embodied_lifecycle(dc: DataCentre, rsp_years: int = None,
                       building_a4a5: float = 0.0, building_c: float = 0.0, building_d: float = 0.0,
                       server_a4a5: float = 0.0, server_c: float = 0.0, server_d: float = 0.0) -> dict:
    """EN 15978 life-cycle embodied carbon over a Reference Study Period (RSP).

    Models the data centre as two EN 15804 elements - the building shell (service
    life = ``building_life_years``) and the IT fleet (service life =
    ``server_refresh_years``) - and aggregates modules A-C over the RSP with the
    ISO 15686-1 Factors Method driving replacement counts. Module D is reported
    separately, never summed into the A-C total.

    The building's product intensity reuses ``building_embodied_kgco2e_per_m2``
    (A1-A3) and the fleet reuses ``server_embodied_kgco2e`` per server; the
    transport/construction (A4-A5), end-of-life (C) and module-D intensities
    default to 0 so no data is invented. When they are 0 and the RSP equals
    ``building_life_years``, the annualised A-C result equals ``embodied_annual``.
    """
    rsp = int(rsp_years) if rsp_years else dc.building_life_years
    elements = [
        Element(
            name="building",
            quantity=dc.floor_area_m2,
            unit="m2",
            a1a3_kgco2e_per_unit=dc.building_embodied_kgco2e_per_m2,
            a4a5_kgco2e_per_unit=building_a4a5,
            c_kgco2e_per_unit=building_c,
            module_d_kgco2e_per_unit=building_d,
            reference_service_life_years=dc.building_life_years,
        ),
        Element(
            name="it_equipment",
            quantity=dc.servers,
            unit="unit",
            a1a3_kgco2e_per_unit=dc.server_embodied_kgco2e,
            a4a5_kgco2e_per_unit=server_a4a5,
            c_kgco2e_per_unit=server_c,
            module_d_kgco2e_per_unit=server_d,
            reference_service_life_years=dc.server_refresh_years,
        ),
    ]
    return embodied_over_rsp(elements, rsp)
