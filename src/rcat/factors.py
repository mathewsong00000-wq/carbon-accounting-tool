"""Loaders for emission factor and benchmark tables.

The grid-factor and EUI CSVs carry sourced values with citations in a `source`
column (ECCC/NIR, EPA eGRID, ENERGY STAR/SCIEU). Embodied intensities are
representative benchmarks to be replaced with project-specific EPDs. Results on
synthetic portfolios or scenarios are illustrative of the method, not real findings.
"""
from pathlib import Path
import pandas as pd

DATA_DIR = Path(__file__).resolve().parents[2] / "data"


def load_grid_factors(path=None) -> pd.DataFrame:
    df = pd.read_csv(path or DATA_DIR / "emission_factors.csv")
    return df.set_index("region")


def load_eui(path=None) -> pd.DataFrame:
    df = pd.read_csv(path or DATA_DIR / "building_eui.csv")
    return df.set_index("building_type")


def load_embodied_factors(path=None) -> pd.DataFrame:
    """Representative EPD-style embodied intensities for the EN 15978 / ISO 15686
    life-cycle engine (``rcat.lca``). Values are representative published benchmarks;
    replace with sourced EPDs (ISO 14025 / EN 15804) for a specific project."""
    df = pd.read_csv(path or DATA_DIR / "embodied_factors.csv")
    return df.set_index("element")
