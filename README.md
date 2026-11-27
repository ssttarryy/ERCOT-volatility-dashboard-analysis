# ERCOT Real-Time Volatility Explorer

Interactive view of where 15-minute real-time price volatility has historically clustered
at the four ERCOT trading hubs (HB_NORTH, HB_SOUTH, HB_WEST, HB_HOUSTON), 2021–2025.

## Run
```bash
source .venv-1/bin/activate
pip install -r requirements.txt
python -m volatility.data      # one-time: builds data/hubs_2021_2025.parquet from the cached pkls
streamlit run app.py
pytest                         # metric + data-pipeline tests
```

## Layout
- `volatility/data.py`: loads cached ERCOT RTM SPP, filters to hubs, computes per-hub price changes and calendar columns.
- `volatility/metrics.py`: metric registry + heatmap / daily / exceedance builders (no UI code).
- `app.py`: Streamlit UI only.
- `power_market_organized.ipynb`: original EDA.

## Metrics
Mean |15-min change|, % of intervals with |change| ≥ cutoff, # of prices above the Nth percentile,
mean |15-min % change| (excludes prior price < $1), mean price; plus a daily calendar
(range, mean, max move), a threshold-exceedance table and the top-20 largest moves.

To add a metric, add one `Metric(...)` entry to `METRICS` in `volatility/metrics.py`.
