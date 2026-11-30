"""Run both modules on synthetic inputs and write outputs to ./outputs."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

import numpy as np
from rcat import (DataCentre, load_grid_factors, load_eui, portfolio_summary, operational_energy_mwh,
                  scope2_location, scope2_market, hourly_cfe, embodied_annual, embodied_lifecycle,
                  financed_embodied, Loan, standards, validate_loans)
from rcat.portfolio import synthetic_portfolio, synthetic_flawed_records
from rcat.datacentre import synthetic_cfe_profile, HOURS

out = Path(__file__).parent / "outputs"
out.mkdir(exist_ok=True)
grid, eui = load_grid_factors(), load_eui()

# --- Input QA: screen the loan book before calculating ---------------------
# The 50 generated loans plus 5 deliberately flawed synthetic records, to show
# what the screen catches. Only the 50 clean loans feed the results below.
qa = validate_loans(synthetic_portfolio(50) + synthetic_flawed_records(), grid, eui)
qa.issues.to_csv(out / "qa_issues.csv", index=False)
q = qa.summary()
print("== Input QA (50 synthetic loans + 5 seeded flawed records) ==")
print(f"Loans screened:           {q['loans']}  (passed {q['loans_passed']}, "
      f"blocked by errors {q['loans_with_errors']}, warnings only {q['loans_with_warnings_only']})")
print(f"Outstanding coverage:     {q['outstanding_coverage']:.1%} of submitted exposure calculable")
print(f"Info notes:               {q['info']} loans estimated from benchmark EUI (DQ 3)")
for _, r in qa.issues[qa.issues["severity"] != "info"].iterrows():
    print(f"  [{r['severity']:7}] {r['check_id']} {r['loan_id']}: {r['message']}")
print()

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

# --- Embodied carbon: EN 15978 life-cycle over a reference study period -----
print("\n== Embodied carbon, EN 15978 modules over a 50-year RSP (data centre) ==")
lc = embodied_lifecycle(dc, building_a4a5=60, building_c=40, building_d=-120,
                        server_a4a5=40, server_c=30, server_d=-200)
m = lc["modules"]
print(f"RSP: {lc['rsp_years']} years   (ISO 15686 service lives: "
      f"building {dc.building_life_years} yr, servers {dc.server_refresh_years} yr)")
print(f"{'Module':26}{'tCO2e / RSP':>14}")
for label, key in [("A initial (A1-A5)", "A_initial"), ("B4 replacement", "B4_replacement"),
                   ("C end of life", "C_end_of_life"), ("Life-cycle A-C total", "total_excl_D")]:
    print(f"{label:26}{m[key]:14,.0f}")
print(f"{'D beyond boundary (sep.)':26}{m['D_beyond_boundary']:14,.0f}")
print(f"{'Annualised A-C':26}{m['annualized_excl_D_per_year']:14,.0f}  tCO2e/yr")
print(f"IT fleet replacements over RSP: {lc['per_element']['it_equipment']['replacements']:.0f}")

# --- Financed embodied carbon: thesis LCA framework added to PCAF -----------
loan = Loan("CRE-demo", outstanding=5e6, property_value=10e6, building_type="Office",
            region="Ontario", floor_area_m2=10_000)
fe = financed_embodied(loan, a1a3_kgco2e_per_m2=320, rsp_years=60,
                       reference_service_life_years=60, a4a5_kgco2e_per_m2=25,
                       c_kgco2e_per_m2=18, module_d_kgco2e_per_m2=-40)
print("\n== Financed embodied carbon (PCAF attribution x EN 15978 embodied) ==")
print(f"Attribution factor {fe['attribution_factor']:.2f} -> financed embodied "
      f"{fe['financed_embodied_tco2e_yr']:.1f} tCO2e/yr (module D {fe['financed_module_d_tco2e_yr']:.1f}, separate)")

# --- Governing standards ----------------------------------------------------
print("\n== Calculation standards applied ==")
for s in standards.bibliography():
    print(f"  - {s}")

print(f"\nOutputs written to {out}")
