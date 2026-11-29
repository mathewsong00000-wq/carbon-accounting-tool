"""Loaders for emission factor and benchmark tables.

The shipped CSVs are ILLUSTRATIVE. Replace them with sourced values
(Canada NIR, EPA eGRID, ecoinvent, etc.) before drawing any conclusions.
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
