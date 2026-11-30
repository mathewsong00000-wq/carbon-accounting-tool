# Feature walkthrough

A guided tour of the Streamlit app (`app.py`), explaining what each feature does
and the industry norm it reflects. Numbers below come from the shipped synthetic
demo (`run_demo.py`); the portfolio and data-centre scenario are synthetic, so
every result illustrates the method rather than a real finding.

The tool covers two regulated domains that share one calculation core:

1. **Financed emissions** for a bank, under the PCAF standard.
2. **Data-centre carbon** for an operator, under the GHG Protocol Scope 2 Guidance,
   with an embodied-carbon engine built on the building-LCA standard stack.

Each calculation names its governing standard; the factor values in `data/` carry
their own source citations and are governed separately. See `docs/METHODOLOGY.md`
for the formulas, assumptions and limitations.

---

## Global elements

### Disclosure banner

The banner at the top separates two claims that are easy to conflate: the emission
**factors** are sourced (ECCC/NIR, EPA eGRID, ENERGY STAR), while the loan book and
data-centre **inputs** are synthetic. In financed-emissions and ESG reporting, a
number is only as credible as its data provenance. PCAF and the ISSB / California
SB 253 regimes expect a disclosure to state factor sources and flag estimated or
proxy data. Keeping "sourced factors" distinct from "synthetic portfolio" is the
first thing an assurance provider looks for.

### "Calculation standards applied" expander

Lists the governing standard for every calculation: PCAF, GHG Protocol Scope 2,
ISO 14040 / 14044 / 14025, ISO 15686, EN 15804, EN 15978. A disclosure is only
defensible if each number traces to a published method, and naming the standard per
calculation is what the GHG Protocol and assurance frameworks (for example ISAE 3410)
require. Most lightweight carbon tools cite no standard at all.

---

## Tab 1: Financed emissions (CRE)

This tab implements the **PCAF Global GHG Accounting and Reporting Standard, Part A**,
for the commercial real estate asset class. PCAF is the standard banks use to report
Scope 3 Category 15 (financed emissions).

### Synthetic loans slider and random seed

Generates a deterministic synthetic loan book. A real portfolio is confidential, so a
seeded generator lets the method be demonstrated reproducibly. Reproducibility is an
audit requirement, which is why the seed is exposed rather than hidden.

### "Add 5 seeded flawed records" and the Input QA expander

This is the data-quality gate, and it is the most industry-relevant feature on the tab.
Before any emissions are calculated, `validate_loans` screens the book for duplicate
loan IDs, missing property values, unknown regions, implausible metered energy, and
attribution above 1. It reports:

- **errors**, which exclude a loan from the results,
- **warnings**, which flag a loan but keep it pending review, and
- the **share of outstanding that is calculable**.

In the demo, 55 records (50 clean plus 5 deliberately flawed) screen to 52 passed,
3 blocked by errors (duplicate ID, missing property value, region with no grid factor)
and 2 warned (a metered intensity 1,125x the benchmark median, and a loan 1.17x above
its property value). **99.7% of submitted outstanding stays calculable.**

Why this matters: in real financed-emissions work most of the effort is data wrangling,
not arithmetic. PCAF requires an institution to report data **coverage** and the share
of exposure it could not calculate, so "99.7% of outstanding calculable" is exactly the
kind of coverage statement a real disclosure carries. The tool also keeps QA separate
from the PCAF data-quality score below: QA asks whether the data is usable, while the
DQ score grades the data **type**.

### The four headline metrics

For the 50 clean synthetic loans (about CAD 3.0 billion outstanding):

| Metric | Demo value | What it is | Industry norm |
|---|---|---|---|
| Financed tCO2e/yr | 21,436 | Absolute financed emissions | The headline figure in a bank climate report (Scope 3 Cat 15) |
| kgCO2e/m2 | 35.9 | Physical emission intensity | PCAF physical-intensity reporting; compares buildings of different sizes |
| tCO2e per CAD million | 7.16 | Economic intensity | The intensity banks use for target-setting and SBTi financial-sector pathways |
| Weighted DQ score | 2.39 | Outstanding-weighted data quality (1 best, 5 worst) | PCAF mandates a portfolio DQ score so users know how far to trust the number |

Underneath all four sits the **attribution factor** (outstanding divided by property
value at origination, capped at 1), the core PCAF CRE formula. It answers how much of a
building's emissions the lender owns.

