"""ERCOT Volatility Explorer — Streamlit UI. All analytics live in volatility/."""
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from volatility import metrics as M
from volatility.data import HUBS, YEARS, load_hub_prices

# Single-hue sequential ramp (light = low, dark = high volatility)
BLUES = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
LINE = "#2370cd"

st.set_page_config(page_title="ERCOT Volatility Explorer", layout="wide")


@st.cache_data(show_spinner="Loading prices…")
def get_data():
    return load_hub_prices()


@st.cache_data
def get_window(hub, years, months):
    return M.filter_window(get_data(), hub, list(years), list(months))


@st.cache_data
def get_heatmap(hub, years, months, metric, rows, cols, params):
    return M.build_heatmap(get_window(hub, years, months), metric, rows, cols, **dict(params))


df = get_data()

# ---------------- Sidebar ----------------
st.sidebar.header("Filters")
hub = st.sidebar.selectbox("Hub", HUBS)
all_years = st.sidebar.checkbox(f"All years ({YEARS[0]}–{YEARS[-1]})", value=False)
years = tuple(YEARS) if all_years else tuple(
    st.sidebar.multiselect("Year(s)", YEARS, default=[YEARS[-1]]) or [YEARS[-1]])
months = tuple(M.MONTH_NAMES.index(m) + 1 for m in
               st.sidebar.multiselect("Month(s) (blank = all)", M.MONTH_NAMES))

st.sidebar.header("Metric")
metric_key = st.sidebar.selectbox("Volatility measure", list(M.METRICS),
                                  format_func=lambda k: M.METRICS[k].label)
metric = M.METRICS[metric_key]
def param_input(p):
    args = (p.label, float(p.min), float(p.max), float(p.default), float(p.step))
    if p.widget == "number":
        return st.sidebar.number_input(*args, format="%.1f",
                                       help=f"Enter a value from {p.min:g} to {p.max:g}.")
    return st.sidebar.slider(*args)


params = {p.name: param_input(p) for p in metric.params}

st.sidebar.header("Heatmap")
layout = st.sidebar.selectbox("Axes (rows × columns)", [
    "Month × 30-min interval", "Month × Hour", "Day of week × Hour",
    "Day of week × 30-min interval", "Year × Month"])
rows, cols = [s.strip() for s in layout.split("×")]
clip = st.sidebar.checkbox("Clip color scale at 98th percentile of cells", value=True,
                           help="Keeps one extreme event (e.g. Winter Storm Uri) from washing out the rest.")
show_vals = st.sidebar.checkbox("Show values in cells", value=False)

# ---------------- Data ----------------
window = get_window(hub, years, months)
yr_label = f"{years[0]}–{years[-1]}" if len(years) > 1 and list(years) == list(range(years[0], years[-1] + 1)) \
    else ", ".join(map(str, years))
mo_label = ", ".join(M.MONTH_NAMES[m - 1] for m in months) if months else "all months"

st.title("ERCOT Real-Time Volatility Explorer")
st.caption(f"{hub} · {yr_label} · {mo_label} · 15-min real-time settlement point prices")

if window.empty:
    st.warning("No data for this selection.")
    st.stop()

# ---------------- KPIs ----------------
cutoff = params.get("cutoff", 30.0)
worst = window.loc[window["Abs Price Change"].idxmax()]
k1, k2, k3, k4 = st.columns(4)
k1.metric("Mean price", f"${window['SPP'].mean():,.2f}/MWh")
k2.metric(f"Moves ≥ ${cutoff:,.0f}", f"{int(window['Abs Price Change'].ge(cutoff).sum()):,}",
          help="Count of 15-min intervals whose |price change| met the cutoff.")
k3.metric("Largest 15-min move", f"${worst['Abs Price Change']:,.0f}",
          help=f"At {worst['Interval Start']:%Y-%m-%d %H:%M} CT")
k4.metric("Max price", f"${window['SPP'].max():,.0f}/MWh")

# ---------------- Heatmap ----------------
hm = get_heatmap(hub, years, months, metric_key, rows, cols, tuple(sorted(params.items())))
if months and rows == "Month":
    hm = hm.dropna(how="all")
