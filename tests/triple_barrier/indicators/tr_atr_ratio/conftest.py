import pytest
import pandas as pd
from pathlib import Path


COLUMN_NAMES = [
    "time",
    "open",
    "high",
    "low",
    "close",
    "volume",
    "ema50",
    "ema10",
    "tr_atr_ratio_14_1",
    "trange",
    "atr14"
    ]

@pytest.fixture(scope="session")
def load_data() -> pd.DataFrame:
    file_path = f"{Path(__file__).parent}/eurusd_hourly_golden_dataset.csv"
    df = pd.read_csv(
            file_path, 
            sep=";", 
            header=0,
            names=COLUMN_NAMES,
            parse_dates=True
            )
    df["time"] = pd.to_datetime(df["time"])
    df.set_index(["time"], inplace=True)
    df.sort_index(inplace=True)
    return df

    
