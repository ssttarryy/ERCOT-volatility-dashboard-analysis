"""Step 1: the smallest useful app.

Run:  streamlit run learn/03_streamlit/step1_hello.py

EXERCISES
  1. Add a second selectbox for the year (options: 2021-2025) and filter `hub_df` by it.
  2. Show the highest price for the selection with st.metric("Max price", f"${...:,.0f}").
  3. Put  print("rerun!")  at the top of the file, change the hub a few times,
     and watch your terminal. Every change runs the whole script again.
"""
import sys
from pathlib import Path

# Lets this file `import volatility` from the project folder, two levels up.
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import streamlit as st
from volatility.data import HUBS, load_hub_prices

st.title("Step 1: Hello, Streamlit")

df = load_hub_prices()                        # the table from notebook 01

hub = st.selectbox("Hub", HUBS)               # returns the current choice (a string)
hub_df = df[df["Location"] == hub]

st.write(f"{len(hub_df):,} fifteen-minute intervals for **{hub}**")

# daily average price: resample needs the timestamp as the index
daily = hub_df.set_index("Interval Start")["SPP"].resample("D").mean()
st.line_chart(daily)
