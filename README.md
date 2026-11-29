# ERCOT Real-Time Volatility Explorer
https://ercot-volatility-dashboard.streamlit.app/

Interactive view of where 15-minute real-time price volatility has historically clustered
at the four ERCOT trading hubs (HB_NORTH, HB_SOUTH, HB_WEST, HB_HOUSTON), 2021–2025.

This is a personal project for practicing data analysis on ERCOT data and building a prototype dashboard to visualize price volatility from 2021 to 2025 across the ERCOT trading hubs. It's a work in progress, and some sections were created with Claude Code as a way to learn the tool.

## Run
This project's app uses the **`.venv`** environment (streamlit, pyarrow, pytest, plotly, pandas).
The notebook kernel is `.venv-1`, which also has these packages. If VS Code says `No module named 'streamlit'`,
open the Command Palette, run **Python: Select Interpreter**, choose `.venv`, then open a new terminal.
```bash
source .venv/bin/activate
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

## Learning path (guided rebuild)
Work through these in order. Each has exercises with automatic checks:
1. `learn/01_data_pipeline.ipynb`: rebuild `volatility/data.py`
2. `learn/02_metrics.ipynb`: rebuild `volatility/metrics.py`, then add a metric to the real app
3. `learn/03_streamlit/`: four small apps that build up to `app.py` (start with its README)
