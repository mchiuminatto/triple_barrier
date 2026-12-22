import pytest
import pandas as pd
from pathlib import Path

from triple_barrier import constants as const
import constants as test_const


COLUMN_NAMES = [
    const.TIME,
    const.OPEN,
    const.HIGH,
    const.LOW,
    const.CLOSE,
    const.VOLUME,
    test_const.EMA_SLOW,
    test_const.EMA_FAST,
    test_const.TR_ATR_RATIO,
    test_const.TRUE_RANGE,
    test_const.ATR
    ]

def open_data_file(file_name: str) -> pd.DataFrame:
    file_path = f"{Path(__file__).parent}/{file_name}"
    df = pd.read_csv(
        file_path,
        sep=";",
        header=0,
        names=COLUMN_NAMES,
        parse_dates=True
    )

    df["time"] = pd.to_datetime(df["time"], format="%d-%m-%Y %H:%M:%S.%f")
    df.set_index(["time"], inplace=True)
    df.sort_index(inplace=True)
    return df

@pytest.fixture(scope="session")
def load_golden_data() -> pd.DataFrame:
    return open_data_file("eurusd_hourly_golden_dataset.csv")

@pytest.fixture(scope="session")
def load_four_periods_tr_atr_ratio() -> pd.DataFrame:
    return open_data_file("eurusd_hourly_hardcoded_atr_period_issue.csv")





    
