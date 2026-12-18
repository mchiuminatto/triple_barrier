import pandas as pd

from triple_barrier.utils import (
    count_decimal_n,
    count_decimal_series_max,
    count_decimal_series_min
)


def test_count_decimal_n_decimal_value():
    assert count_decimal_n(1.1234) == 4

def test_count_decimal_n_int_value():
    assert count_decimal_n(1) == 0

def test_count_nan_n_int_value():
    assert count_decimal_n(pd.NA) == 0

def test_count_series():
    series = pd.Series([1.34, 1.345, 1.3456])

    assert count_decimal_series_min(series) == 2
    assert count_decimal_series_max(series) == 4


