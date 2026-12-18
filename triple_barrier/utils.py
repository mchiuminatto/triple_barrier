from decimal import Decimal
import pandas as pd


def count_decimal_n(n: float) -> int:

    if pd.isna(n):
        return 0

    exponent = Decimal(repr(n)).as_tuple().exponent
    return max(-exponent, 0)


def count_decimal_series_min(s: pd.Series) -> int:

    decimal = s.map(count_decimal_n)
    return (min(decimal))


def count_decimal_series_max(s: pd.Series) -> int:

    decimal = s.map(count_decimal_n)
    return (max(decimal))
