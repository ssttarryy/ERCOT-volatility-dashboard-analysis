import numpy as np
import pandas as pd
import pytest

from volatility.data import add_features, PARQUET_PATH
from volatility import metrics as M


def make_frame():
    t = pd.date_range("2024-12-31 23:00", periods=8, freq="15min", tz="America/Chicago")
    a = pd.DataFrame({"Interval Start": t, "Location": "HB_NORTH",
                      "SPP": [10, 20, 0.5, 40, 40, 100, 30, 30.0]})
    b = pd.DataFrame({"Interval Start": t, "Location": "HB_WEST",
                      "SPP": [1000, 1000, 1000, 1000, 1000, 1000, 1000, 1000.0]})
    # shuffle + interleave hubs so diffs would be wrong without per-hub sorting
    return add_features(pd.concat([b, a]).sample(frac=1, random_state=0))


def test_diff_is_per_hub_and_sorted():
    df = make_frame()
    north = df[df.Location == "HB_NORTH"]
    west = df[df.Location == "HB_WEST"]
    assert north["Price Change"].tolist()[1:] == [10, -19.5, 39.5, 0, 60, -70, 0]
    assert np.isnan(north["Price Change"].iloc[0])  # no carry-over from HB_WEST
    assert (west["Price Change"].dropna() == 0).all()


def test_diff_crosses_year_boundary_within_hub():
    north = make_frame().query("Location == 'HB_NORTH'")
    assert set(north["Year"]) == {2024, 2025}
    assert north["Price Change"].notna().sum() == 7


def test_pct_change_excludes_near_zero_prior():
    north = make_frame().query("Location == 'HB_NORTH'")
    pct = north["Pct Change"].tolist()
    assert pct[1] == pytest.approx(100.0)
    assert pct[2] == pytest.approx(-97.5)
    assert np.isnan(pct[3])  # prior price 0.5 < $1


def test_exceed_cutoff_and_percentile():
    north = M.filter_window(make_frame(), "HB_NORTH")
    v = M.metric_values(north, "pct_exceed_cutoff", cutoff=30)
    assert v.dropna().tolist() == [0, 0, 100, 0, 100, 100, 0]
    above = M.metric_values(north, "count_above_pct", percentile=50)
    assert above.sum() == (north.SPP > north.SPP.median()).sum()


def test_filter_window():
    df = make_frame()
    assert len(M.filter_window(df, "HB_NORTH", years=[2025])) == 4
    assert len(M.filter_window(df, "HB_NORTH", months=[12])) == 4


def test_heatmap_shape_and_labels():
    hm = M.build_heatmap(make_frame().query("Location=='HB_NORTH'"), "mean_price")
    assert hm.shape == (12, 48)
    assert list(hm.index[:2]) == ["Jan", "Feb"]
    assert hm.loc["Jan", "00:00"] == pytest.approx(np.mean([40, 100]))  # 00:00 + 00:15 slots


@pytest.mark.skipif(not PARQUET_PATH.exists(), reason="parquet cache not built")
def test_parity_with_notebook_2025_north():
    """Mean |change| heatmap matches the notebook's cell-19 computation."""
    from volatility.data import load_hub_prices
    df = load_hub_prices()
    north = M.filter_window(df, "HB_NORTH", years=[2025])
    hm = M.build_heatmap(north, "mean_abs_change")

    raw = pd.read_pickle(PARQUET_PATH.parent.parent / "ercot_rtm_2025.pkl")
    nb = raw[raw.Location == "HB_NORTH"].sort_values("Interval Start").copy()
    nb["Abs"] = nb["SPP"].diff().round(2).abs()
    nb["M"] = nb["Interval Start"].dt.month
    t = nb["Time"]
    nb["I"] = t.dt.hour.astype(str).str.zfill(2) + ":" + ((t.dt.minute // 30) * 30).astype(str).str.zfill(2)
    ref = nb.pivot_table(index="M", columns="I", values="Abs", aggfunc="mean").reindex(range(1, 13))
    # only the very first interval differs (notebook has NaN, we carry 2024-12-31)
    np.testing.assert_allclose(hm.values, ref.values, atol=0.05)
