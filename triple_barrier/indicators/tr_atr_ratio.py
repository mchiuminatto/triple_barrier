import pandas as pd
import numpy as np

from triple_barrier.utils import count_decimal_series_max

ATR_PERIOD: int = 14

def true_range(*,
        high: pd.Series,
        low: pd.Series,
        close: pd.Series
        ) -> pd.Series:

    max_hc_1 = pd.concat([high, close.shift(1)], axis=1).max(axis=1)
    min_lc_1 = pd.concat([low, close.shift(1)], axis=1).min(axis=1)
    true_range_value = max_hc_1 - min_lc_1
    decimal_places = count_decimal_series_max(high)
    #return true_range_value.round(decimal_places)
    return true_range_value


def atr(*,
        high: pd.Series,
        low: pd.Series,
        close: pd.Series,
        period: int = ATR_PERIOD
        ) -> pd.Series:
    
    tr = true_range(high=high, low=low, close=close).to_numpy(dtype=float)
    atr = np.full(len(tr), np.nan)
    if len(tr) > period:
        atr[period] = tr[1: period + 1].mean()
        for i in range(period + 1, len(tr)):
            atr[i] =  ((period - 1) * atr[i - 1] + tr[i])/period

    atr_series = pd.Series(atr, index=high.index)
    decimal_places = count_decimal_series_max(high)
    # return atr_series.round(decimal_places)
    return atr_series


def tr_atr_prev_ratio(
        high: pd.Series,
        low: pd.Series,
        close:pd.Series,
        period = ATR_PERIOD
                      ) -> pd.Series:

    tr = true_range(
        high=high,
        low = low,
        close=close)

    atr_prev = atr(high=high,
                   low=low,
                   close=close,
                   period=period).shift(1)

    tr_atr_series = tr / atr_prev.where(atr_prev != 0.0)
    return tr_atr_series

