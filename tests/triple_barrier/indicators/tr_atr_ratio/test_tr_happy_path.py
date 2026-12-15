import pandas as pd
import pandas.testing as pdt


from triple_barrier.indicators import tr_atr_ratio as tra

def test_normal_calculation(load_data: pd.DataFrame):
    df = load_data
    tr = tra.trange(df["close"])

    assert pdt.assert_series_equal(df["trange"][-100:], tr[-100:])


