# Methodology

## 1. Financed emissions (CRE loans)

Simplified from the PCAF Global GHG Accounting and Reporting Standard, commercial real estate.

- Attribution factor: `AF = outstanding amount / property value at origination`, capped at 1.
- Building emissions (tCO2e/yr): `energy (kWh) x grid factor (kgCO2e/kWh) / 1000`.
  - Metered energy if available (DQ score 1).
  - Otherwise `floor area x benchmark EUI` by building type (DQ score 3).
- Financed emissions: `AF x building emissions`.
- Physical intensity: `financed kgCO2e / attributed m2` where attributed area = `AF x floor area`.
- Economic intensity: `financed tCO2e / CAD million outstanding`.
- Portfolio DQ score: outstanding-weighted average (1 best, 5 worst).

Not implemented: DQ scores 2, 4 and 5 (energy labels, area-estimated-from-value), refrigerants, on-site Scope 1 fuel, absolute-emissions trend reporting, and the PCAF treatment of loans with no value at origination.

## 1a. Input QA (before calculation)

`rcat.qa.validate_loans` screens the loan book before any emissions are calculated and
returns an issue list (`outputs/qa_issues.csv` in the demo) plus a coverage summary. It is
separate from the PCAF DQ score: the DQ score grades the *type* of energy data (metered vs.
estimated); QA checks whether the data supplied is *usable and plausible*.

| ID | Severity | Check |
|---|---|---|
| E01 | error | Duplicate `loan_id` (first occurrence kept) |
| E02 | error | Property value missing or not positive |
| E03 | error | Outstanding missing or negative |
| E04 | error | Region has no grid factor |
| E05 | error | No metered energy and no benchmark EUI for the building type |
| E06 | error | No metered energy and floor area missing or not positive |
| E07 | error | Metered energy negative |
| W01 | warning | Outstanding exceeds property value (attribution capped at 1) |
| W02 | warning | Metered EUI outside the screening band around the benchmark median |
| W03 | warning | Metered energy is zero |
| W04 | warning | Metered energy but no floor area (loan drops out of physical intensity) |
| I01 | info | Energy estimated from benchmark EUI (DQ 3) |
| F01 | error | Factor table value missing or not positive |
| F02 | warning | Factor table row without a source citation |

- Loans with errors are excluded from `QAReport.passed_loans`; warnings and info notes do
  not exclude a loan, so a warned loan stays in the results until someone reviews it.
- Coverage = outstanding of passed loans / outstanding submitted. Excluded exposure is a
  coverage gap that a real disclosure would have to state.
- **The W02 band (default 0.25x-4x the sourced median EUI) is an analyst-chosen screening
  parameter, not a sourced benchmark.** It is set wide so it catches likely unit or entry
  errors (for example kWh entered x1000), not ordinary efficient or inefficient buildings.
  It is configurable via `eui_band`.
- The demo screens the 50 generated loans plus 5 fixed, deliberately flawed synthetic
  records (`synthetic_flawed_records`), one per typical problem. Headline results use the 50
  clean loans only.

Limitations: rule-based checks only (no statistical outlier detection, no cross-year
consistency check, since there is no year-over-year data yet); a factor-table error (F01)
is reported but does not by itself exclude loans in that region; no reviewer sign-off or
override workflow.

## 2. Data centre

- Energy: `IT load (MW) x PUE x 8760 h`.
- Location-based Scope 2: `energy x average grid factor`.
- Market-based Scope 2: `(energy - contracted renewable MWh) x residual mix factor`, floored at zero unmatched energy. Dual reporting follows the GHG Protocol Scope 2 Guidance.
- Hourly CFE score: `sum_h min(load_h, supply_h) / sum_h load_h` (flat load vs. a synthetic solar/wind-shaped supply).
- Embodied carbon (Scope 3 category 2, capital goods), straight-line amortised:
  - Building: `area x kgCO2e/m2 / 1000 / design life`.
  - IT equipment: `servers x kgCO2e per server / 1000 / refresh years`.

## 3. Data and sources

Each factor in `data/*.csv` carries its citation in a `source` column. Current sources:

- **Grid intensity, Canada (Ontario, Alberta, Quebec):** ECCC, *Emission Factors and
  Reference Values* v4.0 (Sep 2026), Table 5.1 electricity consumption intensity for
  2023-24, aligned to the National Inventory Report 1990-2024. Ontario 0.030, Alberta
  0.540, Quebec 0.0017 kgCO2e/kWh (consumption-based, CO2e).
- **Grid intensity, US (Virginia, Oregon):** EPA eGRID2023 subregion CO2e output rates -
  SRVC (SERC Virginia/Carolina) 596.3 lb/MWh = 0.270 kgCO2e/kWh for Virginia; NWPP (WECC
  Northwest) 635.3 lb/MWh = 0.288 for Oregon.
- **Residual-mix factors (market-based):** Green-e / Resource Solutions, *2024 Residual
  Mix Emissions Rates* (2022 data) - SRVC 629.1 lb CO2/MWh = 0.285, NWPP 620.5 = 0.281.
  Canada has no published residual mix, so the three Canadian provinces use the grid
  factor as a proxy (noted in the CSV).
