"""Run both modules on synthetic inputs and write outputs to ./outputs."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

import numpy as np
from rcat import (DataCentre, load_grid_factors, load_eui, portfolio_summary, operational_energy_mwh,
                  scope2_location, scope2_market, hourly_cfe, embodied_annual)
from rcat.portfolio import synthetic_portfolio
from rcat.datacentre import synthetic_cfe_profile, HOURS

out = Path(__file__).parent / "outputs"
out.mkdir(exist_ok=True)
grid, eui = load_grid_factors(), load_eui()

# --- Financed emissions -----------------------------------------------------
df, s = portfolio_summary(synthetic_portfolio(50), grid, eui)
df.to_csv(out / "financed_emissions_by_loan.csv", index=False)
print("== Financed emissions (50 synthetic CRE loans) ==")
print(f"Total outstanding:        CAD {s['total_outstanding']:,.0f}")
print(f"Financed emissions:       {s['financed_tco2e']:,.0f} tCO2e/yr")
print(f"Physical intensity:       {s['intensity_kgco2e_per_m2']:.2f} kgCO2e/m2")
print(f"Economic intensity:       {s['tco2e_per_cad_m']:.2f} tCO2e per CAD m")
print(f"Weighted DQ score:        {s['weighted_dq']:.2f} (1 best, 5 worst)")
print(df.groupby("region")["financed_tco2e"].sum().round(0).to_string())

# --- Data centre ------------------------------------------------------------
print("\n== Data centre (10 MW IT, PUE 1.2) ==")
rows = []
for region in ["Virginia", "Oregon", "Ontario", "Quebec"]:
    dc = DataCentre(it_load_mw=10, pue=1.2, region=region, floor_area_m2=20_000)
    e = operational_energy_mwh(dc)
    emb = embodied_annual(dc)
    rows.append((region, scope2_location(dc, grid), scope2_market(dc, grid), emb["total"], emb["building"]))
print(f"{'Region':10}{'Loc-based':>12}{'Mkt-based':>12}{'Embodied/yr':>13}{'Embodied share':>16}")
for r, loc, mkt, emb, _ in rows:
    print(f"{r:10}{loc:12,.0f}{mkt:12,.0f}{emb:13,.0f}{emb / (loc + emb):16.0%}")

dc = DataCentre(it_load_mw=10, pue=1.2, region="Virginia", floor_area_m2=20_000)
e = operational_energy_mwh(dc)
load = np.full(HOURS, e / HOURS)
print(f"\nContracting 100% of annual volume as renewables gives hourly CFE of "
      f"{hourly_cfe(load, synthetic_cfe_profile(e)):.0%} (annual match 100%).")
print(f"Outputs written to {out}")
