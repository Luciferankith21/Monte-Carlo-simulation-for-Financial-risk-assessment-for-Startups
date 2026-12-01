"""Vectorised Monte Carlo cash-flow simulation for engineering startups.

All money values are INR. This is an educational planning model, not a
valuation model, audited forecast, or investment recommendation.
"""

from __future__ import annotations

from typing import Any
import numpy as np

from .schemas import SimulationRequest


def run_simulation(config: SimulationRequest) -> dict[str, Any]:
    rng = np.random.default_rng(config.seed)
    n = config.simulations
    horizon = config.months

    # One engineering project can exceed its budget. The overrun event is
    # sampled once for each simulated startup path, not once every month.
    overrun_happens = rng.random(n) < (config.cost_overrun_probability_pct / 100.0)
    project_costs = config.project_cost_inr * (
        1.0 + overrun_happens * (config.cost_overrun_severity_pct / 100.0)
    )

    # Each row is one possible future. Include month 0 (today) in the paths.
    cash_paths = np.zeros((n, horizon + 1), dtype=np.float64)
    cash_paths[:, 0] = config.initial_cash_inr

    previous_revenue = np.full(n, config.monthly_revenue_inr, dtype=np.float64)
    previous_month_revenue = previous_revenue.copy()
    current_opex = np.full(n, config.fixed_monthly_opex_inr, dtype=np.float64)

    # Approximate monthly collections using a one-month working-capital proxy:
    # up to 30 DSO days, all revenue is collected in-month. Beyond 30 days,
    # part of this month's collections comes from the prior month's invoices.
    current_month_share = min(1.0, 30.0 / max(30.0, float(config.collection_delay_days)))

    gross_margin = config.gross_margin_pct / 100.0
    revenue_mean = config.monthly_revenue_growth_pct / 100.0
    revenue_sd = config.revenue_growth_volatility_pct / 100.0
    opex_mean = config.monthly_opex_growth_pct / 100.0
    opex_sd = config.opex_growth_volatility_pct / 100.0

    for month in range(1, horizon + 1):
        revenue_growth = rng.normal(revenue_mean, revenue_sd, n)
        revenue_growth = np.clip(revenue_growth, -0.80, 1.00)
        current_revenue = previous_revenue * (1.0 + revenue_growth)
        current_revenue = np.maximum(current_revenue, 0.0)

        opex_growth = rng.normal(opex_mean, opex_sd, n)
        opex_growth = np.clip(opex_growth, -0.30, 0.50)
        current_opex = current_opex * (1.0 + opex_growth)
        current_opex = np.maximum(current_opex, 0.0)

        cash_collections = (
            current_revenue * current_month_share
            + previous_month_revenue * (1.0 - current_month_share)
        )
        cost_of_goods_sold = current_revenue * (1.0 - gross_margin)
        monthly_operating_cost = current_opex + cost_of_goods_sold + config.monthly_capex_inr

        project_outflow = project_costs if month == 1 else 0.0
        funding_inflow = config.planned_funding_inr if month == config.funding_month else 0.0

        cash_paths[:, month] = (
            cash_paths[:, month - 1]
            + cash_collections
            - monthly_operating_cost
            - project_outflow
            + funding_inflow
        )
        previous_month_revenue = current_revenue
        previous_revenue = current_revenue

    # Cash-out occurs when the cash balance is below zero at any month-end.
    negative_cash = cash_paths[:, 1:] < 0
    cashout = negative_cash.any(axis=1)

    # Runway is the first month-end at which cash falls below zero. Paths that
    # remain solvent are right-censored at the chosen forecast horizon.
    first_breach = np.argmax(negative_cash, axis=1) + 1
    runway_months = np.where(cashout, first_breach, horizon)

    ending_cash = cash_paths[:, -1]
    liquidity_buffer = 3.0 * config.fixed_monthly_opex_inr
    liquidity_stress = ending_cash < liquidity_buffer

    p05 = float(np.percentile(ending_cash, 5))
    p50 = float(np.percentile(ending_cash, 50))
    p95 = float(np.percentile(ending_cash, 95))
    bottom_five_percent = ending_cash[ending_cash <= p05]
    expected_shortfall_5 = float(bottom_five_percent.mean()) if bottom_five_percent.size else p05

    cashout_probability = float(cashout.mean() * 100.0)
    liquidity_stress_probability = float(liquidity_stress.mean() * 100.0)
    risk_score = min(100.0, 0.70 * cashout_probability + 0.30 * liquidity_stress_probability)
    if risk_score < 20:
        risk_level = "Low"
    elif risk_score < 45:
        risk_level = "Moderate"
    else:
        risk_level = "High"

    monthly_bands = []
    for month in range(horizon + 1):
        values = cash_paths[:, month]
        monthly_bands.append(
            {
                "month": month,
                "p05_cash_inr": round(float(np.percentile(values, 5)), 2),
                "median_cash_inr": round(float(np.percentile(values, 50)), 2),
                "p95_cash_inr": round(float(np.percentile(values, 95)), 2),
                "probability_negative_cash_pct": round(float((values < 0).mean() * 100.0), 2),
            }
        )

    # Compact histogram is enough for a useful frontend distribution chart.
    hist_counts, hist_edges = np.histogram(ending_cash, bins=30)
    ending_cash_histogram = [
        {
            "bin_start_inr": round(float(hist_edges[i]), 2),
            "bin_end_inr": round(float(hist_edges[i + 1]), 2),
            "count": int(hist_counts[i]),
        }
        for i in range(len(hist_counts))
    ]

    runway_counts = np.bincount(runway_months, minlength=horizon + 1)
    runway_histogram = [
        {"month": month, "count": int(runway_counts[month])}
        for month in range(1, horizon + 1)
    ]

    return {
        "startup_name": config.startup_name,
        "sector": config.sector,
        "assumptions": config.model_dump(),
        "metrics": {
            "risk_score": round(risk_score, 2),
            "risk_level": risk_level,
            "probability_of_cashout_pct": round(cashout_probability, 2),
            "probability_of_liquidity_stress_pct": round(liquidity_stress_probability, 2),
            "median_ending_cash_inr": round(p50, 2),
            "p05_ending_cash_inr": round(p05, 2),
            "p95_ending_cash_inr": round(p95, 2),
            "expected_shortfall_5pct_inr": round(expected_shortfall_5, 2),
            "median_runway_months": round(float(np.median(runway_months)), 1),
            "survival_through_horizon_pct": round(float((~cashout).mean() * 100.0), 2),
            "simulations": n,
            "forecast_months": horizon,
        },
        "monthly_bands": monthly_bands,
        "ending_cash_histogram": ending_cash_histogram,
        "runway_histogram": runway_histogram,
        "sample_paths": [
            [round(float(x), 2) for x in cash_paths[i, :]]
            for i in range(min(80, n))
        ],
    }