- **Benchmark EUIs:** ENERGY STAR Portfolio Manager *Canadian National Median Table*
  (Aug 2023), site EUI by property type, from StatCan SCIEU 2019 and NRCan SECMURBs 2018.
  Converted GJ/m2 to kWh/m2 (x277.8). The tool treats a building's whole site energy as
  electricity (no fuel split), which overstates grid-based emissions for gas-heated stock.
- **Embodied intensities:** representative published benchmarks (LETI / RIBA 2030 for
  buildings; Dell PowerEdge product carbon footprints for servers), not project-specific.
  Replace with Type III EPDs (ISO 14025 / EN 15804) - ideally via EC3 / ecoinvent / OneClick
  LCA - before using any embodied result.

Caveats worth repeating: the eGRID figures were read via a published compilation of the
EPA release and should be confirmed against the EPA eGRID2023 workbook; grid intensity is
CO2e while the residual-mix figures are CO2-only; and every result on a synthetic portfolio
or scenario is illustrative of the method, not a real finding.

## 4. Embodied carbon: EN 15978 life-cycle over a reference study period

`src/rcat/lca.py` implements the calculation method the building-LCA standards
prescribe, in place of a flat amortisation. It is used by the data centre module
(`embodied_lifecycle`) and is available as an opt-in embodied term for the
financed-emissions module (`financed_embodied`).

- **System and framework (ISO 14040 / ISO 14044).** A functional unit (the
  element quantity, e.g. per m2 or per server), a declared boundary (embodied
  GWP of the elements supplied; operational energy is handled separately), and an
  explicit cut-off: transport/construction (A4-A5), end-of-life (C) and module-D
  intensities default to 0 when the user has no sourced value, rather than being
  invented.
- **Component service life (ISO 15686-1 Factors Method).**
  `ESL = RSL x A x B x C x D x E x F x G`, each factor defaulting to 1.0.
- **Life-cycle modules (EN 15804).** Results are reported by module: A1-A3
  product, A4-A5 construction, B4 replacement, C1-C4 end of life, and module D
  (benefits/loads beyond the boundary) **separately**.
- **Aggregation over an RSP (EN 15978).** The reference study period sets how
  many replacement cycles fall inside the boundary:
  `replacements = max(ceil(RSP / ESL) - 1, 0)`. Each installed instance
  (1 initial + replacements) accrues product, construction and end-of-life
  impacts. The life-cycle total is A-C; **module D is never summed into it**.
- **Product data (ISO 14025 / EN 15804).** Intensities are intended to come from
  Type III EPDs developed under a common PCR. The shipped `data/embodied_factors.csv`
  values are representative published benchmarks (LETI/RIBA, Dell PCFs), to be
  replaced with project-specific EPDs.

Replacement convention chosen (EN 15978 permits scenario choice): an element
installed at t=0 is replaced strictly before the RSP ends; the component standing
at RSP end still incurs an end-of-life impact. This is documented so results are
reproducible, not because it is the only admissible scenario.

Consistency: with only A1-A3 data and `RSP = component life`, the annualised A-C
result equals the original `embodied_annual` figure (asserted in
`tests/test_lca.py::test_lifecycle_reduces_to_embodied_annual`).

## 5. Governing standards

`src/rcat/standards.py` records the standard that governs each calculation. Standard
numbers, titles and issuers are public record; the factor *values* in `data/` carry
their own `source` citations and are governed separately (sections 3-4).

| Calculation | Governing standard(s) |
|---|---|
| Attribution factor, financed emissions, data quality | PCAF (2022), Part A |
| Data centre Scope 2 (location + market, dual reporting) | GHG Protocol Scope 2 Guidance (2015) |
| Embodied carbon framework (goal/scope, allocation, cut-off) | ISO 14040:2006, ISO 14044:2006 |
| Component service life (Factors Method) | ISO 15686-1:2011 |
| Life-cycle modules A-D | EN 15804:2012+A2:2019 |
| Building embodied carbon over a reference study period | EN 15978:2011 |
| Form of embodied input data (EPDs) | ISO 14025:2006 |

Impact assessment in the author's thesis uses the EPA TRACI characterisation method;
this tool reports global-warming potential (tCO2e) only and does not implement the
full TRACI impact set.

## 6. Known limitations

- Operational grid factors are static annual values; no hourly or marginal factors.
- Data centre load is flat; the hourly supply profile is synthetic.
- Embodied module intensities (A4-A5, C, D) ship as 0 unless supplied, so a result
  built on A1-A3 only understates the full life cycle - by design, not omission.
- One replacement scenario is modelled; no probabilistic service life or
  uncertainty analysis (the thesis itself explores RSP sensitivity more fully).
- PCAF data-quality ladder implements scores 1 and 3 only; no Scope 1 or refrigerants.
- Input QA is rule-based with an analyst-chosen EUI screening band (see section 1a).
- Not disclosure-ready; a methods demonstrator.

## 7. Verification

`tests/` contains hand-calculated checks (e.g. 2,000,000 kWh x 0.54 kg/kWh = 1,080 t;
AF 0.5 gives 540 t; ISO 15686 ESL and EN 15978 replacement counts; module D excluded
from the A-C total) plus invariants such as hourly CFE below 100% when annual volume
is matched, and QA checks against hand-built flawed loans (e.g. 2e9 kWh over 10,000 m2
= 200,000 kWh/m2, 826x the 242 Office median, flagged W02). 47 tests, run with `python -m pytest`.
