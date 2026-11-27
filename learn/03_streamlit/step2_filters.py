"""Step 2: sidebar filters + a heatmap driven by the metric registry.

Run:  streamlit run learn/03_streamlit/step2_filters.py

EXERCISES
  1. Add a checkbox "Show values in cells" and pass  text_auto=".1f"  to px.imshow
     only when it's ticked (text_auto=False otherwise).
  2. Add a selectbox to choose the heatmap columns: "30-min interval" or "Hour"
     (hint: build_heatmap(..., cols=choice)).
  3. Notice there is NO if/else per metric. Why does a new metric in METRICS
     show up here automatically? (Answer: we loop over METRICS and its params.)
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import plotly.express as px
import streamlit as st
from volatility import metrics as M
from volatility.data import HUBS, YEARS, load_hub_prices

st.title("Step 2: Filters → heatmap")
df = load_hub_prices()

# Anything called on st.sidebar goes in the left panel instead of the page
hub = st.sidebar.selectbox("Hub", HUBS)
years = st.sidebar.multiselect("Year(s) (blank = all)", YEARS, default=[2025])
month_names = st.sidebar.multiselect("Month(s) (blank = all)", M.MONTH_NAMES)
months = [M.MONTH_NAMES.index(m) + 1 for m in month_names]   # "Feb" -> 2

# Dropdown options come from the registry; format_func controls what's displayed
metric_key = st.sidebar.selectbox("Metric", list(M.METRICS),
                                  format_func=lambda k: M.METRICS[k].label)
metric = M.METRICS[metric_key]

# One slider per parameter this metric declares (e.g. the cutoff); none for most metrics
params = {}
for p in metric.params:
    params[p.name] = st.sidebar.slider(p.label, float(p.min), float(p.max),
                                       float(p.default), float(p.step))

window = M.filter_window(df, hub, years, months)
if window.empty:
    st.warning("No data for this selection.")
    st.stop()                                  # stops this run here

hm = M.build_heatmap(window, metric_key, **params)

st.subheader(metric.label)
fig = px.imshow(hm, aspect="auto", color_continuous_scale="Blues",
                labels=dict(color=metric.unit))
st.plotly_chart(fig)
