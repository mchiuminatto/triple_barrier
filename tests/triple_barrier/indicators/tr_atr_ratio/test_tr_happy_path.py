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
    