# Real-asset Carbon Accounting Tool (rcat)

Open-source Python tool with two modules that share one calculation core:

1. **Financed emissions (banks):** PCAF-style attribution of building emissions to a lender for a commercial real estate (CRE) loan book. Reports financed tCO2e, physical intensity (kgCO2e/m2), economic intensity (tCO2e per CAD million) and an outstanding-weighted data quality score.
2. **Data centre carbon (big tech):** Scope 2 under both location-based and market-based methods, hourly carbon-free energy (CFE) score, and annualised embodied carbon of the building and IT equipment.

> **All data in this repository is synthetic or illustrative.** Emission factors in `data/` are placeholders flagged `ILLUSTRATIVE`. Replace them with sourced values (Canada National Inventory Report, EPA eGRID, ecoinvent, etc.) before using results for anything real. See `docs/METHODOLOGY.md`.

## Quick start

```bash
pip install -r requirements.txt
python -m pytest          # 29 tests
python run_demo.py        # writes outputs/financed_emissions_by_loan.csv
streamlit run app.py      # interactive demo
```

## Calculation standards

Each calculation follows a published standard; the factor values in `data/` stay
ILLUSTRATIVE and are governed separately. See `src/rcat/standards.py` and
`docs/METHODOLOGY.md`.

| Calculation | Governing standard(s) |
|---|---|
| Financed emissions, attribution, data quality | PCAF (2022), Part A |
| Data centre Scope 2 (location + market) | GHG Protocol Scope 2 Guidance (2015) |
| Embodied-carbon LCA framework | ISO 14040 / ISO 14044 (2006) |
| Component service life (Factors Method) | ISO 15686-1:2011 |
| Life-cycle modules A-D | EN 15804:2012+A2:2019 |
| Building embodied carbon over a reference study period | EN 15978:2011 |
| EPD input data | ISO 14025:2006 |

The embodied-carbon engine (`src/rcat/lca.py`) assesses life-cycle modules
(A1-A3, A4-A5, B4 replacement, C, and module D reported separately) over a
**reference study period**, with ISO 15686 service lives driving replacement
counts - the method from M. Song's thesis on reference study periods. It reduces
exactly to the previous flat amortisation as a special case.

## What the demo shows (illustrative numbers)

- A 50-loan synthetic CRE book gives about 19.8 ktCO2e/yr financed emissions, about 33 kgCO2e/m2, with a weighted data quality score of 2.4. Regional grid mix dominates: Alberta-based loans drive most of the total.
- For a 10 MW IT data centre, **embodied carbon is about 9% of the footprint on a high-carbon grid but over 90% on a very clean grid**, so construction and hardware matter most exactly where operational emissions are lowest.
- Contracting 100% of annual energy volume as renewables yields only about 71% hourly CFE with a solar/wind-shaped supply profile, which is why annual matching and hourly matching can tell different stories.

## Structure

```
src/rcat/pcaf.py         attribution factor, building emissions, portfolio summary, financed embodied
src/rcat/datacentre.py   Scope 2 (location/market), hourly CFE, embodied carbon
src/rcat/lca.py          EN 15978 / ISO 15686 embodied carbon over a reference study period
src/rcat/standards.py    registry of the standards governing each calculation
src/rcat/portfolio.py    synthetic loan book generator (seeded, deterministic)
src/rcat/factors.py      CSV loaders
data/                    illustrative emission factors, benchmark EUIs, embodied factors
tests/                   hand-calculated unit tests
docs/METHODOLOGY.md      assumptions, formulas, standards, limitations
app.py                   Streamlit demo
```

## Limitations

Simplified data quality ladder (scores 1 and 3 only); financed emissions are operational by default, with embodied carbon available as an opt-in EN 15978 term (`financed_embodied`); single-year static grid factors; synthetic hourly supply profile; illustrative embodied intensities; one replacement scenario, no uncertainty analysis; no Scope 1 or refrigerant leakage. Not disclosure-ready.
