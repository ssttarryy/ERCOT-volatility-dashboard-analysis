"""Volatility metric registry and heatmap builders. No UI code here.

Each Metric turns the filtered price frame into a per-row value Series; the
heatmap is then a pivot of that value over two calendar axes with the metric's
aggregation. Adding a metric = adding one entry to METRICS.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

import pandas as pd

MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
               "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
DOW_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
THRESHOLDS = [30, 50, 75, 100, 150, 200, 250, 500, 750, 1000,
              1250, 1500, 1750, 2000, 2250, 2500, 2570, 3000]


@dataclass(frozen=True)
class Param:
    name: str
    label: str
    default: float
    min: float
    max: float
    step: float
    widget: str = "slider"  # "slider" or "number" (typed input)


@dataclass(frozen=True)
class Metric:
    key: str
    label: str
    unit: str
    value: Callable[..., pd.Series]  # (df, **params) -> per-row values
    agg: str                          # pandas aggregation name
    params: tuple[Param, ...] = field(default_factory=tuple)
    note: str = ""
    fmt: str = ".1f"


def _exceed_cutoff(df, cutoff=30.0):
    chg = df["Abs Price Change"]
    return (chg.ge(cutoff).astype(float) * 100).where(chg.notna())


def _above_percentile(df, percentile=99.0):
    thr = df["SPP"].quantile(percentile / 100)
    return df["SPP"].gt(thr).astype(int)


METRICS: dict[str, Metric] = {m.key: m for m in [
    Metric("mean_abs_change", "Mean |15-min price change|", "$/MWh",
           lambda df: df["Abs Price Change"], "mean"),
    Metric("pct_exceed_cutoff", "% of intervals with |change| ≥ cutoff", "%",
           _exceed_cutoff, "mean",
           (Param("cutoff", "Cutoff ($/MWh)", 30, 1, 1000, 1),), fmt=".0f"),
    Metric("count_above_pct", "# of prices above Nth percentile", "count",
           _above_percentile, "sum",
           (Param("percentile", "Percentile", 99, 50, 99.9, 0.1, widget="number"),),
           note="Percentile is computed over the currently selected hub and window.",
           fmt=".0f"),
    Metric("mean_abs_pct_change", "Mean |15-min % change|", "%",
           lambda df: df["Pct Change"].abs(), "mean",
           note="Intervals where |prior price| < $1/MWh are excluded (% change is undefined near zero)."),
    Metric("mean_price", "Mean price", "$/MWh", lambda df: df["SPP"], "mean"),
]}

AXES = {
    "Month": ("Month", list(range(1, 13)), MONTH_NAMES),
    "30-min interval": ("30 min Intervals",
                        [f"{h:02d}:{m:02d}" for h in range(24) for m in (0, 30)], None),
    "Hour": ("Hour", list(range(24)), None),
    "Day of week": ("DayOfWeek", list(range(7)), DOW_NAMES),
    "Year": ("Year", None, None),
}


def filter_window(df, hub, years=None, months=None):
    out = df[df["Location"] == hub]
    if years:
        out = out[out["Year"].isin(years)]
    if months:
        out = out[out["Month"].isin(months)]
    return out


def metric_values(df, metric_key, **params):
    m = METRICS[metric_key]
    kw = {p.name: params.get(p.name, p.default) for p in m.params}
    return m.value(df, **kw)


def build_heatmap(df, metric_key, rows="Month", cols="30-min interval", **params):
    """Pivot a metric over two calendar axes; returns a labelled DataFrame."""
    m = METRICS[metric_key]
    rcol, rorder, rlabels = AXES[rows]
    ccol, corder, clabels = AXES[cols]
    vals = metric_values(df, metric_key, **params)
    grid = (pd.DataFrame({"r": df[rcol], "c": df[ccol], "v": vals})
            .groupby(["r", "c"])["v"].agg(m.agg).unstack("c"))
    if rorder is not None:
        grid = grid.reindex(index=rorder)
    if corder is not None:
        grid = grid.reindex(columns=corder)
    if rlabels is not None:
        grid.index = rlabels
    if clabels is not None:
        grid.columns = clabels
    grid.index.name, grid.columns.name = rows, cols
    return grid


def daily_stats(df):
    """Per-day mean price, range (max-min), and max |15-min change|."""
    g = df.groupby("Date")
    out = pd.DataFrame({
        "Mean price": g["SPP"].mean(),
        "Daily range": g["SPP"].max() - g["SPP"].min(),
        "Max |change|": g["Abs Price Change"].max(),
    })
    out.index = pd.to_datetime(out.index)
    return out


def daily_calendar(df, stat="Daily range"):
    """Month x day-of-month grid of a daily stat (averaged across selected years)."""
    d = daily_stats(df)[stat]
    grid = d.groupby([d.index.month, d.index.day]).mean().unstack()
    grid = grid.reindex(index=range(1, 13), columns=range(1, 32))
    grid.index = MONTH_NAMES
    grid.index.name, grid.columns.name = "Month", "Day"
    return grid


def exceedance_table(df, thresholds=THRESHOLDS):
    """Counts of up/down/either jumps at each threshold (notebook cell 12)."""
    pc, apc = df["Price Change"], df["Abs Price Change"]
    return pd.DataFrame({
        "Threshold ($/MWh)": thresholds,
        "Upward": [int(pc.ge(t).sum()) for t in thresholds],
        "Downward": [int(pc.le(-t).sum()) for t in thresholds],
        "Either": [int(apc.ge(t).sum()) for t in thresholds],
    })


def top_intervals(df, n=20):
    cols = ["Interval Start", "SPP", "Price Change", "Abs Price Change"]
    return df.nlargest(n, "Abs Price Change")[cols].reset_index(drop=True)
