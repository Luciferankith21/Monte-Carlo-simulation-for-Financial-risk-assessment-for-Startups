from __future__ import annotations

import os
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import requests
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[1]
API_BASE = os.getenv("BACKEND_URL", "http://127.0.0.1:8000").rstrip("/")
DATASET_PATH = PROJECT_ROOT / "data" / "startup_financials.csv"

st.set_page_config(
    page_title="Startup Risk Lab",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .stApp { background: #0b1220; color: #e5e7eb; }
    [data-testid="stSidebar"] { background: #111b2e; border-right: 1px solid #24324a; }
    [data-testid="stHeader"] { background: rgba(11,18,32,0.85); }
    h1, h2, h3 { color: #f8fafc !important; }
    p, label, small { color: #b8c4d8; }
    div[data-testid="stMetric"] { background: #131f33; border: 1px solid #263650; padding: 15px 16px; border-radius: 13px; }
    div[data-testid="stMetricLabel"] { color: #a9bad2; }
    div[data-testid="stMetricValue"] { color: #f8fafc; }
    div[data-testid="stTabs"] button { color: #cbd5e1; }
    .hero { padding: 22px 26px; border-radius: 18px; background: linear-gradient(120deg,#172b48,#15243a 60%,#1d3350); border: 1px solid #2d4565; margin-bottom: 20px; }
    .hero-kicker { color: #7dd3fc; font-size: 0.78rem; letter-spacing: .12em; text-transform: uppercase; font-weight: 700; }
    .hero h1 { margin: 7px 0 5px 0; font-size: 2rem; }
    .hero p { margin: 0; color: #c0cde0; }
    .note { border-left: 3px solid #38bdf8; padding: 10px 13px; background: #122038; border-radius: 5px; color: #c8d5e8; }
    </style>
    """,
    unsafe_allow_html=True,
)


def api_get(path: str):
    response = requests.get(f"{API_BASE}{path}", timeout=8)
    response.raise_for_status()
    return response.json()


def api_post(path: str, payload: dict):
    response = requests.post(f"{API_BASE}{path}", json=payload, timeout=60)
    response.raise_for_status()
    return response.json()


@st.cache_data(ttl=60)
def load_reference_data():
    sectors_data = api_get("/api/sectors").get("sectors", [])
    dataset_summary = api_get("/api/dataset/summary")
    return sectors_data, dataset_summary


def inr(value: float) -> str:
    sign = "-" if value < 0 else ""
    value = abs(float(value))
    if value >= 10_000_000:
        return f"{sign}₹{value / 10_000_000:.2f} Cr"
    if value >= 100_000:
        return f"{sign}₹{value / 100_000:.2f} L"
    return f"{sign}₹{value:,.0f}"


def risk_color(level: str) -> str:
    return {"Low": "#34d399", "Moderate": "#fbbf24", "High": "#fb7185"}.get(level, "#94a3b8")


st.markdown(
    """
    <div class="hero">
      <div class="hero-kicker">Financial analytics · Monte Carlo engine</div>
      <h1>Startup Risk Lab</h1>
      <p>Explore cash-flow uncertainty, runway, project overruns, and funding scenarios for engineering startups.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

try:
    sector_rows, dataset_info = load_reference_data()
    health = api_get("/api/health")
except requests.RequestException as exc:
    st.error(f"Cannot connect to the Python backend at {API_BASE}. Start the backend first. Details: {exc}")
    st.code("uvicorn backend.main:app --reload --port 8000", language="bash")
    st.stop()

if not sector_rows:
    st.error("No sector preset data was found. Check data/sector_assumptions.csv.")
    st.stop()

sector_names = [row["sector"] for row in sector_rows]

with st.sidebar:
    st.markdown("### Simulation setup")
    sector_name = st.selectbox("Engineering startup type", sector_names)
    preset = next(row for row in sector_rows if row["sector"] == sector_name)
    startup_name = st.text_input("Startup name", value="Astra Engineering Labs", max_chars=100)

    st.markdown("---")
    st.markdown("### Cash and operating assumptions")
    initial_cash = st.number_input("Starting cash (₹)", min_value=0.0, value=float(preset["initial_cash_inr"]), step=500000.0, format="%.0f", key=f"cash_{sector_name}")
    monthly_revenue = st.number_input("Current monthly revenue (₹)", min_value=0.0, value=float(preset["monthly_revenue_inr"]), step=100000.0, format="%.0f", key=f"revenue_{sector_name}")
    monthly_opex = st.number_input("Fixed monthly operating costs (₹)", min_value=0.0, value=float(preset["fixed_monthly_opex_inr"]), step=100000.0, format="%.0f", key=f"opex_{sector_name}")
    gross_margin = st.slider("Gross margin (%)", 0, 95, int(preset["gross_margin_pct"]), key=f"gm_{sector_name}")

    st.markdown("---")
    st.markdown("### Uncertainty assumptions")
    revenue_growth = st.slider("Average monthly revenue growth (%)", -20.0, 25.0, float(preset["monthly_revenue_growth_pct"]), 0.5, key=f"growth_{sector_name}")
    revenue_volatility = st.slider("Revenue growth volatility (%)", 0.0, 40.0, float(preset["revenue_growth_volatility_pct"]), 0.5, key=f"revvol_{sector_name}")
    opex_growth = st.slider("Average monthly operating-cost growth (%)", -10.0, 15.0, float(preset["monthly_opex_growth_pct"]), 0.1, key=f"opexgrowth_{sector_name}")
    opex_volatility = st.slider("Operating-cost growth volatility (%)", 0.0, 20.0, float(preset["opex_growth_volatility_pct"]), 0.1, key=f"opexvol_{sector_name}")
    collection_delay = st.slider("Customer collection delay (days)", 0, 180, int(preset["collection_delay_days"]), 5, key=f"dso_{sector_name}")

    st.markdown("---")
    st.markdown("### Engineering project risk")
    monthly_capex = st.number_input("Monthly equipment / capital spend (₹)", min_value=0.0, value=float(preset["monthly_capex_inr"]), step=50000.0, format="%.0f", key=f"capex_{sector_name}")
    project_cost = st.number_input("One-time project / prototype cost (₹)", min_value=0.0, value=float(preset["project_cost_inr"]), step=100000.0, format="%.0f", key=f"project_{sector_name}")
    overrun_probability = st.slider("Probability of project cost overrun (%)", 0, 100, int(preset["cost_overrun_probability_pct"]), key=f"overrunp_{sector_name}")
    overrun_severity = st.slider("Extra cost if overrun occurs (%)", 0, 150, int(preset["cost_overrun_severity_pct"]), key=f"overruns_{sector_name}")

    st.markdown("---")
    st.markdown("### Funding and simulation")
    funding = st.number_input("Planned funding inflow (₹)", min_value=0.0, value=0.0, step=500000.0, format="%.0f")
    months = st.select_slider("Forecast horizon (months)", options=[6, 12, 18, 24, 36, 48, 60], value=24)
    funding_month = st.slider("Funding arrives in month", 1, int(months), min(6, int(months)))
    simulations = st.select_slider("Number of Monte Carlo paths", options=[500, 1000, 2500, 5000, 10000, 20000], value=5000)
    seed = st.number_input("Random seed (reproducible results)", min_value=0, max_value=999999, value=42, step=1)

    run_clicked = st.button("▶ Run risk simulation", type="primary", use_container_width=True)

payload = {
    "startup_name": startup_name.strip() or "Engineering Startup",
    "sector": sector_name,
    "initial_cash_inr": initial_cash,
    "monthly_revenue_inr": monthly_revenue,
    "fixed_monthly_opex_inr": monthly_opex,
    "gross_margin_pct": gross_margin,
    "monthly_revenue_growth_pct": revenue_growth,
    "revenue_growth_volatility_pct": revenue_volatility,
    "monthly_opex_growth_pct": opex_growth,
    "opex_growth_volatility_pct": opex_volatility,
    "monthly_capex_inr": monthly_capex,
    "project_cost_inr": project_cost,
    "cost_overrun_probability_pct": overrun_probability,
    "cost_overrun_severity_pct": overrun_severity,
    "collection_delay_days": collection_delay,
    "planned_funding_inr": funding,
    "funding_month": funding_month,
    "months": months,
    "simulations": simulations,
    "seed": int(seed),
}

if run_clicked:
    try:
        with st.spinner(f"Running {simulations:,} possible futures…"):
            st.session_state["simulation_result"] = api_post("/api/simulate", payload)
            st.session_state["last_payload"] = payload
    except requests.RequestException as exc:
        st.error(f"Simulation request failed: {exc}")

result = st.session_state.get("simulation_result")

if result is None:
    st.info("Adjust the assumptions in the left panel, then select **Run risk simulation**. The sector values are illustrative starting points.")
    col_a, col_b, col_c = st.columns(3)
    col_a.metric("Sample financial records", f"{dataset_info.get('rows', 0):,}")
    col_b.metric("Synthetic startups", f"{dataset_info.get('startup_count', 0):,}")
    col_c.metric("Forecast presets", f"{len(sector_rows)}")
    st.markdown("<div class='note'>This project is an educational financial-planning simulator. Results depend on the assumptions entered; they are not guarantees or investment advice.</div>", unsafe_allow_html=True)
    with st.expander("Explore the included sample dataset"):
        st.write(dataset_info.get("note", ""))
        st.json({k: v for k, v in dataset_info.items() if k not in ["note", "columns"]})
        st.write("Columns:", ", ".join(dataset_info.get("columns", [])))
        if DATASET_PATH.exists():
            st.download_button("Download synthetic startup financial dataset", DATASET_PATH.read_bytes(), file_name="startup_financials_synthetic.csv", mime="text/csv")
    st.stop()

metrics = result["metrics"]
bands = pd.DataFrame(result["monthly_bands"])
hist = pd.DataFrame(result["ending_cash_histogram"])
runway_hist = pd.DataFrame(result["runway_histogram"])

risk_level = metrics["risk_level"]
risk_hex = risk_color(risk_level)
st.markdown(
    f"<div class='note'><b>{result['startup_name']}</b> · {result['sector']} · Risk category: <span style='color:{risk_hex};font-weight:800'>{risk_level}</span> · {metrics['simulations']:,} simulation paths</div>",
    unsafe_allow_html=True,
)

m1, m2, m3, m4, m5 = st.columns(5)
m1.metric("Overall risk score", f"{metrics['risk_score']:.1f} / 100", help="70% weight on cash-out probability and 30% on ending cash below a three-month operating-cost buffer.")
m2.metric("Cash-out probability", f"{metrics['probability_of_cashout_pct']:.1f}%", help="Share of simulated paths that had negative cash at any month-end.")
m3.metric("Median ending cash", inr(metrics["median_ending_cash_inr"]))
m4.metric("5th percentile ending cash", inr(metrics["p05_ending_cash_inr"]))
m5.metric("Median runway", f"{metrics['median_runway_months']:.1f} mo", help="Runway is capped at the forecast horizon for paths that never go below zero.")

st.markdown("### Cash runway forecast")
left, right = st.columns([1.8, 1])
with left:
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=bands["month"], y=bands["p95_cash_inr"], mode="lines", line=dict(width=0), showlegend=False, hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=bands["month"], y=bands["p05_cash_inr"], mode="lines", line=dict(width=0), fill="tonexty", fillcolor="rgba(56,189,248,0.16)", name="5th–95th percentile range", hovertemplate="Month %{x}<br>Cash: ₹%{y:,.0f}<extra></extra>"))
    fig.add_trace(go.Scatter(x=bands["month"], y=bands["median_cash_inr"], mode="lines+markers", line=dict(color="#38bdf8", width=3), marker=dict(size=5), name="Median cash", hovertemplate="Month %{x}<br>Median cash: ₹%{y:,.0f}<extra></extra>"))
    fig.add_hline(y=0, line_dash="dash", line_color="#fb7185", annotation_text="Cash-out line", annotation_position="bottom right")
    fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(17,27,46,0.55)", height=390, margin=dict(l=10,r=10,t=20,b=10), xaxis_title="Month", yaxis_title="Cash balance (INR)", legend=dict(orientation="h", y=1.12))
    st.plotly_chart(fig, use_container_width=True)
with right:
    gauge = go.Figure(go.Indicator(
        mode="gauge+number", value=metrics["risk_score"], number={"suffix": "/100", "font": {"color": "#f8fafc"}},
        title={"text": "Composite risk score", "font": {"color": "#cbd5e1", "size": 16}},
        gauge={"axis": {"range": [0, 100], "tickcolor": "#94a3b8"}, "bar": {"color": risk_hex}, "bgcolor": "#17243a", "bordercolor": "#334155", "steps": [{"range": [0,20], "color": "#123b38"},{"range": [20,45], "color": "#493c1b"},{"range": [45,100], "color": "#4a2330"}]}
    ))
    gauge.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", height=250, margin=dict(l=15,r=15,t=45,b=10))
    st.plotly_chart(gauge, use_container_width=True)
    st.metric("Liquidity-stress probability", f"{metrics['probability_of_liquidity_stress_pct']:.1f}%", help="Probability that ending cash is lower than three months of starting fixed operating costs.")
    st.metric("Survival through forecast", f"{metrics['survival_through_horizon_pct']:.1f}%")

st.markdown("### Ending cash outcomes")
left2, right2 = st.columns([1.5, 1])
with left2:
    hist["bin_midpoint_inr"] = (hist["bin_start_inr"] + hist["bin_end_inr"]) / 2
    hist_fig = go.Figure(go.Bar(x=hist["bin_midpoint_inr"], y=hist["count"], marker_color="#818cf8", hovertemplate="Approx. ending cash: ₹%{x:,.0f}<br>Paths: %{y}<extra></extra>"))
    hist_fig.add_vline(x=0, line_dash="dash", line_color="#fb7185")
    hist_fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(17,27,46,0.55)", height=330, margin=dict(l=10,r=10,t=15,b=10), xaxis_title="Ending cash (INR)", yaxis_title="Number of paths")
    st.plotly_chart(hist_fig, use_container_width=True)
with right2:
    st.markdown("**Tail-risk measures**")
    st.metric("5th percentile downside threshold", inr(metrics["p05_ending_cash_inr"]), help="5% of simulated ending-cash outcomes are at or below this amount.")
    st.metric("Expected shortfall (worst 5%)", inr(metrics["expected_shortfall_5pct_inr"]), help="Average ending cash among the worst 5% of simulation paths.")
    st.metric("95th percentile ending cash", inr(metrics["p95_ending_cash_inr"]))

with st.expander("View month-by-month risk table"):
    display_bands = bands.copy()
    display_bands["p05_cash_inr"] = display_bands["p05_cash_inr"].map(inr)
    display_bands["median_cash_inr"] = display_bands["median_cash_inr"].map(inr)
    display_bands["p95_cash_inr"] = display_bands["p95_cash_inr"].map(inr)
    display_bands = display_bands.rename(columns={"month":"Month", "p05_cash_inr":"5th percentile cash", "median_cash_inr":"Median cash", "p95_cash_inr":"95th percentile cash", "probability_negative_cash_pct":"Negative-cash probability (%)"})
    st.dataframe(display_bands, use_container_width=True, hide_index=True)

csv_bytes = bands.to_csv(index=False).encode("utf-8")
json_bytes = pd.Series(result).to_json(indent=2).encode("utf-8")
d1, d2 = st.columns(2)
d1.download_button("⬇ Download monthly forecast CSV", csv_bytes, file_name="monthly_cash_forecast.csv", mime="text/csv", use_container_width=True)
d2.download_button("⬇ Download full simulation JSON", json_bytes, file_name="monte_carlo_simulation.json", mime="application/json", use_container_width=True)

with st.expander("Model assumptions and interpretation"):
    st.markdown(
        """
        - Revenue and operating costs change each month using normally distributed growth shocks, bounded to avoid extreme mathematical values.
        - Gross margin is held constant during one simulation run.
        - Customer collection delay is approximated using a one-month working-capital proxy; it is not a full invoice-level receivables model.
        - A single project-cost overrun event may increase the one-time prototype/project cost in month 1.
        - Optional funding is added in the selected month.
        - Cash-out means the month-end cash balance is below zero. The model does not include taxes, debt repayment schedules, depreciation, or new equity dilution.
        - A Monte Carlo result is a distribution conditional on the inputs, not a guaranteed forecast. Adjust assumptions and compare scenarios.
        """
    )

with st.expander("Sample dataset details"):
    st.write(dataset_info.get("note", ""))
    st.json({k: v for k, v in dataset_info.items() if k not in ["note", "columns"]})
    st.caption("The CSV is synthetic demonstration data. Replace it with verified company data before drawing real-world conclusions.")
    if DATASET_PATH.exists():
        st.download_button("Download synthetic startup financial dataset", DATASET_PATH.read_bytes(), file_name="startup_financials_synthetic.csv", mime="text/csv")

st.caption("Startup Risk Lab · Educational project · Currency: Indian Rupees (INR) · All example data is synthetic.")
