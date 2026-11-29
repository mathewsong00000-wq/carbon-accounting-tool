"""Real-asset Carbon Accounting Tool (rcat).

Two modules sharing one set of emission factors:
  - pcaf: PCAF-style financed emissions for commercial real estate loans
  - datacentre: Scope 2 (location/market-based), hourly CFE and embodied carbon
"""

from .factors import load_grid_factors, load_eui
from .pcaf import Loan, attribution_factor, building_emissions, financed_emissions, portfolio_summary
from .datacentre import DataCentre, operational_energy_mwh, scope2_location, scope2_market, hourly_cfe, embodied_annual

__all__ = [
    "load_grid_factors", "load_eui",
    "Loan", "attribution_factor", "building_emissions", "financed_emissions", "portfolio_summary",
    "DataCentre", "operational_energy_mwh", "scope2_location", "scope2_market", "hourly_cfe", "embodied_annual",
]