### Regional bar chart and loan-level table

The regional split shows grid carbon intensity dominating the result: Alberta loans
(grid 0.540 kgCO2e/kWh) drive about 92% of the total (19,620 of 21,436 tCO2e), while
Quebec's hydro grid (0.0017) contributes under half a percent (60 tCO2e). This is a real
and important pattern in financed emissions: **where** a building sits often matters more
than how efficient it is, because grid factors vary by more than 300x across jurisdictions.
The loan-level table is the audit trail every disclosure needs.

### Honest simplifications

Only PCAF data-quality scores 1 and 3 are implemented; there is no Scope 1 fuel or
refrigerant leakage, and whole-building energy is treated as electricity with no fuel
split. A production PCAF submission would separate fuel from power.

---

## Tab 2: Data centre

This tab covers the two parts that dominate data-centre carbon: operational Scope 2 and
embodied Scope 3.

### Inputs: IT load, PUE, region, floor area

**PUE** (Power Usage Effectiveness) is the Green Grid / Uptime Institute metric: total
facility energy divided by IT energy. A PUE of 1.2 is hyperscale class; legacy enterprise
sits nearer 1.5 to 2.0. Energy equals IT load times PUE times 8,760 hours, the standard
data-centre energy formula.

### Location-based and market-based Scope 2 (two metrics)

This is **GHG Protocol Scope 2 Guidance (2015) dual reporting**, which is mandatory rather
than optional. Every compliant Scope 2 disclosure reports both:

- **Location-based**: energy times the average grid factor (what the physical grid emitted).
- **Market-based**: energy times the residual-mix factor, after subtracting contracted
  renewables (what the operator procured).

The gap between the two is where power purchase agreements and renewable certificates live.
The tool floors unmatched energy at zero and uses a **residual-mix** factor for the
market-based side, the technically correct treatment, since clean energy already claimed by
someone else cannot be claimed again.

### Hourly CFE (carbon-free energy)

This is the frontier metric: **24/7 Carbon-Free Energy**, advanced by Google, Microsoft and
the UN 24/7 CFE Compact. The tool shows that contracting 100% of **annual** energy volume as
renewables still yields only about **71% CFE on an hourly basis**, because solar and wind do
not generate when the load is drawn. That annual-versus-hourly gap is the central nuance in
modern procurement: annual matching, the older convention, overstates how clean an operation
is hour by hour.

### Embodied carbon and the EN 15978 module table

Instead of a flat "embodied divided by lifespan" estimate, the tool applies the building-LCA
standard stack:

- **EN 15978** life-cycle modules, reported separately: A1-A3 product, A4-A5 construction,
  B4 replacement, C end of life, and **module D (benefits and loads beyond the boundary)
  reported on its own and never summed into the A-C total**. Excluding D from the headline
  is a specific EN 15978 rule that is often applied incorrectly.
- **ISO 15686-1 Factors Method** for service life, which sets how many replacement cycles
  fall inside the study period (in the demo, 9 IT-fleet refreshes over a 50-year building RSP).
- Aggregation over a **Reference Study Period** (the RSP slider), the subject of the author's
  thesis on reference study periods in multi-cycle LCA.

The pattern this surfaces is the point. Embodied carbon is about **11% of a data centre's
footprint on a high-carbon grid (Virginia) but about 95% on a very clean grid (Quebec)**.
As grids decarbonize, construction and hardware become the dominant problem, which is where
the industry is heading and where operational-only tools fall short. Embodied carbon is the
fastest-growing area of building and data-centre accounting (LETI, RIBA 2030, forthcoming
EU embodied-carbon limits).

---

## How this reads to a hiring manager

The through-line is **real methods, honest about data**. Two regulated domains share one
calculation core, each tied to its governing standard, each with an explicit data-quality
and coverage story, plus an embodied-carbon engine built on the full building-LCA stack
rather than a shortcut. The synthetic-data labelling and the QA coverage metric are the
details that signal an understanding of how this work is assured, not only how the
arithmetic goes.

One caveat stated plainly: the tool is a **methods demonstrator**, not disclosure-ready
software. The residual-mix proxy for Canadian provinces, the single-year static grid
factors, and the electricity-only treatment of building energy are simplifications
documented in `docs/METHODOLOGY.md`. Naming those limitations is itself the industry norm.
