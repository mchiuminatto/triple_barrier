# Architecture Decision Record

## March 7th 2024

### Topic: plot barrier with triple barrier with the closing hit event

Regarding some question opened during the analysis of adding the plotting of the closing event to triple barrier, here are the decisions taken:

1. Will triple barriers implement trailing stops?

Not for now, but will be added to TODO list

2. Will dynamic barriers be plotted vertically or horizontally.

Considering that the only vertical barrier and in consequence the trade expiration time, and to be consequent with stop loss and take profit that are price levels and dynamic barrier either, dynamic barrier will be plotted horizontally

3. In the case there are more than one occurrence of a dynamic close event, before the time barrier, only the first one will be considered and plotted.

---

## December 14th 2026

### ADR-002: Proprietary technical indicators subpackage

**Status:** Accepted

#### Context

Users of the library need to calculate features, entry conditions and exit conditions before labeling trades. Today this logic lives in user code (see `docs/examples/strategy.py`), where indicators are computed inline on a DataFrame, mutate it in place and drop rows with `dropna(inplace=True)`. The library will ship its own proprietary technical indicators (the first planned one is an ATR ratio, see branch `TB-51-tb-atr-ratio-plan`) so users can reuse them instead of re-implementing them.

#### Decision

1. Indicators live in a new subpackage `triple_barrier/indicators/`, exported from `triple_barrier/indicators/__init__.py`.
2. Indicators are implemented only as functions, never classes. Each one is a pure function that takes a DataFrame or Series and returns a Series, for example `atr(price, period)`. It does not mutate its input and does not drop rows.
3. The caller decides the output column name and assigns the result, for example `price["atr"] = atr(price, 14)`.
4. Indicators use only the current and past bars, so they cannot introduce look-ahead bias. The warm-up period at the start of the series is returned as `NaN`, and each indicator documents its length.
5. Every indicator has unit tests under `tests/triple_barrier/unit/`.

#### Consequences

- Positive: indicators are reusable and testable, and compose with the existing `Strategy` pattern for entry and exit signals.
- Positive: no hidden side effects on the user's DataFrame.
- Negative: users must handle warm-up `NaN` rows themselves, for example with `dropna()`.
- Negative: the public API surface of the library grows and must be kept stable.
- Decided: indicators are implemented only as plain functions, not classes. Parameterized reuse (for example as dynamic barriers) is done by the caller, with `functools.partial` or a lambda.
