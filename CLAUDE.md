# CA TOOL: Real-asset Carbon Accounting Tool (package `rcat`)

## Purpose
Portfolio project by Mathew Song to strengthen his resume for two target paths:
1. Sustainability roles at banks and financial institutions (financed emissions, PCAF, ESG reporting).
2. Data centre carbon accounting roles at big tech.
Hiring managers will read the repo, so clarity, honest limitations and verified numbers matter more than feature count.

## About the author
- MASc Civil Engineering (University of Waterloo); thesis on Reference Study Period in multi-cycle life cycle assessment (embodied carbon, circularity dividend, Disassembly Potential metric, NPV/GWP analytics). Thesis is being converted into a journal paper.
- BASc Architectural Engineering; LEED AP GA, LEED AP BD+C expected Nov 2026.
- Tools he knows: Python, Dynamo, Revit, Grasshopper, EnergyPlus, OneClick LCA, OpenLCA, Tally, cove.tool.
- Has an existing open-source service life visualization tool on GitHub (handle: mathewsong00000).
- Based in Toronto. Early-career (analyst/associate level). Knows GHG Protocol Scope 1/2/3, ISSB, California SB 253/261 and financed emissions through literature review, not client work. Never overstate this in docs or resume bullets.

## Layout
- `src/rcat/pcaf.py`: attribution factor, building emissions, portfolio summary (simplified PCAF, CRE)
- `src/rcat/datacentre.py`: Scope 2 location/market-based, hourly CFE, embodied carbon
- `src/rcat/portfolio.py`: seeded synthetic loan generator
- `src/rcat/factors.py`: CSV loaders; `data/*.csv`: factors and benchmark EUIs
- `tests/`, `docs/METHODOLOGY.md`, `run_demo.py`, `app.py` (Streamlit)

## Commands
- `pip install -r requirements.txt`
- `python -m pytest` (15 tests should pass)
- `python run_demo.py`
- `streamlit run app.py`

## Rules
- **Never invent emission factors, benchmarks or citations.** Everything in `data/` is flagged ILLUSTRATIVE until replaced with sourced values (Canada National Inventory Report, EPA eGRID, NRCan/ENERGY STAR, ecoinvent/OneClick). Add the source and year in the CSV and in `docs/METHODOLOGY.md` when replacing.
- All portfolio and data centre inputs are synthetic and labelled as such. Do not present results as real findings.
- Every new calculation needs a hand-calculated unit test. Update README numbers only after rerunning `run_demo.py`.
- Keep `docs/METHODOLOGY.md` honest: list simplifications and limitations whenever behaviour changes.

## Planned next steps (in priority order)
1. Replace placeholder emission factors and EUIs with sourced values and cite them.
2. Add an embodied carbon term to the financed emissions module using the thesis LCA framework (his differentiator).
3. Extend PCAF data quality scores (2, 4, 5) and add year-over-year reporting.
4. Add hourly grid data input for the data centre module in place of the synthetic supply profile.
5. Write a short methodology note and a resume bullet that describes only what the code actually does.
