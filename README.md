# Real-asset Carbon Accounting Tool (rcat)

Open-source Python tool with two modules that share one calculation core:

1. **Financed emissions (banks):** PCAF-style attribution of building emissions to a lender for a commercial real estate (CRE) loan book. Reports financed tCO2e, physical intensity (kgCO2e/m2), economic intensity (tCO2e per CAD million) and an outstanding-weighted data quality score.
   Before calculating, an **input QA screen** checks the loan book (duplicate IDs, missing values, unknown regions, implausible metered EUIs, attribution above 1) and reports errors, warnings and the share of outstanding that can be calculated.
2. **Data centre carbon (big tech):** Scope 2 under both location-based and market-based methods, hourly carbon-free energy (CFE) score, and annualised embodied carbon of the building and IT equipment.

> **Emission factors are sourced; the portfolio and scenarios are synthetic.** Grid factors and building EUIs in `data/` now carry real citations (ECCC/NIR, EPA eGRID, ENERGY STAR/SCIEU) in a `source` column; embodied intensities are representative published benchmarks (LETI/RIBA, Dell PCFs) to be replaced with project-specific EPDs. The loan book and data-centre configuration are generated synthetic examples, so the **results are illustrative of the method, not real findings.** See `docs/METHODOLOGY.md`.

## Quick start

```bash
pip install -e ".[app,dev]"   # installs the rcat package + Streamlit + pytest
python -m pytest              # 47 tests
rcat                         # worked example of both modules
rcat --standards             # list the governing standards
rcat --loans 100 --region Quebec
streamlit run app.py         # interactive demo
```

After `pip install -e .`, `import rcat` works from any directory and the `rcat`
command is on your PATH. As a library:

```python
from rcat import load_grid_factors, load_eui, portfolio_summary, DataCentre, embodied_lifecycle
from rcat.portfolio import synthetic_portfolio
grid, eui = load_grid_factors(), load_eui()
df, summary = portfolio_summary(synthetic_portfolio(50), grid, eui)
```

## Calculation standards

Each calculation follows a published standard; the factor values in `data/` carry
their own `source` citations and are governed separately. See `src/rcat/standards.py`
and `docs/METHODOLOGY.md`.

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

## What the demo shows (synthetic portfolio, sourced factors)

- A 50-loan synthetic CRE book gives about 21.4 ktCO2e/yr financed emissions, about 36 kgCO2e/m2, with a weighted data quality score of 2.4. Regional grid mix dominates: Alberta-based loans (grid 0.540 kgCO2e/kWh) drive about 92% of the total, while Quebec's hydro grid (0.0017) contributes under half a percent.
- The QA screen, run on the 50 loans plus 5 deliberately flawed synthetic records, blocks 3 (duplicate ID, missing property value, region with no grid factor) and warns on 2 (a metered EUI 1,125x the benchmark median, a loan above property value). 99.7% of submitted outstanding stays calculable.
- For a 10 MW IT data centre, **embodied carbon is about 11% of the footprint on a high-carbon grid but about 95% on a very clean grid**, so construction and hardware matter most exactly where operational emissions are lowest.
- Contracting 100% of annual energy volume as renewables yields only about 71% hourly CFE with a solar/wind-shaped supply profile, which is why annual matching and hourly matching can tell different stories.

## Structure

```
src/rcat/pcaf.py         attribution factor, building emissions, portfolio summary, financed embodied
src/rcat/datacentre.py   Scope 2 (location/market), hourly CFE, embodied carbon
src/rcat/qa.py           input validation and QA report for the loan book
src/rcat/lca.py          EN 15978 / ISO 15686 embodied carbon over a reference study period
src/rcat/standards.py    registry of the standards governing each calculation
src/rcat/portfolio.py    synthetic loan book generator (seeded, deterministic)
src/rcat/factors.py      CSV loaders
src/rcat/cli.py          `rcat` command-line entry point
pyproject.toml           installable package (pip install -e .)
data/                    sourced emission factors, benchmark EUIs, embodied benchmarks (each with a source column)
tests/                   hand-calculated unit tests
docs/METHODOLOGY.md      assumptions, formulas, standards, limitations
docs/WALKTHROUGH.md      feature-by-feature tour of the app and the norm each reflects
app.py                   Streamlit demo
```

New to the tool? [docs/WALKTHROUGH.md](docs/WALKTHROUGH.md) explains every feature
in the app and the industry standard behind it.

## License

MIT - see [LICENSE](LICENSE).

## Limitations

Simplified data quality ladder (scores 1 and 3 only); rule-based input QA with an analyst-chosen EUI screening band, not a sourced benchmark; financed emissions are operational by default, with embodied carbon available as an opt-in EN 15978 term (`financed_embodied`); grid factors are single-year static values and the tool treats a building's whole site energy as electricity (no fuel split); residual-mix factors for Canadian provinces are proxied by the grid factor; embodied intensities are representative benchmarks pending project EPDs; synthetic hourly supply profile; one replacement scenario, no uncertainty analysis; no Scope 1 or refrigerant leakage. The loan book and data-centre scenario are synthetic. Not disclosure-ready.
