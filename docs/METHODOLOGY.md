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

## 2. Data centre

- Energy: `IT load (MW) x PUE x 8760 h`.
- Location-based Scope 2: `energy x average grid factor`.
- Market-based Scope 2: `(energy - contracted renewable MWh) x residual mix factor`, floored at zero unmatched energy. Dual reporting follows the GHG Protocol Scope 2 Guidance.
- Hourly CFE score: `sum_h min(load_h, supply_h) / sum_h load_h` (flat load vs. a synthetic solar/wind-shaped supply).
- Embodied carbon (Scope 3 category 2, capital goods), straight-line amortised:
  - Building: `area x kgCO2e/m2 / 1000 / design life`.
  - IT equipment: `servers x kgCO2e per server / 1000 / refresh years`.

## 3. Data and assumptions

Every factor in `data/*.csv` is flagged ILLUSTRATIVE. Sources to use when replacing them:
- Canada's National Inventory Report (grid intensity by province)
- EPA eGRID (US subregions)
- Utility or residual mix publications for market-based factors
- ENERGY STAR Portfolio Manager / NRCan benchmarks for EUI
- OneClick LCA / EC3 / ecoinvent for embodied carbon

## 4. Known limitations

Static annual factors, synthetic supply profile, flat data centre load, no uncertainty analysis, no embodied carbon in the financed-emissions module yet (a natural extension using the author's thesis LCA framework).

## 5. Verification

`tests/` contains hand-calculated checks (e.g. 2,000,000 kWh x 0.54 kg/kWh = 1,080 t; AF 0.5 gives 540 t) plus invariants such as hourly CFE below 100% when annual volume is matched.
