"""Streamlit demo: streamlit run app.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

import numpy as np
import streamlit as st
from rcat import (DataCentre, load_grid_factors, load_eui, portfolio_summary, operational_energy_mwh,
                  scope2_location, scope2_market, hourly_cfe, embodied_annual, embodied_lifecycle,
                  standards, validate_loans)
from rcat.portfolio import synthetic_portfolio, synthetic_flawed_records
from rcat.datacentre import synthetic_cfe_profile, HOURS

st.set_page_config(page_title="Real-asset Carbon Accounting", layout="wide")
st.title("Real-asset Carbon Accounting Tool")
st.warning("Emission factors are sourced (ECCC/NIR, EPA eGRID, ENERGY STAR); embodied "
           "intensities are representative benchmarks. The loan book and data-centre "
           "scenario are synthetic, so results illustrate the method, not real findings. "
           "Not for disclosure use.")

with st.expander("Calculation standards applied"):
    st.caption("Each calculation follows a published standard; factor values carry source citations.")
    for s in standards.STANDARDS.values():
        st.markdown(f"**{s.code}** - {s.title} ({s.issuer})  \n_{s.governs}_")

grid, eui = load_grid_factors(), load_eui()

tab1, tab2 = st.tabs(["Financed emissions (CRE)", "Data centre"])

with tab1:
    n = st.slider("Synthetic loans", 10, 200, 50)
    seed = st.number_input("Random seed", value=42, step=1)
    flawed = st.checkbox("Add 5 seeded flawed records (to see what the QA screen catches)", value=False)
    book = synthetic_portfolio(n, int(seed)) + (synthetic_flawed_records() if flawed else [])
    qa = validate_loans(book, grid, eui)
    q = qa.summary()
    with st.expander(f"Input QA: {q['errors']} errors, {q['warnings']} warnings, "
                     f"{q['outstanding_coverage']:.1%} of outstanding calculable", expanded=flawed):
        st.caption("Errors exclude a loan from the results; warnings need review; info notes "
                   "mark benchmark-estimated energy (PCAF DQ 3). Screening thresholds are "
                   "analyst-chosen, not sourced benchmarks. Loans with warnings stay in the "
                   "results until a reviewer corrects or removes them.")
        show_info = st.checkbox("Show info notes", value=False)
        st.dataframe(qa.issues if show_info else qa.issues[qa.issues["severity"] != "info"])
    df, s = portfolio_summary(qa.passed_loans, grid, eui)
    c = st.columns(4)
    c[0].metric("Financed tCO2e/yr", f"{s['financed_tco2e']:,.0f}")
    c[1].metric("kgCO2e/m2", f"{s['intensity_kgco2e_per_m2']:.1f}")
    c[2].metric("tCO2e per CAD m", f"{s['tco2e_per_cad_m']:.2f}")
    c[3].metric("Weighted DQ score", f"{s['weighted_dq']:.2f}")
    st.bar_chart(df.groupby("region")["financed_tco2e"].sum())
    st.dataframe(df)

with tab2:
    left, right = st.columns(2)
    it = left.number_input("IT load (MW)", 1.0, 200.0, 10.0)
    pue = left.slider("PUE", 1.0, 2.0, 1.2, 0.01)
    region = left.selectbox("Region", list(grid.index))
    area = left.number_input("Floor area (m2)", 1000, 200_000, 20_000)
    renew = right.slider("Contracted renewable share of annual energy", 0.0, 1.0, 0.0, 0.05)
    rsp = right.slider("Reference study period (years), EN 15978", 10, 80, 50, 5)
    dc = DataCentre(it, pue, region, float(area))
    e = operational_energy_mwh(dc)
    loc, mkt = scope2_location(dc, grid), scope2_market(dc, grid, renew * e)
    lc = embodied_lifecycle(dc, rsp_years=rsp)
    emb_annual = lc["modules"]["annualized_excl_D_per_year"]
    load = np.full(HOURS, e / HOURS)
    cfe = hourly_cfe(load, synthetic_cfe_profile(e * renew)) if renew > 0 else 0.0
    c = st.columns(4)
    c[0].metric("Location-based tCO2e", f"{loc:,.0f}")
    c[1].metric("Market-based tCO2e", f"{mkt:,.0f}")
    c[2].metric("Embodied tCO2e/yr (A-C)", f"{emb_annual:,.0f}")
    c[3].metric("Hourly CFE", f"{cfe:.0%}")

    st.caption(f"Embodied carbon by EN 15978 module over a {rsp}-year RSP (tCO2e); "
               f"module D is reported separately, not in the A-C total.")
    mods = lc["modules"]
    st.dataframe({
        "module": ["A initial (A1-A5)", "B4 replacement", "C end of life",
                   "A-C total", "D beyond boundary (separate)"],
        "tCO2e over RSP": [mods["A_initial"], mods["B4_replacement"], mods["C_end_of_life"],
                           mods["total_excl_D"], mods["D_beyond_boundary"]],
    })
