"""Load cached ERCOT RTM settlement point prices into one tidy hub-level frame.

Fixes vs. the notebook:
- price changes are computed per hub, on rows sorted by time, so a diff never
  crosses from one hub (or one year's file) into another;
- every calendar column comes from one source: Interval Start in America/Chicago.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "data"
PARQUET_PATH = DATA_DIR / "hubs_2021_2025.parquet"

HUBS = ["HB_NORTH", "HB_SOUTH", "HB_WEST", "HB_HOUSTON"]
YEARS = list(range(2021, 2026))
TZ = "America/Chicago"
# Percent change is meaningless when the prior price is ~0 (ERCOT prices can be <= 0).
PCT_MIN_PRIOR_PRICE = 1.0


def _read_year(year: int) -> pd.DataFrame:
    """Read one year from the notebook's pickle cache, downloading if missing."""
    cache = PROJECT_DIR / f"ercot_rtm_{year}.pkl"
    if cache.exists():
        return pd.read_pickle(cache)
    import gridstatus  # only needed when the cache is missing

    df = gridstatus.Ercot().get_rtm_spp(year=year, verbose=True)
    df.to_pickle(cache)
    return df


def add_features(df: pd.DataFrame) -> pd.DataFrame:
    """Add price-change and calendar columns. Expects Location, Interval Start, SPP."""
    df = df.sort_values(["Location", "Interval Start"]).reset_index(drop=True)
    start = df["Interval Start"].dt.tz_convert(TZ)
    df["Interval Start"] = start

    prior = df.groupby("Location", observed=True)["SPP"].shift()
    df["Price Change"] = (df["SPP"] - prior).round(2)
    df["Abs Price Change"] = df["Price Change"].abs()
    pct = (df["Price Change"] / prior.abs()) * 100
    df["Pct Change"] = pct.where(prior.abs() >= PCT_MIN_PRIOR_PRICE)

    df["Year"] = start.dt.year
    df["Month"] = start.dt.month
    df["Day"] = start.dt.day
    df["Date"] = start.dt.date
    df["Hour"] = start.dt.hour
    df["DayOfWeek"] = start.dt.dayofweek  # 0 = Monday
    df["30 min Intervals"] = (
        start.dt.hour.astype(str).str.zfill(2)
        + ":"
        + ((start.dt.minute // 30) * 30).astype(str).str.zfill(2)
    )
    return df


def build_hub_frame(years=YEARS, hubs=HUBS) -> pd.DataFrame:
    frames = [_read_year(y) for y in years]
    raw = pd.concat(frames, ignore_index=True)
    raw = raw.loc[raw["Location"].isin(hubs), ["Interval Start", "Location", "SPP"]].copy()
    raw["Location"] = raw["Location"].astype(str)
    raw = raw.drop_duplicates(["Location", "Interval Start"])
    return add_features(raw)


def load_hub_prices(rebuild: bool = False) -> pd.DataFrame:
    """Return the tidy hub frame, building the parquet cache on first use."""
    if PARQUET_PATH.exists() and not rebuild:
        df = pd.read_parquet(PARQUET_PATH)
        df["Interval Start"] = df["Interval Start"].dt.tz_convert(TZ)
        return df
    df = build_hub_frame()
    DATA_DIR.mkdir(exist_ok=True)
    df.to_parquet(PARQUET_PATH, index=False)
    return df


if __name__ == "__main__":
    out = load_hub_prices(rebuild=True)
    print(out.shape)
    print(out.groupby(["Location", "Year"]).size().unstack())
