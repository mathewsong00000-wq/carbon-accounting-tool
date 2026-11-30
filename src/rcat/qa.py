"""Input validation and QA report for the financed-emissions loan book.

Runs before any emissions are calculated, the way a reporting team screens
business-unit data before it goes into a disclosure. Each check yields an issue
with a severity:

    error    the loan cannot be calculated as given (it would raise or give a
             meaningless number); it is excluded from ``QAReport.passed_loans``
    warning  the loan can be calculated, but the result needs a reviewer's eye
    info     context a reviewer should know; no action needed

This is separate from the PCAF data quality (DQ) score in ``rcat.pcaf``. The DQ
score says how good the *type* of data is (metered vs. estimated); these checks
say whether the data supplied is *usable and plausible*.

Screening thresholds are analyst-chosen parameters, not sourced benchmarks. The
metered-EUI check compares each loan with the sourced median EUI for its
building type (``data/building_eui.csv``) and flags it when it falls outside a
multiple of that median. The default band (0.25x to 4x) is deliberately wide so
it only catches likely unit or data-entry errors (e.g. kWh entered as MWh); it
is a screening choice, not a statement about the real distribution of EUIs.
"""
from dataclasses import dataclass, field
import math

import pandas as pd

ERROR, WARNING, INFO = "error", "warning", "info"
_SEVERITY_ORDER = {ERROR: 0, WARNING: 1, INFO: 2}

# Check catalogue: id -> (severity, short description). Kept in one place so the
# report, the tests and docs/METHODOLOGY.md describe the same checks.
CHECKS = {
    "E01": (ERROR, "Duplicate loan_id"),
    "E02": (ERROR, "Property value missing or not positive"),
    "E03": (ERROR, "Outstanding amount missing or negative"),
    "E04": (ERROR, "Region has no grid emission factor"),
    "E05": (ERROR, "No metered energy and building type has no benchmark EUI"),
    "E06": (ERROR, "No metered energy and floor area missing or not positive"),
    "E07": (ERROR, "Metered energy is negative"),
    "W01": (WARNING, "Outstanding exceeds property value (attribution capped at 1)"),
    "W02": (WARNING, "Metered EUI outside screening band around benchmark median"),
    "W03": (WARNING, "Metered energy is zero"),
    "W04": (WARNING, "Floor area missing with metered energy (excluded from physical intensity)"),
    "I01": (INFO, "Energy estimated from benchmark EUI (PCAF DQ score 3)"),
    "F01": (ERROR, "Factor value missing or not positive"),
    "F02": (WARNING, "Factor row has no source citation"),
}


def _missing(x) -> bool:
    return x is None or (isinstance(x, float) and math.isnan(x))


@dataclass
class QAReport:
    issues: pd.DataFrame
    passed_loans: list = field(default_factory=list)
    total_loans: int = 0
    total_outstanding: float = 0.0

    def summary(self) -> dict:
        """Counts a reviewer reads first: how much of the book is usable."""
        by_sev = self.issues["severity"].value_counts() if len(self.issues) else pd.Series(dtype=int)
        loan_issues = self.issues[self.issues["loan_id"].notna()] if len(self.issues) else self.issues
        error_ids = set(loan_issues.loc[loan_issues["severity"] == ERROR, "loan_id"]) if len(loan_issues) else set()
        warn_ids = set(loan_issues.loc[loan_issues["severity"] == WARNING, "loan_id"]) if len(loan_issues) else set()
        passed_out = sum(_outstanding_or_zero(l) for l in self.passed_loans)
        return {
            "loans": self.total_loans,
            "loans_passed": len(self.passed_loans),
            "loans_with_errors": len(error_ids),
            "loans_with_warnings_only": len(warn_ids - error_ids),
            "errors": int(by_sev.get(ERROR, 0)),
            "warnings": int(by_sev.get(WARNING, 0)),
            "info": int(by_sev.get(INFO, 0)),
            # share of outstanding that can be calculated; excluded exposure is
            # a coverage gap that a disclosure would need to state
            "outstanding_coverage": passed_out / self.total_outstanding if self.total_outstanding else float("nan"),
        }


def _outstanding_or_zero(loan) -> float:
    o = loan.outstanding
    return 0.0 if _missing(o) or o < 0 else float(o)


