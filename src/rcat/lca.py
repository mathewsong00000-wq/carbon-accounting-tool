"""Embodied-carbon over a Reference Study Period (RSP).

This module implements the calculation method the building-LCA standards
prescribe, rather than a flat amortisation:

* ISO 14040 / ISO 14044 - LCA framework: a functional unit, a declared system
  boundary, and an explicit cut-off (here: embodied global-warming potential of
  the elements supplied; operational energy is handled elsewhere).
* ISO 15686-1 Factors Method - component service life:
      ESL = RSL x A x B x C x D x E x F x G   (each factor defaults to 1.0)
* EN 15804 - life-cycle information modules A1-A3 (product), A4-A5
  (construction), B (use, here B4 replacement), C1-C4 (end of life) and module D
  (benefits and loads beyond the system boundary, reported separately).
* EN 15978 - building-level aggregation over a Reference Study Period. The RSP
  sets how many replacement cycles fall inside the boundary; the life-cycle
  total (A-C) excludes module D.

Replacement convention (made explicit, as EN 15978 permits scenario choice):
an element installed at t=0 with estimated service life ESL is replaced at
ESL, 2*ESL, ... strictly before the RSP ends, giving

    replacements = max(ceil(RSP / ESL) - 1, 0)

Every installed instance (1 initial + replacements) incurs product (A1-A3) and
construction (A4-A5) impacts and, eventually, an end-of-life (C) impact. Module
D is accrued per instance and reported on its own line, never added to A-C.

Intensities passed in should come from Type III EPDs (ISO 14025 / EN 15804); the
shipped defaults are representative benchmarks. This file invents no data.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, Iterable, Mapping, Optional

# ISO 15686-1 Factors Method factor names, in order A..G.
ISO15686_FACTORS = ("A", "B", "C", "D", "E", "F", "G")


def estimated_service_life(reference_service_life_years: float,
                           factors: Optional[Mapping[str, float]] = None) -> float:
    """ISO 15686-1 Factors Method: ESL = RSL x A x B x C x D x E x F x G.

    ``factors`` is a mapping over any of A..G; missing factors default to 1.0.
    """
    if reference_service_life_years <= 0:
        raise ValueError("reference_service_life_years must be positive")
    esl = float(reference_service_life_years)
    if factors:
        for name, value in factors.items():
            if name not in ISO15686_FACTORS:
                raise ValueError(f"unknown ISO 15686 factor {name!r}; use one of {ISO15686_FACTORS}")
            if value <= 0:
                raise ValueError("ISO 15686 factors must be positive")
            esl *= float(value)
    return esl


def replacements_over_rsp(rsp_years: float, esl_years: float) -> int:
    """Number of replacement cycles inside the RSP (EN 15978 B4 driver)."""
    if rsp_years <= 0:
        raise ValueError("rsp_years must be positive")
    if esl_years <= 0:
        raise ValueError("esl_years must be positive")
    return max(math.ceil(rsp_years / esl_years) - 1, 0)


@dataclass
class Element:
    """One construction element / product, with EPD-style intensities per unit.

    Intensities are kgCO2e per ``unit`` (e.g. per m2, or per server). Only A1-A3
    is required; the construction, end-of-life and module-D intensities default
    to 0 so a caller who only has product-stage data is not forced to invent the
    rest (ISO 14044 cut-off, stated honestly rather than fabricated).
    """
    name: str
    quantity: float
    unit: str = "unit"
    a1a3_kgco2e_per_unit: float = 0.0          # product stage
    a4a5_kgco2e_per_unit: float = 0.0          # transport + construction/installation
    c_kgco2e_per_unit: float = 0.0             # C1-C4 end of life
    module_d_kgco2e_per_unit: float = 0.0      # benefits/loads beyond boundary (often negative)
    reference_service_life_years: float = 60.0
    service_life_factors: Mapping[str, float] = field(default_factory=dict)


def element_embodied_over_rsp(element: Element, rsp_years: float) -> Dict[str, float]:
    """EN 15978 life-cycle embodied carbon for one element over the RSP (kgCO2e)."""
    esl = estimated_service_life(element.reference_service_life_years,
                                 element.service_life_factors)
    n_repl = replacements_over_rsp(rsp_years, esl)
    instances = n_repl + 1  # initial install plus each replacement

    qty = element.quantity
    product = instances * qty * element.a1a3_kgco2e_per_unit            # A1-A3
    construction = instances * qty * element.a4a5_kgco2e_per_unit       # A4-A5
    end_of_life = instances * qty * element.c_kgco2e_per_unit           # C1-C4
    module_d = instances * qty * element.module_d_kgco2e_per_unit       # D (separate)

    # Split product/construction into the initial install (A) and the recurring
    # replacements (B4) so the modules read the way EN 15804 labels them.
    initial_a = qty * (element.a1a3_kgco2e_per_unit + element.a4a5_kgco2e_per_unit)
    replacement_b4 = n_repl * qty * (element.a1a3_kgco2e_per_unit + element.a4a5_kgco2e_per_unit)
    total_excl_d = initial_a + replacement_b4 + end_of_life

    return {
        "esl_years": esl,
        "replacements": float(n_repl),
        "A1-A3_product": product,
        "A4-A5_construction": construction,
        "A_initial": initial_a,
        "B4_replacement": replacement_b4,
        "C_end_of_life": end_of_life,
        "D_beyond_boundary": module_d,
        "total_excl_D": total_excl_d,
        "annualized_excl_D_per_year": total_excl_d / rsp_years,
    }


def embodied_over_rsp(elements: Iterable[Element], rsp_years: float) -> Dict[str, object]:
    """Aggregate embodied carbon across elements over the RSP (EN 15978).

    Returns tonnes CO2e. ``total_excl_D`` is the life-cycle A-C figure; module D
    is reported separately, never summed into it.
    """
    if rsp_years <= 0:
        raise ValueError("rsp_years must be positive")
    elements = list(elements)
    per_element = {}
    agg = {
        "A_initial": 0.0, "B4_replacement": 0.0, "C_end_of_life": 0.0,
        "D_beyond_boundary": 0.0, "total_excl_D": 0.0,
    }
    for el in elements:
        r = element_embodied_over_rsp(el, rsp_years)
        per_element[el.name] = {k: (v / 1000.0 if k not in ("esl_years", "replacements") else v)
                                for k, v in r.items()}
        for k in agg:
            agg[k] += r[k] / 1000.0  # kg -> t

    agg["annualized_excl_D_per_year"] = agg["total_excl_D"] / rsp_years
    return {
        "rsp_years": rsp_years,
        "units": "tCO2e over the RSP (annualized value is tCO2e/yr)",
        "modules": agg,
        "per_element": per_element,
    }
