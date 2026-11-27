"""Step 3: see reruns, then make them cheap with @st.cache_data.

Run:  streamlit run learn/03_streamlit/step3_caching.py   (keep the terminal visible)

TRY THIS
  - With the cache toggle OFF, move the slider. The terminal prints "loading…" every time,
    and the load time shows on the page.
  - Turn the cache ON. The first run loads; after that the slider is instant and nothing prints.

EXERCISES
  1. @st.cache_data remembers results PER ARGUMENT VALUES. Write a cached function
     heatmap_for(hub, year) that calls filter_window + build_heatmap, and use it.
     Change the hub, then change it back: the second time is instant.
  2. When would caching be WRONG? (Hint: if the data file changes while the app runs.
     Look up the  ttl=  argument of st.cache_data.)
"""
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import streamlit as st
from volatility.data import load_hub_prices

st.title("Step 3: Caching")


def slow_load():
    print(f"[{time.strftime('%X')}] loading parquet…")   # appears in your TERMINAL
    return load_hub_prices()


cached_load = st.cache_data(slow_load)   # same as putting @st.cache_data above a def

use_cache = st.toggle("Use @st.cache_data", value=False)
st.slider("Move me to trigger a rerun", 0, 10)

t0 = time.perf_counter()
df = cached_load() if use_cache else slow_load()
st.metric("Data load time this run", f"{(time.perf_counter() - t0) * 1000:,.0f} ms")
st.caption(f"{len(df):,} rows")
