# Learn 03: Streamlit, one step at a time

Run each step from the **project folder** with the `.venv-1` environment:
```bash
streamlit run learn/03_streamlit/step1_hello.py
```
Edit a file and save it, then click **Rerun** (or turn on "Always rerun") in the browser to see the change.

## The one idea you need: the script reruns
A Streamlit app is a normal Python script that runs **top to bottom**. When you change a widget
(pick a hub, move a slider), Streamlit **runs the whole script again** from line 1. The widget
call returns the new value this time.

```python
hub = st.selectbox("Hub", HUBS)   # 1st run: "HB_NORTH". After you pick WEST: rerun, returns "HB_WEST"
st.write(hub)                     # so everything below automatically uses the new value
```
That's why there are no callbacks or event handlers. It's also why **caching** matters
(step 3): without it, every click would reload the data.

## Steps
| File | New ideas | Lines |
|---|---|---|
| `step1_hello.py` | `st.title`, `st.selectbox`, `st.line_chart`, reruns | ~20 |
| `step2_filters.py` | `st.sidebar`, multiselect, sliders generated from `METRICS`, Plotly heatmap | ~45 |
| `step3_caching.py` | *seeing* reruns, `@st.cache_data` | ~35 |
| `step4_layout.py` | `st.columns` + `st.metric` tiles, `st.tabs`, `st.expander`, `st.dataframe` | ~60 |

Each file starts with a list of **exercises**. Do them before moving on.

After step 4, read `app.py`. Every section should map onto a step:
sidebar → step 2, `@st.cache_data` → step 3, KPIs / tabs / tables → step 4.
The rest is labels and Plotly styling.

## Lookup
- Widgets: https://docs.streamlit.io/develop/api-reference/widgets
- Layout: https://docs.streamlit.io/develop/api-reference/layout
- `px.imshow` (heatmaps): https://plotly.com/python/imshow/
