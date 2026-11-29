import numpy as np
import pytest
from rcat import (DataCentre, operational_energy_mwh, scope2_location, scope2_market,
                  hourly_cfe, embodied_annual, load_grid_factors)
from rcat.datacentre import synthetic_cfe_profile, HOURS

grid = load_grid_factors()
dc = DataCentre(it_load_mw=10, pue=1.2, region="Virginia", floor_area_m2=20_000)


def test_energy():
    assert operational_energy_mwh(dc) == pytest.approx(10 * 1.2 * 8760)


def test_pue_below_one_rejected():
    with pytest.raises(ValueError):
        operational_energy_mwh(DataCentre(10, 0.9, "Virginia", 1000))


def test_location_based_hand_calc():
    # 105,120 MWh x 0.270 t/MWh (Virginia, eGRID2023 SRVC)
    assert scope2_location(dc, grid) == pytest.approx(105_120 * 0.270)


def test_market_based_zero_when_fully_matched():
    assert scope2_market(dc, grid, contracted_renewable_mwh=operational_energy_mwh(dc)) == 0.0


def test_market_uses_residual_mix_when_unmatched():
    # Virginia residual mix 0.285 t/MWh (Green-e 2024, SRVC)
    assert scope2_market(dc, grid) == pytest.approx(105_120 * 0.285)


def test_hourly_cfe_bounds_and_example():
    load = np.array([1.0, 1.0, 1.0, 1.0])
    supply = np.array([2.0, 0.0, 1.0, 0.5])
    assert hourly_cfe(load, supply) == pytest.approx(2.5 / 4)


def test_hourly_cfe_below_annual_match():
    """Matching 100% of annual volume does NOT give 100% hourly CFE."""
    load = np.full(HOURS, operational_energy_mwh(dc) / HOURS)
    supply = synthetic_cfe_profile(operational_energy_mwh(dc))
    assert supply.sum() == pytest.approx(load.sum())
    assert hourly_cfe(load, supply) < 1.0


def test_embodied():
    e = embodied_annual(dc)
    assert e["building"] == pytest.approx(20_000 * 1200 / 1000 / 50)
    assert e["total"] == pytest.approx(e["building"] + e["it_equipment"])
