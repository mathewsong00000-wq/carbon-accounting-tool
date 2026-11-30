"""Real-asset Carbon Accounting Tool (rcat).

Two modules sharing one set of emission factors:
  - pcaf: PCAF-style financed emissions for commercial real estate loans
  - qa: input validation report for the loan book, run before calculation
  - datacentre: Scope 2 (location/market-based), hourly CFE and embodied carbon

Calculation methods are governed by published standards (GHG Protocol Scope 2,
PCAF, and the building-LCA standards EN 15978 / EN 15804 / ISO 14040 / ISO 14044
/ ISO 14025 / ISO 15686). See ``rcat.standards`` and ``docs/METHODOLOGY.md``.
"""

from .factors import load_grid_factors, load_eui, load_embodied_factors
from .pcaf import (Loan, attribution_factor, building_emissions, financed_emissions,
                   financed_embodied, portfolio_summary)
from .datacentre import (DataCentre, operational_energy_mwh, scope2_location, scope2_market,
                         hourly_cfe, embodied_annual, embodied_lifecycle)
from .lca import (Element, estimated_service_life, replacements_over_rsp,
                  element_embodied_over_rsp, embodied_over_rsp)
from .qa import QAReport, validate_loans, validate_factor_tables
from . import standards

__all__ = [
    "load_grid_factors", "load_eui", "load_embodied_factors",
    "Loan", "attribution_factor", "building_emissions", "financed_emissions",
    "financed_embodied", "portfolio_summary",
    "DataCentre", "operational_energy_mwh", "scope2_location", "scope2_market",
    "hourly_cfe", "embodied_annual", "embodied_lifecycle",
    "Element", "estimated_service_life", "replacements_over_rsp",
    "element_embodied_over_rsp", "embodied_over_rsp",
    "QAReport", "validate_loans", "validate_factor_tables",
    "standards",
]
