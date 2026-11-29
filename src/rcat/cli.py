"""Command-line entry point.

Installed as the ``rcat`` command (see pyproject.toml). It runs a worked example
of both modules on a synthetic portfolio with the sourced factors in ``data/``.

    rcat                 # default run (50 synthetic loans, Virginia data centre)
    rcat --loans 100     # bigger synthetic book
    rcat --region Quebec # data centre on a different grid
    rcat --standards     # list the governing standards and exit
"""
import argparse

from .factors import load_grid_factors, load_eui
from .pcaf import portfolio_summary
from .portfolio import synthetic_portfolio
from .datacentre import DataCentre, scope2_location, scope2_market, embodied_lifecycle
from . import standards


def main(argv=None) -> None:
    p = argparse.ArgumentParser(
        prog="rcat",
        description="Real-asset carbon accounting demo (synthetic portfolio, sourced factors).",
    )
    p.add_argument("--loans", type=int, default=50, help="number of synthetic CRE loans")
    p.add_argument("--region", default="Virginia", help="data centre grid region")
    p.add_argument("--standards", action="store_true",
                   help="list the governing standards and exit")
    args = p.parse_args(argv)

    if args.standards:
        print("Calculation standards applied:")
        for s in standards.bibliography():
            print(f"  - {s}")
        return

    grid, eui = load_grid_factors(), load_eui()

    df, s = portfolio_summary(synthetic_portfolio(args.loans), grid, eui)
    print(f"== Financed emissions ({args.loans} synthetic CRE loans) ==")
    print(f"  Financed emissions : {s['financed_tco2e']:>10,.0f}  tCO2e/yr")
    print(f"  Physical intensity : {s['intensity_kgco2e_per_m2']:>10.1f}  kgCO2e/m2")
    print(f"  Economic intensity : {s['tco2e_per_cad_m']:>10.2f}  tCO2e per CAD million")
    print(f"  Weighted DQ score  : {s['weighted_dq']:>10.2f}  (1 best, 5 worst)")

    if args.region not in grid.index:
        raise SystemExit(f"unknown region {args.region!r}; choose from {list(grid.index)}")
    dc = DataCentre(it_load_mw=10, pue=1.2, region=args.region, floor_area_m2=20_000)
    loc, mkt = scope2_location(dc, grid), scope2_market(dc, grid)
    lc = embodied_lifecycle(dc)["modules"]
    print(f"\n== Data centre (10 MW IT, PUE 1.2, {args.region}) ==")
    print(f"  Scope 2 location-based  : {loc:>10,.0f}  tCO2e/yr")
    print(f"  Scope 2 market-based    : {mkt:>10,.0f}  tCO2e/yr")
    print(f"  Embodied, EN 15978 A-C  : {lc['annualized_excl_D_per_year']:>10,.0f}  tCO2e/yr")

    print("\nInputs are synthetic; emission factors are sourced (see data/*.csv).")
    print("Run `rcat --standards` for the method citations.")


if __name__ == "__main__":
    main()