def _issue(check_id, loan_id, field_name, value, detail=""):
    sev, desc = CHECKS[check_id]
    # value is stored as text so the column has one type (mixed ids, amounts, None)
    return {"loan_id": loan_id, "check_id": check_id, "severity": sev, "field": field_name,
            "value": None if _missing(value) else str(value), "message": desc + (f": {detail}" if detail else "")}


def validate_factor_tables(grid: pd.DataFrame, eui: pd.DataFrame) -> list:
    """Check the factor tables themselves: positive values and a source per row."""
    issues = []
    for table, col in [(grid, "kgco2e_per_kwh_grid"), (eui, "eui_kwh_per_m2_year")]:
        for key, row in table.iterrows():
            v = row.get(col)
            if _missing(v) or v <= 0:
                issues.append(_issue("F01", None, f"{key}.{col}", v))
            src = row.get("source")
            if _missing(src) or not str(src).strip():
                issues.append(_issue("F02", None, f"{key}.source", src))
    return issues


def validate_loans(loans, grid: pd.DataFrame, eui: pd.DataFrame,
                   eui_band: tuple = (0.25, 4.0)) -> QAReport:
    """Screen a loan book before calculation. Returns a QAReport.

    ``eui_band`` is (low, high) as multiples of the benchmark median EUI for the
    loan's building type; see the module docstring for why it is a screening
    parameter rather than a benchmark.
    """
    low, high = eui_band
    issues = validate_factor_tables(grid, eui)
    seen, passed = set(), []
    total_out = 0.0

    for loan in loans:
        lid = loan.loan_id
        errs_before = sum(1 for i in issues if i["severity"] == ERROR)
        total_out += _outstanding_or_zero(loan)

        if lid in seen:
            issues.append(_issue("E01", lid, "loan_id", lid))
        seen.add(lid)

        pv, out = loan.property_value, loan.outstanding
        if _missing(pv) or pv <= 0:
            issues.append(_issue("E02", lid, "property_value", pv))
        if _missing(out) or out < 0:
            issues.append(_issue("E03", lid, "outstanding", out))
        if not (_missing(pv) or _missing(out)) and pv > 0 and out > pv:
            issues.append(_issue("W01", lid, "outstanding", out, f"{out / pv:.2f}x property value"))

        if loan.region not in grid.index:
            issues.append(_issue("E04", lid, "region", loan.region))

        kwh, area = loan.metered_kwh, loan.floor_area_m2
        area_ok = not _missing(area) and area > 0
        has_bench = loan.building_type in eui.index

        if _missing(kwh):
            if not has_bench:
                issues.append(_issue("E05", lid, "building_type", loan.building_type))
            if not area_ok:
                issues.append(_issue("E06", lid, "floor_area_m2", area))
            if has_bench and area_ok:
                issues.append(_issue("I01", lid, "metered_kwh", None))
        else:
            if kwh < 0:
                issues.append(_issue("E07", lid, "metered_kwh", kwh))
            elif kwh == 0:
                issues.append(_issue("W03", lid, "metered_kwh", kwh))
            if not area_ok:
                issues.append(_issue("W04", lid, "floor_area_m2", area))
            elif kwh > 0 and has_bench:
                median = eui.loc[loan.building_type, "eui_kwh_per_m2_year"]
                ratio = (kwh / area) / median
                if ratio < low or ratio > high:
                    issues.append(_issue("W02", lid, "metered_kwh", kwh,
                                         f"{kwh / area:,.0f} kWh/m2 = {ratio:,.1f}x the "
                                         f"{loan.building_type} median of {median:,.0f}"))

        if sum(1 for i in issues if i["severity"] == ERROR) == errs_before:
            passed.append(loan)

    df = pd.DataFrame(issues, columns=["loan_id", "check_id", "severity", "field", "value", "message"])
    if len(df):
        df = (df.assign(_o=df["severity"].map(_SEVERITY_ORDER))
                .sort_values(["_o", "check_id", "loan_id"], kind="stable", na_position="first")
                .drop(columns="_o").reset_index(drop=True))
    return QAReport(issues=df, passed_loans=passed, total_loans=len(loans), total_outstanding=total_out)