zmax = np.nanpercentile(hm.values, 98) if clip and np.isfinite(hm.values).any() else None

st.subheader(f"{metric.label} by {rows.lower()} and {cols.lower()}")
if metric.note:
    st.caption(metric.note)
fig = px.imshow(hm, aspect="auto", color_continuous_scale=BLUES, zmin=0 if metric_key != "mean_price" else None,
                zmax=zmax, text_auto=metric.fmt if show_vals else False,
                labels=dict(x=cols, y=rows, color=metric.unit))
fig.update_traces(hovertemplate=f"{rows}: %{{y}}<br>{cols}: %{{x}}<br>{metric.label}: %{{z:{metric.fmt}}} {metric.unit}<extra></extra>",
                  xgap=1, ygap=1)
fig.update_layout(height=520 if rows != "Day of week" else 360, margin=dict(l=0, r=0, t=10, b=0))
st.plotly_chart(fig, width="stretch")
with st.expander("Heatmap values (table)"):
    st.dataframe(hm.round(2), width="stretch")

# ---------------- Clustering timeline ----------------
st.subheader("When do big moves cluster?")
tab1, tab2, tab3 = st.tabs(["|15-min change| timeline", "Daily calendar", "Exceedances & top moves"])
with tab1:
    line = go.Figure(go.Scattergl(x=window["Interval Start"], y=window["Abs Price Change"],
                                  mode="lines", line=dict(width=1, color=LINE),
                                  hovertemplate="%{x|%Y-%m-%d %H:%M}<br>|Δ| $%{y:,.2f}<extra></extra>"))
    line.add_hline(y=cutoff, line_dash="dot", line_color="#888",
                   annotation_text=f"${cutoff:,.0f} cutoff", annotation_position="top left")
    line.update_layout(height=380, yaxis_title="|15-min price change| ($/MWh)",
                       margin=dict(l=0, r=0, t=10, b=0), hovermode="x")
    st.plotly_chart(line, width="stretch")
    daily_n = window.set_index("Interval Start")["Abs Price Change"].ge(cutoff).resample("D").sum()
    bars = px.bar(daily_n[daily_n > 0], labels=dict(value=f"# moves ≥ ${cutoff:,.0f}", **{"Interval Start": "Day"}))
    bars.update_traces(marker_color=LINE, hovertemplate="%{x|%Y-%m-%d}: %{y} moves<extra></extra>")
    bars.update_layout(height=260, showlegend=False, margin=dict(l=0, r=0, t=10, b=0))
    st.caption(f"Days with at least one move ≥ ${cutoff:,.0f}")
    st.plotly_chart(bars, width="stretch")
with tab2:
    stat = st.radio("Daily statistic", ["Daily range", "Mean price", "Max |change|"], horizontal=True)
    cal = M.daily_calendar(window, stat)
    if months:
        cal = cal.dropna(how="all")
    cz = np.nanpercentile(cal.values, 98) if clip and np.isfinite(cal.values).any() else None
    cfig = px.imshow(cal, aspect="auto", color_continuous_scale=BLUES, zmax=cz,
                     labels=dict(x="Day of month", y="Month", color="$/MWh"))
    cfig.update_traces(xgap=1, ygap=1, hovertemplate="%{y} %{x}: $%{z:,.2f}<extra></extra>")
    cfig.update_layout(height=420, margin=dict(l=0, r=0, t=10, b=0))
    st.caption("Averaged across the selected years when more than one is chosen.")
    st.plotly_chart(cfig, width="stretch")
with tab3:
    c1, c2 = st.columns(2)
    c1.markdown("**Jumps at each threshold**")
    c1.dataframe(M.exceedance_table(window), hide_index=True, width="stretch")
    c2.markdown("**Top 20 largest 15-min moves**")
    top = M.top_intervals(window)
    top["Interval Start"] = top["Interval Start"].dt.strftime("%Y-%m-%d %H:%M")
    c2.dataframe(top, hide_index=True, width="stretch")
