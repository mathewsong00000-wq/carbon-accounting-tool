"""Hand-calculated checks for the EN 15978 / ISO 15686 embodied-carbon engine."""
import math
import pytest
from rcat import (Element, estimated_service_life, replacements_over_rsp,
                  element_embodied_over_rsp, embodied_over_rsp,
                  DataCentre, embodied_annual, embodied_lifecycle)


# --- ISO 15686-1 Factors Method -------------------------------------------
def test_esl_defaults_to_rsl():
    assert estimated_service_life(30) == pytest.approx(30.0)


def test_esl_factors_multiply():
    # RSL 40 x A 0.8 x G 1.25 = 40
    assert estimated_service_life(40, {"A": 0.8, "G": 1.25}) == pytest.approx(40.0)


def test_esl_rejects_bad_factor_name():
    with pytest.raises(ValueError):
        estimated_service_life(30, {"Z": 0.9})


# --- EN 15978 replacement counts over the RSP ------------------------------
def test_replacements_hand_calc():
    assert replacements_over_rsp(60, 30) == 1      # replace once, at year 30
    assert replacements_over_rsp(60, 25) == 2      # ceil(2.4)-1 = 2
    assert replacements_over_rsp(60, 60) == 0      # lasts the whole RSP
    assert replacements_over_rsp(50, 60) == 0      # outlives the RSP


# --- single element, full module breakdown ---------------------------------
def test_element_modules_hand_calc():
    # 100 m2, A1-A3 5, A4-A5 1, C 0.5, D -2 per m2; RSL 30, RSP 60 -> 1 replacement.
    el = Element("wall", quantity=100, unit="m2",
                 a1a3_kgco2e_per_unit=5, a4a5_kgco2e_per_unit=1,
                 c_kgco2e_per_unit=0.5, module_d_kgco2e_per_unit=-2,
                 reference_service_life_years=30)
    r = element_embodied_over_rsp(el, rsp_years=60)
    assert r["replacements"] == 1
    assert r["A_initial"] == pytest.approx(100 * (5 + 1))          # 600
    assert r["B4_replacement"] == pytest.approx(1 * 100 * (5 + 1))  # 600
    assert r["C_end_of_life"] == pytest.approx(2 * 100 * 0.5)       # 100
    assert r["total_excl_D"] == pytest.approx(600 + 600 + 100)      # 1300
    assert r["D_beyond_boundary"] == pytest.approx(2 * 100 * -2)    # -400, separate
    assert r["annualized_excl_D_per_year"] == pytest.approx(1300 / 60)


def test_module_d_excluded_from_total():
    el = Element("x", quantity=1, a1a3_kgco2e_per_unit=10,
                 module_d_kgco2e_per_unit=-5, reference_service_life_years=50)
    r = element_embodied_over_rsp(el, rsp_years=50)
    assert r["D_beyond_boundary"] == pytest.approx(-5)
    assert r["total_excl_D"] == pytest.approx(10)   # D is not netted in


# --- aggregation returns tonnes --------------------------------------------
def test_embodied_over_rsp_aggregates_in_tonnes():
    # 1000 m2 x 300 kg/m2 A1-A3, RSL == RSP so no replacement -> 300,000 kg = 300 t
    el = Element("shell", quantity=1000, a1a3_kgco2e_per_unit=300,
                 reference_service_life_years=50)
    out = embodied_over_rsp([el], rsp_years=50)
    assert out["modules"]["total_excl_D"] == pytest.approx(300.0)
    assert out["modules"]["annualized_excl_D_per_year"] == pytest.approx(300.0 / 50)


# --- the lifecycle engine reduces to the flat amortisation -----------------
def test_lifecycle_reduces_to_embodied_annual():
    """With only A1-A3 data and RSP = building life, EN 15978 annualised A–C
    equals the original flat embodied_annual total."""
    dc = DataCentre(it_load_mw=10, pue=1.2, region="Virginia", floor_area_m2=20_000)
    flat = embodied_annual(dc)["total"]
    lc = embodied_lifecycle(dc)["modules"]["annualized_excl_D_per_year"]
    assert lc == pytest.approx(flat)


def test_lifecycle_server_replacements_counted():
    # Building 50 yr, servers refresh every 5 yr -> 9 replacements over a 50 yr RSP.
    dc = DataCentre(it_load_mw=10, pue=1.2, region="Virginia", floor_area_m2=20_000)
    lc = embodied_lifecycle(dc)
    assert lc["per_element"]["it_equipment"]["replacements"] == 9
    assert lc["per_element"]["building"]["replacements"] == 0
