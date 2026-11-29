import math
import pytest
from rcat import Loan, attribution_factor, financed_emissions, portfolio_summary, load_grid_factors, load_eui
from rcat.portfolio import synthetic_portfolio

grid, eui = load_grid_factors(), load_eui()


def test_attribution_factor_basic():
    assert attribution_factor(30, 100) == pytest.approx(0.3)


def test_attribution_factor_capped_at_one():
    assert attribution_factor(150, 100) == 1.0


def test_attribution_factor_invalid():
    with pytest.raises(ValueError):
        attribution_factor(10, 0)


def test_metered_loan_hand_calc():
    loan = Loan("T1", 5e6, 10e6, "Office", "Alberta", 10_000, metered_kwh=2_000_000)
    r = financed_emissions(loan, grid, eui)
    # 2,000,000 kWh x 0.54 kg/kWh = 1,080 t ; AF 0.5 -> 540 t
    assert r["building_tco2e"] == pytest.approx(1080.0)
    assert r["financed_tco2e"] == pytest.approx(540.0)
    assert r["dq_score"] == 1


def test_estimated_loan_uses_eui_and_dq3():
    loan = Loan("T2", 1e6, 4e6, "Office", "Ontario", 5_000)
    r = financed_emissions(loan, grid, eui)
    # 5,000 m2 x 242 kWh/m2 (Office site EUI) x 0.030 (Ontario) / 1000 = 36.3 t ; AF 0.25 -> 9.075 t
    assert r["financed_tco2e"] == pytest.approx(9.075)
    assert r["dq_score"] == 3


def test_portfolio_summary_consistency():
    loans = synthetic_portfolio(50)
    df, s = portfolio_summary(loans, grid, eui)
    assert s["loans"] == 50
    assert s["financed_tco2e"] == pytest.approx(df["financed_tco2e"].sum())
    assert 1.0 <= s["weighted_dq"] <= 3.0
    assert not math.isnan(s["intensity_kgco2e_per_m2"])


def test_portfolio_is_deterministic():
    a = [l.outstanding for l in synthetic_portfolio(10, seed=1)]
    b = [l.outstanding for l in synthetic_portfolio(10, seed=1)]
    assert a == b
