"""Step 4: layout. KPI tiles, tabs, expanders, tables.

Run:  streamlit run learn/03_streamlit/step4_layout.py

EXERCISES
  1. Add a 4th KPI tile: number of moves >= $100 (hint: .ge(100).sum()).
  2. Add a third tab "Exceedances" showing st.dataframe(M.exceedance_table(window)).
  3. Open app.py and find each piece from steps 1-4. What's left over? (Mostly labels,
     hover text and Plotly styling.)
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import plotly.express as px
import streamlit as st
from volatility import metrics as M
from volatility.data import HUBS, YEARS, load_hub_prices

st.set_page_config(layout="wide")             # use the full browser width
st.title("Step 4: Layout")


@st.cache_data
def get_data():
    return load_hub_prices()


df = get_data()
hub = st.sidebar.selectbox("Hub", HUBS)
year = st.sidebar.selectbox("Year", YEARS, index=len(YEARS) - 1)
window = M.filter_window(df, hub, [year])

# --- KPI row: st.columns splits the page into side-by-side boxes
c1, c2, c3 = st.columns(3)
c1.metric("Mean price", f"${window['SPP'].mean():,.2f}")
c2.metric("Max price", f"${window['SPP'].max():,.0f}")
c3.metric("Largest 15-min move", f"${window['Abs Price Change'].max():,.0f}")

# --- Tabs: each `with` block's content goes in that tab
tab1, tab2 = st.tabs(["Heatmap", "Top moves"])
with tab1:
    hm = M.build_heatmap(window, "mean_abs_change")
    st.plotly_chart(px.imshow(hm, aspect="auto", color_continuous_scale="Blues"))
    with st.expander("See the numbers"):      # collapsed section
        st.dataframe(hm.round(1))
with tab2:
    st.dataframe(M.top_intervals(window), hide_index=True)
