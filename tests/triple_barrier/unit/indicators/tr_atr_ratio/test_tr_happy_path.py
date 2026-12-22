from datetime import datetime

import pandas as pd
import pandas.testing as pdt

from triple_barrier import constants as const
import constants as test_const
from triple_barrier.indicators import tr_atr_ratio as tra



def test_normal_calculation(load_golden_data: pd.DataFrame):
    df = load_golden_data
    tr = tra.true_range(high=df[const.HIGH], low=df[const.LOW], close=df[const.CLOSE])
    tr.name = test_const.TRUE_RANGE

    pdt.assert_series_equal(df[test_const.TRUE_RANGE][-100:], tr[-100:])


def test_atr(load_golden_data: pd.DataFrame):
    df = load_golden_data
    atr = tra.atr(high=df[const.HIGH], low=df[const.LOW], close=df[const.CLOSE])
    atr.name = test_const.ATR
    pdt.assert_series_equal(df[test_const.ATR][-100:], atr[-100:], atol=1e-4)


def test_tr_atr_prev_happy_path(load_golden_data: pd.DataFrame):
    df = load_golden_data
    tr_atr_prev = tra.tr_atr_prev_ratio(
        high = df[const.HIGH],
        low = df[const.LOW],
        close = df[const.CLOSE],
        period = 14
    )

    tr_atr_prev.name = test_const.TR_ATR_RATIO
    left_series = df[test_const.TR_ATR_RATIO]
    right_series =  tr_atr_prev.round(3)

    pdt.assert_series_equal(left_series[-75:], right_series[-75:], atol=1e-2)


def test_tr_atr_four_periods(load_four_periods_tr_atr_ratio: pd.DataFrame):
    df = load_four_periods_tr_atr_ratio
    tr_atr_prev = tra.tr_atr_prev_ratio(
        df[const.HIGH],
        df[const.LOW],
        df[const.CLOSE],
        period = 4
    )

    tr_atr_prev.name = test_const.TR_ATR_RATIO
    left_series = df[test_const.TR_ATR_RATIO]
    right_series = tr_atr_prev.round(3)

    pdt.assert_series_equal(left_series[-75:], right_series[-75:], atol=1e-2)

