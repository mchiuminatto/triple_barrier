# Tick Data Design for Triple Barrier

Status: design, not implemented · Updated: 2026-10-02

Code snippets are illustrative. Only the ones marked *verified* have been run.

## Contents

1. [Goal and decisions](#1-goal-and-decisions)
2. [Architecture and storage](#2-architecture-and-storage)
3. [Tick ingestion](#3-tick-ingestion)
4. [Tick-precise barrier hits](#4-tick-precise-barrier-hits)
5. [Scaling with Dask](#5-scaling-with-dask)
6. [Intra-trade features](#6-intra-trade-features)
7. [Roadmap and verification](#7-roadmap-and-verification)
8. [References](#8-references)

---

## 1. Goal and decisions

The labeler (`triple_barrier/trade_labeling.py`) finds barrier hits on OHLC bars. Bars have two
limitations:

- They can't give the exact hit time inside a bar.
- When one bar touches both SL and TP, they can't say which came first.
  `Labeler._select_first_hit` then keeps whichever barrier comes first in its list (TP), not the
  one that happened first.

Tick data fixes both. This document describes how ticks are ingested, stored, and used.

| Topic | Decision |
|---|---|
| Storage | MinIO (S3-compatible) for raw ticks, canonical ticks and labeling output |
| Canonical ticks | Parquet: `ts` (UTC, ns), `bid`, `ask`, partitioned by symbol and date |
| Ingestion | Per-source spec: container → reader → transform steps → validation |
| Barrier hits | Ticks held as NumPy arrays; first tick past each level |
| Scale | Dask, one task per symbol-day, NumPy inside each task |
| Extra outputs (last priority) | Intra-trade min/max price and maximum drawdown, with times |

Existing issues to fix along the way:

- `len(high[mask_level_hit] != 0)` in `TakeProfit` and `StopLoss` should be
  `len(high[mask_level_hit]) != 0`.
- The barrier slices `[open_datetime:]` run to the end of the series. They should stop at the
  time barrier.

---

## 2. Architecture and storage

```
 MinIO                           MinIO                                 MinIO
 s3://ticks-raw/<source>/...     s3://ticks/symbol=/date=/             s3://labels/run=<id>/symbol=/date=/
 csv, json, bi5, zip, gz ...     canonical Parquet                     trades + exits + features
          │                              ▲      │                                ▲
          ▼                              │      ▼                                │
   ┌────────────────────────────────────┐   ┌───────────────────────────────────┐
   │ 1. Ingest (per source spec)         │   │ 2. Label (Dask, one task per day) │
   └────────────────────────────────────┘   └───────────────────────────────────┘
```

| Bucket | Content | Written by |
|---|---|---|
| `ticks-raw` | Original vendor files, never modified | Data collection |
| `ticks` | Canonical ticks, `symbol=XXX/date=YYYY-MM-DD/` | Ingestion |
| `ticks-quarantine` | Rejected rows, with the reason | Ingestion |
| `labels` | Labeling results, `run=<id>/symbol=XXX/date=YYYY-MM-DD/` | Labeling |

**Access.** Define one `storage_options` dict, read from environment variables. pandas, fsspec
(through s3fs) and Dask all accept it:

```python
import os

STORAGE = {
    "key": os.environ["MINIO_ACCESS_KEY"],
    "secret": os.environ["MINIO_SECRET_KEY"],
    "client_kwargs": {"endpoint_url": os.environ["MINIO_ENDPOINT"]},   # e.g. http://minio:9000
}

df = pd.read_parquet("s3://ticks/symbol=EURUSD/date=2024-01-02/", storage_options=STORAGE)
```

**Object storage rules:**

- **Write whole partitions.** Objects can't be appended to or renamed, so each partition is
  written in one go. A re-run overwrites the whole partition, which makes ingestion and
  labeling idempotent.
- **Address partitions by exact path.** Build `symbol=EURUSD/date=2024-01-02/` directly instead
  of listing and filtering a whole bucket, because listing is slow on object storage.
- **Aim for one file per symbol-day.** That's tens of MB each. Thousands of tiny objects are slow
  to read.
- **Credentials come from the environment or a secret store, never from specs or code.** Every
  Dask worker needs the same variables and network access to MinIO.

---

## 3. Tick ingestion

Every source is converted to one canonical format, so the rest of the system never deals with
vendor formats.

| Column | Type | Rule |
|---|---|---|
| `ts` | `timestamp[ns, UTC]` | Converted from the source time zone once, at ingestion |
| `bid` | `float64` | `> 0` |
| `ask` | `float64` | `>= bid` |

Partition columns `symbol` and `date` (UTC) come from the object path.

### 3.1 Three layers

Sources differ along three independent axes. Each axis is handled by its own layer:

```
 1. CONTAINER (how it's packed)   2. ENCODING (how it's written)   3. STRUCTURE (how it's shaped)
 zip, gz, lzma, plain             csv, jsonl, bi5, parquet         date+time split, epoch ms,
                                                                   mid+spread, one row per side,
                                                                   symbol in filename, ...
        │                                │                                  │
   fsspec, compression="infer"    reader registry                  ordered list of named steps

 s3://ticks-raw/... ─► [container] ─► [reader] ─► step₁ ─► … ─► stepₙ ─► validate ─► s3://ticks/...
```

Each source has a YAML **spec** that names its container, reader and steps. Adding a source
usually means adding a spec. A new binary encoding needs one reader class, and a new shape
needs one step function.

### 3.2 Spec examples

| Source | Raw data |
|---|---|
| A | `2024.01.02,00:00:01.123,1.10412,1.10415`: date and time in separate columns, local time |
| B | JSON lines `{"t":1704153601123,"sym":"EURUSD","side":"B","px":110412}`: epoch ms, one row per side, integer prices, several symbols per file |
| C | `EURUSD_2024010200_ticks.bi5` (zipped): ms offset from the hour in the filename, ask before bid |

```yaml
# A
container: none
reader: {type: csv, header: null, names: [d, t, bid, ask]}
steps:
  - combine_datetime: {date: d, time: t, format: "%Y.%m.%d %H:%M:%S.%f", tz: "Europe/Athens"}

# B
container: gz
reader: {type: jsonl}
steps:
  - epoch:        {col: t, unit: ms}
  - scale:        {cols: [px], factor: 1.0e-5}
  - split_symbol: {col: sym}
  - pivot_sides:  {side: side, price: px, bid: "B", ask: "A"}

# C
container: zip
reader: {type: bi5, fields: [ms, ask, bid, ask_vol, bid_vol]}
steps:
  - offset_from_path: {regex: "_(\\d{10})_", format: "%Y%m%d%H", offset: ms, unit: ms, tz: UTC}
  - from_path:        {regex: "^([A-Z]{6})_", as: symbol}
  - scale:            {cols: [bid, ask], factor: 1.0e-5}
```

### 3.3 Code skeleton

```python
from dataclasses import dataclass
from typing import Callable, Iterator
import fsspec, pandas as pd, pyarrow as pa

CANONICAL = pa.schema([("ts", pa.timestamp("ns", tz="UTC")),
                       ("bid", pa.float64()), ("ask", pa.float64())])

@dataclass
class Context:                        # shared by the steps of one ingestion run
    path: str = ""
    carry: object = None              # state of stateful steps between chunks

READERS: dict[str, Callable] = {}     # "csv", "jsonl", "bi5", ...
STEPS: dict[str, Callable] = {}       # "epoch", "scale", "pivot_sides", ...

def register(registry, name, stateful=False):
    def deco(fn):
        fn.stateful = stateful
        registry[name] = fn
        return fn
    return deco

@register(READERS, "csv")
def read_csv(f, **opts) -> Iterator[pd.DataFrame]:
    yield from pd.read_csv(f, chunksize=2_000_000, **opts)

@register(STEPS, "combine_datetime")
def combine_datetime(date, time, format, tz):
    def run(df, ctx):
        ts = pd.to_datetime(df[date] + " " + df[time], format=format)
        df["ts"] = ts.dt.tz_localize(tz, ambiguous="infer").dt.tz_convert("UTC")
        return df.drop(columns=[date, time])
    return run

@register(STEPS, "pivot_sides", stateful=True)        # keeps the last quote between chunks
def pivot_sides(side, price, bid, ask):
    def run(df, ctx):
        df["bid"] = df[price].where(df[side] == bid)
        df["ask"] = df[price].where(df[side] == ask)
        df[["bid", "ask"]] = df[["bid", "ask"]].fillna(ctx.carry).ffill()
        ctx.carry = df[["bid", "ask"]].iloc[-1]
        return df.dropna(subset=["bid", "ask"])
    return run

def ingest(raw_paths: list[str], spec: dict, symbol: str, day: str) -> None:
    """One unit of work = one symbol-day. Writes s3://ticks/symbol=/date=/ once."""
    steps = [STEPS[n](**a) for s in spec["steps"] for n, a in s.items()]
    reader = READERS[spec["reader"]["type"]]
    opts = {k: v for k, v in spec["reader"].items() if k != "type"}
    ctx, parts = Context(), []
    for path in raw_paths:
        ctx.path = path
        with fsspec.open(path, compression="infer", **STORAGE) as f:
            for chunk in reader(f, **opts):
                for step in steps:
                    chunk = step(chunk, ctx)
                parts.append(chunk)
    ticks = validate(pd.concat(parts), symbol, day)       # bad rows go to ticks-quarantine
    ticks.to_parquet(f"s3://ticks/symbol={symbol}/date={day}/part-0.parquet",
                     schema=CANONICAL, index=False, storage_options=STORAGE)
```

The unit of work is one symbol-day, so ingestion runs on Dask with the same pattern as labeling
(section 5). If a raw file spans many days (e.g. a monthly CSV), split it by day into staging
objects first.

### 3.4 Step catalogue

| Step | Purpose | Stateful |
|---|---|---|
| `combine_datetime` | Merge date and time columns, localize, convert to UTC | No |
| `epoch` | Epoch s/ms/µs/ns → UTC timestamp | No |
| `offset_from_path` | Base time from the filename + per-row offset | No |
| `from_path` | Extract symbol or date from the filename | No |
| `scale` | Integer points → price | No |
| `mid_spread_to_bid_ask` | `bid = mid − spread/2`, `ask = mid + spread/2` | No |
| `filter` | e.g. keep only L2 level 0 | No |
| `split_symbol` | One output per symbol | No |
| `pivot_sides` | One row per side → bid/ask quote state | Yes |
| `asof_join_files` | Separate bid and ask files → quote state (`merge_asof`) | Yes |
| `custom` | Python function for anything else, e.g. `{fn: "mypkg.vendor_z:fix"}` | Declared |

Stateful steps need state carried between chunks (`ctx.carry`). The runner must know which
steps are stateful.

### 3.5 Validation rules

- **Time:** UTC at ns precision, converted once. At the autumn DST change one local hour repeats.
  Use `ambiguous="infer"`, which needs time-ordered input, or `"raise"` to fail loudly.
- **Prices:** no NaN, `bid > 0`, `ask >= bid`.
- **Order:** sorted by `ts`, with a fixed duplicate policy.
- **Quote state:** when bid and ask arrive separately, a canonical row is the last known bid and
  ask at time *t*. Drop rows before both sides are known.
- **Trade ticks (last price only):** reject them, or store them with an explicit flag. Never
  invent a bid/ask spread.
- **Rejected rows** go to `ticks-quarantine` with a reason, so nothing is silently dropped.
- **Provenance:** store the source spec name and raw object ETags in the Parquet metadata.

The same spec-driven mapping idea is used for OHLC in `docs/changes-spec/add-postgres-adapter`.
Both should share one spec format.

---

## 4. Tick-precise barrier hits

### 4.1 Data layout

Inside a task, one symbol-day of ticks is held as three NumPy arrays sorted by time:
`ts` (int64 ns), `bid` and `ask` (float64). Use plain arrays, not a pandas DataFrame:
per-trade `.loc` slicing adds overhead that dominates when each trade's work is small.

A trade's window is found with binary search, and the slice is a zero-copy view:

```python
s = np.searchsorted(ts, open_ns, side="left")
e = np.searchsorted(ts, limit_ns, side="right")       # stop at the time barrier
```

### 4.2 Side rules

A position is marked at the price it would close at:

| Side | Closes at | TP hit | SL hit |
|---|---|---|---|
| BUY | bid | `bid >= tp` | `bid <= sl` |
| SELL | ask | `ask <= tp` | `ask >= sl` |

### 4.3 First hit

The first hit is the first `True` in a boolean mask over the window. `np.argmax` returns the
first occurrence, so TP and SL are ordered by tick, which resolves the same-bar ambiguity.

```python
def label_batch(ts, bid, ask, trades):
    """trades: DataFrame with open_ns, limit_ns, side (+1/-1), tp, sl."""
    out = []
    for t in trades.itertuples():
        s = np.searchsorted(ts, t.open_ns, side="left")
        e = np.searchsorted(ts, t.limit_ns, side="right")
        px = bid[s:e] if t.side == 1 else ask[s:e]
        tp = px >= t.tp if t.side == 1 else px <= t.tp
        sl = px <= t.sl if t.side == 1 else px >= t.sl
        i_tp = np.argmax(tp) if tp.any() else np.inf
        i_sl = np.argmax(sl) if sl.any() else np.inf
        i = min(i_tp, i_sl)
        kind = "TIME" if i == np.inf else ("TP" if i_tp < i_sl else "SL")
        out.append((t.Index, kind, ts[s + int(i)] if i != np.inf else t.limit_ns))
    return pd.DataFrame(out, columns=["trade", "close-type", "close-ns"])
```

**Example.** A BUY at 1.1000 with TP 1.1020 and SL 1.0985. The 10:00 bar has high 1.1025 and
low 1.0980, so bars alone can't order the hits. The ticks show bid ≤ 1.0985 at 10:07:31 and
bid ≥ 1.1020 at 10:42:05, so the label is SL at 10:07:31.

**Optimization, if needed.** The kernel scans the whole window of each trade. If profiling shows
this is slow, find the hit bar with the existing bar logic first and scan only that bar's ticks
(`bar_start = np.searchsorted(ts, bar_times)`). This doesn't help when intra-trade features are
enabled, because they need the whole window anyway (section 6).

---

## 5. Scaling with Dask

Tick data doesn't fit in memory, so the work is split by time: **one Dask task per
symbol-day**. Each task loads its ticks from MinIO, runs the NumPy kernel for the trades opened
that day, and writes its results back to MinIO.

```
   s3://ticks/  [ day 1 ][ day 2 ][ day 3 ][ day 4 ] ...
   trades:        ↑ ↑      ↑        ↑ ↑ ↑               grouped by open day
   task (day d):  load ticks [d, d + 1 day + max time barrier)   ← overlap for late trades
                  label_batch (+ path_features)                   ← NumPy
                  write s3://labels/run=<id>/symbol=/date=d/      ← from the worker
```

```python
import dask, s3fs
from dask.distributed import Client

def load_ticks(symbol, day, horizon):           # day: UTC pd.Timestamp, horizon: Timedelta
    fs = s3fs.S3FileSystem(**STORAGE)
    days = pd.date_range(day, day + pd.Timedelta("1D") + horizon, freq="D")
    paths = [p for d in days
             if fs.exists(p := f"ticks/symbol={symbol}/date={d:%Y-%m-%d}")]   # skip weekends
    df = pd.concat(pd.read_parquet(f"s3://{p}", columns=["ts", "bid", "ask"],
                                   storage_options=STORAGE) for p in paths)
    df = df[df.ts < day + pd.Timedelta("1D") + horizon]
    return df.ts.to_numpy("datetime64[ns]").view("int64"), df.bid.to_numpy(), df.ask.to_numpy()

@dask.delayed
def run_day(symbol, day, trades_day, run_id, horizon):
    ts, bid, ask = load_ticks(symbol, day, horizon)
    out = label_batch(ts, bid, ask, trades_day)
    out.to_parquet(f"s3://labels/run={run_id}/symbol={symbol}/date={day:%Y-%m-%d}/part-0.parquet",
                   index=False, storage_options=STORAGE)
    return len(out)

client = Client()                     # local cluster, or the address of a remote scheduler
tasks = [run_day(sym, day, g, run_id, max_horizon)
         for (sym, day), g in trades.groupby(["symbol", "open_day"])]
counts = dask.compute(*tasks)
```

`trades` is the entry table produced by the bar-based strategy: open time, side, entry price,
TP and SL levels, time limit.

**Rules:**

- **Task size.** Each Dask task costs roughly 0.2–1 ms of scheduler overhead, so tasks should do
  at least ~100 ms of work. One task per day is right; one task per trade is not.
- **Overlap.** A trade opened at 23:50 can run past midnight. Each task loads ticks up to
  `day + 1 day + max time barrier`.
- **Processes, not threads.** The per-trade loop is Python and holds the GIL, so use
  `dask.distributed` (worker processes) or `scheduler="processes"`.
- **Data stays on workers.** Workers read ticks from MinIO and write results to MinIO. Only small
  summaries (row counts) return to the client. Don't pass tick arrays as task arguments.
- **Memory.** Peak memory per worker ≈ one day plus the overlap of ticks. Size `memory_limit`
  and the number of workers from that.

---

## 6. Intra-trade features

Lowest priority. These features describe the price path between the opening and the closing of
each trade.

| Column | Definition |
|---|---|
| `min-price`, `min-datetime` | Lowest closing-side price in the window, and the first tick where it occurs |
| `max-price`, `max-datetime` | Highest closing-side price in the window, and the first tick where it occurs |
| `max-drawdown` | Largest fall of the open P&L (pips) from its best value so far |
| `max-drawdown-datetime` | Time of the bottom of that fall |
| `max-drawdown-peak-datetime` | Time of the best value it fell from |
| `mae`, `mfe` (optional) | Maximum adverse / favorable excursion from entry, in pips |

**Conventions:**

- **Window:** ticks with `open <= ts <= close`, both ends included. These features are computed
  after the exit (section 4), in the same task.
- **Price side:** bid for a BUY, ask for a SELL (section 4.2).
- **Open P&L:** `side × (price − entry) × 10^pip_decimal_position`, using the same entry price as
  the `profit` column.
- **Drawdown:** measured from the best P&L so far, starting at 0 at entry. A trade that only
  falls therefore has a drawdown from entry, and `max-drawdown >= mae` always holds.
- **Ties:** the first occurrence wins.
- **Edge cases:** no ticks → all values empty. Drawdown 0 → both drawdown times empty.
- **No ticks, no features:** without tick data these columns stay empty. They are never
  estimated from bars, because drawdown depends on the order of ticks inside a bar.

**Example (verified).** A BUY at 1.1000, pip position 4:

| Tick | t1 | t2 | t3 | t4 | t5 | t6 (TP exit) |
|---|---|---|---|---|---|---|
| bid | 1.0998 | 1.1012 | 1.1004 | 1.1015 | 1.0995 | 1.1020 |
| P&L (pips) | −2 | 12 | 4 | 15 | −5 | 20 |
| best so far | 0 | 12 | 12 | 15 | 15 | 20 |
| drawdown | 2 | 0 | 8 | 0 | 20 | 0 |

Result: min 1.0995 at t5; max 1.1020 at t6; max drawdown 20 pips at t5, from the peak at t4;
MAE 5 pips; MFE 20 pips. MAE (5) and max drawdown (20) differ: the trade was never more than
5 pips below entry, but it gave back 20 pips from its best point.

**Kernel (verified)**, called per trade with the window `[s, e)` where `e` includes the closing
tick:

```python
def path_features(ts, px, entry, side, open_ns, pip_decimal_position):
    if len(px) == 0:
        return None
    i_min, i_max = int(np.argmin(px)), int(np.argmax(px))
    pnl = side * (px - entry) * 10**pip_decimal_position
    peak = np.maximum.accumulate(np.maximum(pnl, 0.0))      # best so far, starts at entry
    dd = peak - pnl
    i_trough = int(np.argmax(dd))
    mdd = float(dd[i_trough])
    if mdd == 0.0:
        mdd_ts = peak_ts = None
    else:
        j = int(np.argmax(pnl[: i_trough + 1]))             # first time the peak was reached
        mdd_ts = ts[i_trough]
        peak_ts = ts[j] if pnl[j] > 0 else open_ns          # peak at entry
    return {"min-price": px[i_min], "min-datetime": ts[i_min],
            "max-price": px[i_max], "max-datetime": ts[i_max],
            "max-drawdown": mdd, "max-drawdown-datetime": mdd_ts,
            "max-drawdown-peak-datetime": peak_ts,
            "mae": max(0.0, -pnl.min()), "mfe": max(0.0, pnl.max())}
```

The worked example and two edge cases (only falling from entry, never below a previous best)
were checked by running this function.

---

## 7. Roadmap and verification

In priority order:

1. **Storage and ingestion**
   - `triple_barrier/storage.py`: MinIO settings from environment variables, `STORAGE`, and
     path builders for the buckets in section 2.
   - `triple_barrier/ingest/`: `schema.py`, `readers.py`, `steps.py`, `spec.py` (YAML specs),
     `validate.py`, and `runner.py` (one Dask task per symbol-day).
2. **Tick-precise barriers**
   - `triple_barrier/ticks.py`: `load_ticks` and `label_batch` (section 4.3).
   - `trade_labeling.py`: bound slices by the time barrier and fix the `len(...)` parenthesis.
   - `trading.py`: an optional tick source in `TradingParameters`. Without it, behavior is
     unchanged.
3. **Dask runner for labeling**: `run_day` (section 5), writing to `s3://labels/run=<id>/`.
   Dask (`dask[distributed]`) and `s3fs` become optional dependencies.
4. **Intra-trade features**: `path_features` (section 6), called in `run_day` after the exit.

**Verification:**

- Unit tests for each reader and step on small fixture files, including DST and tie cases.
- Ingestion round trip against a local MinIO container: raw object → canonical partition →
  read back, with the expected schema and row counts; re-running overwrites rather than
  duplicates.
- Barriers: synthetic ticks where one bar touches both SL and TP in a known order; assert the
  winner and time. With no tick source, existing tests stay green.
- Dask: a trade crossing midnight is labeled the same as when run in a single task.
- Intra-trade features: the section 6 example (BUY and mirrored SELL) plus the edge cases.
- Benchmark: one month of EURUSD ticks × ~1k trades, single process vs. Dask.

---

## 8. References

- López de Prado, M. (2018). *Advances in Financial Machine Learning*, Wiley. Ch. 3
  (triple-barrier method), ch. 20 (splitting labeling work into time-based "molecules").
- Hohpe, G. & Woolf, B. (2003). *Enterprise Integration Patterns*:
  [Canonical Data Model](https://www.enterpriseintegrationpatterns.com/patterns/messaging/CanonicalDataModel.html),
  [Normalizer](https://www.enterpriseintegrationpatterns.com/patterns/messaging/Normalizer.html),
  [Pipes and Filters](https://www.enterpriseintegrationpatterns.com/patterns/messaging/PipesAndFilters.html).
- Sweeney, J. (1997). *Maximum Adverse Excursion*, Wiley: MAE/MFE.
- Magdon-Ismail, M. & Atiya, A. (2004). "Maximum drawdown", *Risk*, 17(10).
- Dask: [Delayed](https://docs.dask.org/en/stable/delayed.html),
  [Best practices](https://docs.dask.org/en/stable/best-practices.html),
  [Scheduling](https://docs.dask.org/en/stable/scheduling.html),
  [Connect to remote data](https://docs.dask.org/en/stable/how-to/connect-to-remote-data.html)
  (`storage_options`).
- MinIO: [Python and S3-compatible SDKs](https://min.io/docs/minio/linux/developers/python/minio-py.html);
  [s3fs](https://s3fs.readthedocs.io/en/latest/) (`client_kwargs={"endpoint_url": ...}`).
- fsspec: [`fsspec.open`](https://filesystem-spec.readthedocs.io/en/latest/api.html#fsspec.open)
  (`compression="infer"`).
- NumPy: [`searchsorted`](https://numpy.org/doc/stable/reference/generated/numpy.searchsorted.html),
  [`argmax`](https://numpy.org/doc/stable/reference/generated/numpy.argmax.html),
  [`ufunc.accumulate`](https://numpy.org/doc/stable/reference/generated/numpy.ufunc.accumulate.html).
- pandas: [`tz_localize`](https://pandas.pydata.org/docs/reference/api/pandas.Series.dt.tz_localize.html),
  [`merge_asof`](https://pandas.pydata.org/docs/reference/api/pandas.merge_asof.html).
- Dukascopy `.bi5`: documented by community readers such as
  [`dukascopy-node`](https://github.com/Leo4815162342/dukascopy-node). Verify the field order
  against your own files.
