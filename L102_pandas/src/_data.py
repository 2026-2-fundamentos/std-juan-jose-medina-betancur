from pathlib import Path

import pandas as pd


DATA_DIR = Path(__file__).resolve().parents[1] / "data"


def read_table(filename: str) -> pd.DataFrame:
    return pd.read_csv(DATA_DIR / filename, sep="\t")
