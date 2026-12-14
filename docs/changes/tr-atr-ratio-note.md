---
title: "TR / ATR(prev) Ratio — Volatility-Spike Filter"
date: "2026-12-14"
---

# TR / ATR(prev) Ratio

**Abbreviations.** *TR* = True Range. *ATR* = Average True Range (Wilder, 1978). *FX* = Foreign Exchange. *NFP* = Non-Farm Payrolls (US jobs report). *IS / OOS* = in-sample / out-of-sample.

## 1. Intuition

Most entry signals assume the market is behaving normally. A sudden volatility spike, such as a news release, a liquidity gap or a stop cascade, breaks that assumption. Spreads widen, fills slip, and price often whips back through the level that triggered the signal. Entries taken on or right after such a bar can fill badly and reverse quickly.

The ratio asks one question: **how big was this bar compared with the bars just before it?** A value near 1 means a normal bar, and a value of 3 or more means the bar travelled three normal bars' worth. Used as a filter, it **stops the strategy from opening positions on sudden volatility spikes**, and optionally for a few bars afterwards, while volatility settles.

Two design choices make it suitable for this:

- **True Range instead of the candle body.** A spike that shoots up 40 pips and falls back has a tiny body but a large TR. A body-based measure would let the most dangerous bars through.
- **The previous bar's ATR as the baseline.** The baseline is fully known before the bar opens, so the spike is never part of its own baseline.

## 2. Theory

**True Range**: the bar's range, extended back to the previous close if price gapped:

$$
TR_t = \max\big(H_t - L_t,\ |H_t - C_{t-1}|,\ |L_t - C_{t-1}|\big) = \max(H_t, C_{t-1}) - \min(L_t, C_{t-1})
$$

**ATR**: Wilder's smoothed average of TR over *n* bars (TA-Lib / JForex convention):

$$
ATR_n = \tfrac{1}{n}\sum_{i=1}^{n} TR_i, \qquad ATR_t = \frac{(n-1)\,ATR_{t-1} + TR_t}{n}
$$

**Ratio**:

$$
R_t = \frac{TR_t}{ATR_{t-1}}
$$

- **No units.** The ratio is comparable across pairs, timeframes and volatility regimes.
- **Warm-up.** The first valid value is at bar *n* + 1. It is undefined if ATR is 0.
- **Lineage.** This is Jack Schwager's *Volatility Ratio* (TR over an average of TR), which flags "wide-range bars" at values around 2. It is not a new indicator.

**Filter rule.** You only know R_t once bar *t* has closed, so the filter blocks entries on bars *t*+1 … *t*+*m*. This is a cool-down: volatility clusters, and the bars right after a spike are often unstable too.

$$
\text{block}_{t+1..t+m} \iff R_t > k
$$

**Notes and caveats**

- **Session effects.** On intraday FX bars, a rolling ATR treats the London and New York opens as spikes every day. If that is a problem, replace ATR_{t−1} with a median TR for the same clock time over previous days (see Boudt, Croux & Laurent, 2011).
- **Choosing k.** Pick *k* in-sample (for example, the 99th percentile of R) and confirm it OOS. Compare the filtered strategy against skipping the **same number of random trades**. If the filter only cuts trade count, it has no edge.
- **0–100 scale (optional).** 100·R/(1+R) puts a normal bar at 50. 100·R²/(1+R²) is Ehlers' Inverse Fisher Transform of ln R. Both keep the order of values, so they skip the same bars as a matching threshold on R.

## 3. Example

EURUSD 5-minute bars, ATR(14) of the previous bar = 8 pips, threshold *k* = 3, cool-down *m* = 3.

| Bar | High | Low | Prev close | TR (pips) | R = TR / 8 | Action |
|---|---|---|---|---|---|---|
| Normal | 1.1006 | 1.0999 | 1.1001 | 7 | 0.88 | trade normally |
| NFP release | 1.1045 | 1.0985 | 1.1000 | 60 | **7.5** | **block entries for the next 3 bars** |

The NFP bar closes near its open (body ≈ 5 pips), so a body-based filter would have missed it. TR catches it.

## 4. Code (Python)

```python
import numpy as np
import pandas as pd


def true_range(high: pd.Series, low: pd.Series, close: pd.Series) -> pd.Series:
    """True Range; NaN on the first bar (no previous close)."""
    prev_close = close.shift(1)
    return pd.concat([high - low, (high - prev_close).abs(), (low - prev_close).abs()],
                     axis=1).max(axis=1, skipna=False)


def wilder_atr(tr: pd.Series, period: int = 14) -> pd.Series:
    """Wilder ATR, TA-Lib seeding: first value at index `period` = mean(TR[1..period])."""
    v = tr.to_numpy(dtype=float)
    atr = np.full(len(v), np.nan)
    if len(v) > period:
        atr[period] = v[1:period + 1].mean()
        for i in range(period + 1, len(v)):
            atr[i] = (atr[i - 1] * (period - 1) + v[i]) / period
    return pd.Series(atr, index=tr.index)


def tr_atr_prev_ratio(df: pd.DataFrame, period: int = 14) -> pd.Series:
    """R_t = TR_t / ATR_{t-1}. Needs 'high', 'low', 'close'. NaN in warm-up or if ATR is 0."""
    tr = true_range(df["high"], df["low"], df["close"])
    atr_prev = wilder_atr(tr, period).shift(1)
    return tr / atr_prev.where(atr_prev != 0.0)


def spike_block(ratio: pd.Series, k: float = 3.0, cooldown: int = 3) -> pd.Series:
    """True on bars where new entries are blocked: the `cooldown` bars after any R_t > k."""
    flag = (ratio > k).astype(int)
    return flag.rolling(cooldown, min_periods=1).max().shift(1).fillna(0).astype(bool)


# Usage
# df["R"] = tr_atr_prev_ratio(df, period=14)
# df["blocked"] = spike_block(df["R"], k=3.0, cooldown=3)
# enter_long = long_signal & ~df["blocked"]
```

The ratio has been checked against TA-Lib's `TRANGE` / `ATR` (differences within floating-point rounding for periods 1, 5, 14 and 50). The first valid value falls at index `period + 1`, the same lookback as the JForex version.

## References

- Wilder, J. W. (1978). *New Concepts in Technical Trading Systems*. Trend Research. Defines TR and ATR.
- Schwager, J. D. (1996). *Schwager on Futures: Technical Analysis*. Wiley. Volatility Ratio and wide-range bars.
- Boudt, K., Croux, C. & Laurent, S. (2011). Robust estimation of intraweek periodicity in volatility and jump detection. *Journal of Empirical Finance*, 18(2), 353–367. Time-of-day volatility baselines for FX.
- Lee, S. S. & Mykland, P. A. (2008). Jumps in financial markets: a new nonparametric test and jump dynamics. *Review of Financial Studies*, 21(6), 2535–2563. Statistical tests for spike detection.
- Ehlers, J. F. (2004). The Inverse Fisher Transform. *Technical Analysis of Stocks & Commodities*, May 2004. Optional 0–100 scaling.
