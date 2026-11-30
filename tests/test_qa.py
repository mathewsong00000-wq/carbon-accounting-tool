import pandas as pd
import pytest
from rcat import Loan, load_grid_factors, load_eui
from rcat.qa import validate_loans, validate_factor_tables
from rcat.portfolio import synthetic_portfolio, synthetic_flawed_records

grid, eui = load_grid_factors(), load_eui()


def ids(report):
    return list(report.issues["check_id"])


def test_clean_synthetic_book_has_no_errors_or_warnings():
    r = validate_loans(synthetic_portfolio(50), grid, eui)
    s = r.summary()
    assert s["errors"] == 0 and s["warnings"] == 0
    assert s["loans_passed"] == 50
    assert s["outstanding_coverage"] == pytest.approx(1.0)


def test_shipped_factor_tables_have_values_and_sources():
    assert validate_factor_tables(grid, eui) == []


def test_metered_eui_inside_band_passes():
    # 2,000,000 kWh / 10,000 m2 = 200 kWh/m2; Office median 242 -> 0.83x, inside 0.25-4x
    r = validate_loans([Loan("A", 5e6, 10e6, "Office", "Alberta", 10_000, metered_kwh=2_000_000)], grid, eui)
    assert ids(r) == []


def test_metered_eui_unit_error_flagged():
    # 2,000,000,000 kWh / 10,000 m2 = 200,000 kWh/m2 = 826x the 242 median -> W02
    r = validate_loans([Loan("A", 5e6, 10e6, "Office", "Alberta", 10_000, metered_kwh=2e9)], grid, eui)
    assert ids(r) == ["W02"]
    assert "826" in r.issues.loc[0, "message"]
    assert len(r.passed_loans) == 1          # warnings do not exclude a loan


def test_eui_band_edges():
    # Office median 242; 0.25x = 60.5 kWh/m2 and 4x = 968 kWh/m2 are inside (inclusive)
    at_low = Loan("L", 1, 2, "Office", "Ontario", 1_000, metered_kwh=60_500)
    at_high = Loan("H", 1, 2, "Office", "Ontario", 1_000, metered_kwh=968_000)
    below = Loan("B", 1, 2, "Office", "Ontario", 1_000, metered_kwh=60_000)
    r = validate_loans([at_low, at_high, below], grid, eui)
    assert list(r.issues["loan_id"]) == ["B"]


def test_attribution_above_one_warns():
    # 7m / 6m = 1.17x -> W01 (PCAF calc caps AF at 1)
    r = validate_loans([Loan("A", 7e6, 6e6, "Office", "Ontario", 5_000)], grid, eui)
    assert "W01" in ids(r) and "1.17x" in r.issues.query("check_id == 'W01'")["message"].iloc[0]


@pytest.mark.parametrize("loan, expected", [
    (Loan("A", 1e6, 0.0, "Office", "Ontario", 5_000), "E02"),
    (Loan("A", -1.0, 2e6, "Office", "Ontario", 5_000), "E03"),
    (Loan("A", 1e6, 2e6, "Office", "Manitoba", 5_000), "E04"),
    (Loan("A", 1e6, 2e6, "Hospital", "Ontario", 5_000), "E05"),
    (Loan("A", 1e6, 2e6, "Office", "Ontario", 0.0), "E06"),
    (Loan("A", 1e6, 2e6, "Office", "Ontario", 5_000, metered_kwh=-10.0), "E07"),
    (Loan("A", 1e6, 2e6, "Office", "Ontario", float("nan")), "E06"),
])
def test_blocking_errors_exclude_loan(loan, expected):
    r = validate_loans([loan], grid, eui)
    assert expected in ids(r)
    assert r.passed_loans == []


def test_metered_with_missing_area_is_warning_not_error():
    r = validate_loans([Loan("A", 1e6, 2e6, "Office", "Ontario", 0.0, metered_kwh=500_000)], grid, eui)
    assert ids(r) == ["W04"] and len(r.passed_loans) == 1


def test_duplicate_id_keeps_first():
    a = Loan("D", 1e6, 2e6, "Office", "Ontario", 5_000)
    b = Loan("D", 3e6, 4e6, "Office", "Ontario", 5_000)
    r = validate_loans([a, b], grid, eui)
    assert "E01" in ids(r) and r.passed_loans == [a]


def test_coverage_hand_calc():
    # passed 1m of 1m + 3m submitted -> 25% coverage
    good = Loan("G", 1e6, 2e6, "Office", "Ontario", 5_000)
    bad = Loan("X", 3e6, 6e6, "Office", "Manitoba", 5_000)
    s = validate_loans([good, bad], grid, eui).summary()
    assert s["outstanding_coverage"] == pytest.approx(0.25)
    assert s["loans_with_errors"] == 1 and s["loans_passed"] == 1


def test_seeded_flawed_records_each_trigger_their_check():
    r = validate_loans(synthetic_portfolio(50) + synthetic_flawed_records(), grid, eui)
    flagged = r.issues[r.issues["severity"] != "info"]
    assert sorted(flagged["check_id"]) == ["E01", "E02", "E04", "W01", "W02"]
    assert r.summary()["loans_passed"] == 52


def test_factor_table_missing_source_and_bad_value():
    g = pd.DataFrame({"kgco2e_per_kwh_grid": [0.1, 0.0], "source": ["x", ""]},
                     index=pd.Index(["R1", "R2"], name="region"))
    found = sorted(i["check_id"] for i in validate_factor_tables(g, eui))
    assert found == ["F01", "F02"]
