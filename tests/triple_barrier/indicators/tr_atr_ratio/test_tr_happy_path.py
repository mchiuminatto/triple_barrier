import pandas as pd
import pandas.testing as pdt


from triple_barrier.indicators import tr_atr_ratio as tra

def test_normal_calculation(load_data: pd.DataFrame):
    df = load_data
    tr = tra.true_range(high=df["high"], low=df["low"], close=df["close"])
    tr.name ="trange"

    pdt.assert_series_equal(df["trange"][-100:], tr[-100:])


def test_atr(load_data: pd.DataFrame):
    df = load_data
    atr14 = tra.atr(high=df["high"], low=df["low"], close=df["close"])
    atr14.name = "atr14"
    pdt.assert_series_equal(df["atr14"][-100:], atr14[-100:], atol=1e-4)


def test_tr_atr_prev_happy_path(load_data: pd.DataFrame):
    df = load_data
    tr_atr_prev = tra.tr_atr_prev_ratio(
        high = df["high"],
        low = df["low"],
        close = df["close"],
        period = 14
    )

    tr_atr_prev.name = "tr_atr_ratio_14_1"
    left_series = df["tr_atr_ratio_14_1"]
    right_series =  tr_atr_prev.round(3)

    pdt.assert_series_equal(left_series[-75:], right_series[-75:], atol=1e-2)

