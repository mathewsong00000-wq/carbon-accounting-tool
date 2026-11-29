"""Registry of the standards that govern how rcat's calculations are performed.

This module does not invent emission factors or benchmarks. It records the
*calculation standards* each part of the tool follows, so that every result can
be traced to the published method that constrains it. Standard numbers, titles,
issuing bodies and years are matters of public record; the factor values in ``data/``
carry their own source citations and are governed separately (see ``docs/METHODOLOGY.md``).

The standards below were identified from the GHG-accounting methods the tool
already applies (GHG Protocol, PCAF) and from the building-LCA standards used in
M. Song's thesis on reference study periods (EN 15978, EN 15804, ISO 14040/44,
ISO 14025, ISO 15686).
"""
from dataclasses import dataclass, field
from typing import Dict, List


@dataclass(frozen=True)
class Standard:
    code: str                 # e.g. "EN 15978:2011"
    title: str
    issuer: str               # ISO, CEN, WRI/WBCSD, PCAF
    governs: str              # one line: what this standard constrains in rcat
    calc_rules: List[str] = field(default_factory=list)   # the concrete rules the code follows

    def citation(self) -> str:
        return f"{self.code} - {self.title} ({self.issuer})"


# ---------------------------------------------------------------------------
# The registry. Keys are short, stable identifiers used throughout the package.
# ---------------------------------------------------------------------------
STANDARDS: Dict[str, Standard] = {
    "iso14040": Standard(
        code="ISO 14040:2006",
        title="Environmental management - Life cycle assessment - Principles and framework",
        issuer="ISO",
        governs="Overall LCA framework for every embodied-carbon calculation.",
        calc_rules=[
            "Define goal, scope, functional unit and system boundary before quantifying.",
            "Structure the study as inventory analysis then impact assessment then interpretation.",
        ],
    ),
    "iso14044": Standard(
        code="ISO 14044:2006",
        title="Environmental management - Life cycle assessment - Requirements and guidelines",
        issuer="ISO",
        governs="Requirements for inventory, allocation and cut-off in embodied-carbon calculations.",
        calc_rules=[
            "Allocation hierarchy: avoid allocation by subdivision/system expansion; "
            "otherwise allocate by a physical relationship; economic allocation last.",
            "State the cut-off criteria used to include or exclude flows.",
            "Report the functional/declared unit with every quantified result.",
        ],
    ),
    "iso14025": Standard(
        code="ISO 14025:2006",
        title="Environmental labels and declarations - Type III environmental declarations - "
              "Principles and procedures",
        issuer="ISO",
        governs="The form of the product data (EPDs) used as embodied-carbon inputs.",
        calc_rules=[
            "Use Type III (EPD) data developed under a Product Category Rule (PCR).",
            "Prefer EPDs verified to a common PCR so declared impacts are comparable.",
        ],
    ),
    "iso15686": Standard(
        code="ISO 15686-1:2011",
        title="Buildings and constructed assets - Service life planning - "
              "Part 1: General principles and framework",
        issuer="ISO",
        governs="How component service life (and therefore replacement counts) is estimated.",
        calc_rules=[
            "Factors Method: Estimated Service Life (ESL) = Reference Service Life (RSL) "
            "x factors A-G (quality, design, execution, indoor, outdoor, use, maintenance).",
            "Each factor defaults to 1.0 and adjusts the RSL up or down.",
        ],
    ),
    "en15804": Standard(
        code="EN 15804:2012+A2:2019",
        title="Sustainability of construction works - Environmental product declarations - "
              "Core rules for the product category of construction products",
        issuer="CEN",
        governs="The life-cycle module definitions (A-D) used to structure embodied carbon.",
        calc_rules=[
            "Report impacts by information module: A1-A3 product, A4-A5 construction, "
            "B1-B7 use, C1-C4 end of life, and module D separately.",
            "Declare biogenic carbon and module D (reuse/recovery/recycling) as separate line items.",
        ],
    ),
    "en15978": Standard(
        code="EN 15978:2011",
        title="Sustainability of construction works - Assessment of environmental performance "
              "of buildings - Calculation method",
        issuer="CEN",
        governs="How building-level embodied carbon is aggregated over a reference study period.",
        calc_rules=[
            "Assess over a declared Reference Study Period (RSP); the RSP sets which "
            "maintenance, replacement and end-of-life processes fall inside the boundary.",
            "Life-cycle total (A-C) excludes module D, which is reported separately.",
            "Recurring replacement (B4) over the RSP is driven by component service life.",
        ],
    ),
    "ghgp_scope2": Standard(
        code="GHG Protocol Scope 2 Guidance (2015)",
        title="GHG Protocol Scope 2 Guidance - an amendment to the Corporate Standard",
        issuer="WRI/WBCSD",
        governs="Electricity (Scope 2) accounting for the data-centre module.",
        calc_rules=[
            "Report both a location-based and a market-based Scope 2 figure (dual reporting).",
            "Location-based uses an average grid emission factor.",
            "Market-based uses contractual instruments, with a residual-mix factor for unmatched load.",
        ],
    ),
    "pcaf": Standard(
        code="PCAF (2022), Part A",
        title="The Global GHG Accounting and Reporting Standard for the Financial Industry - "
              "Part A: Financed Emissions (2nd edition)",
        issuer="PCAF",
        governs="Attribution of asset emissions to the lender in the financed-emissions module.",
        calc_rules=[
            "Attribution factor = outstanding amount / property value at origination (capped at 1).",
            "Financed emissions = attribution factor x building emissions.",
            "Score data quality on a 1 (best) to 5 (worst) scale and report a weighted average.",
        ],
    ),
}

# Which standards govern which calculation in the tool (calc key -> standard keys).
GOVERNS: Dict[str, List[str]] = {
    "financed_emissions": ["pcaf"],
    "building_operational_emissions": ["pcaf", "ghgp_scope2"],
    "scope2": ["ghgp_scope2"],
    "embodied_carbon": ["en15978", "en15804", "iso15686", "iso14040", "iso14044", "iso14025"],
    "service_life": ["iso15686"],
}


def cite(key: str) -> str:
    """Return the full citation for a standard key (e.g. ``cite('en15978')``)."""
    return STANDARDS[key].citation()


def governing(calc: str) -> List[Standard]:
    """Return the Standard objects that govern a named calculation."""
    return [STANDARDS[k] for k in GOVERNS[calc]]


def bibliography() -> List[str]:
    """All citations, sorted, for docs or an 'about' panel."""
    return sorted(s.citation() for s in STANDARDS.values())
