"""Streamlit demo: streamlit run app.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

import numpy as np
import streamlit as st
from rcat import (DataCentre, load_grid_factors, load_eui, portfolio_summary, operational_energy_mwh,
                  scope2_location, scope2_market, hourly_cfe, embodied_annual)
from rcat.portfolio import synthetic_portfolio
from rcat.datacentre import synthetic_cfe_profile, HOURS

st.set_page_config(page_title="Real-asset Carbon Accounting", layout="wide")
st.title("Real-asset Carbon Accounting Tool")
st.warning("All inputs are synthetic and emission factors are illustrative. Not for disclosure use.")
grid, eui = load_grid_factors(), load_eui()

tab1, tab2 = st.tabs(["Financed emissions (CRE)", "Data centre"])

with tab1:
    n = st.slider("Synthetic loans", 10, 200, 50)
    seed = st.number_input("Random seed", value=42, step=1)
    df, s = portfolio_summary(synthetic_portfolio(n, int(seed)), grid, eui)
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
    dc = DataCentre(it, pue, region, float(area))
    e = operational_energy_mwh(dc)
    loc, mkt = scope2_location(dc, grid), scope2_market(dc, grid, renew * e)
    emb = embodied_annual(dc)
    load = np.full(HOURS, e / HOURS)
    cfe = hourly_cfe(load, synthetic_cfe_profile(e * renew)) if renew > 0 else 0.0
    c = st.columns(4)
    c[0].metric("Location-based tCO2e", f"{loc:,.0f}")
    c[1].metric("Market-based tCO2e", f"{mkt:,.0f}")
    c[2].metric("Embodied tCO2e/yr", f"{emb['total']:,.0f}")
    c[3].metric("Hourly CFE", f"{cfe:.0%}")
