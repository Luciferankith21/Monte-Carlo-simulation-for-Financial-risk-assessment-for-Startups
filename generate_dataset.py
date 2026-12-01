"""Generate deterministic synthetic monthly financial histories for the demo.

Run from the project root:
    python generate_dataset.py
"""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
SEED = 2026
MONTHS = 24
START = "2024-01-01"


def main() -> None:
    rng = np.random.default_rng(SEED)
    assumptions = pd.read_csv(DATA_DIR / "sector_assumptions.csv")
    dates = pd.date_range(START, periods=MONTHS, freq="MS")
    rows = []

    sector_codes = {
        "Robotics & Hardware": "ROB",
        "Industrial IoT": "IOT",
        "Engineering Services": "ENG",
        "Deep-tech SaaS": "SAS",
        "Clean-tech & Energy": "CLN",
    }

    for _, sector in assumptions.iterrows():
        for startup_no in range(1, 7):
            startup_id = f"{sector_codes[sector['sector']]}_{startup_no:02d}"
            revenue_scale = rng.uniform(0.65, 1.35)
            opex_scale = rng.uniform(0.80, 1.20)
            revenue = float(sector["monthly_revenue_inr"] * revenue_scale)
            fixed_opex = float(sector["fixed_monthly_opex_inr"] * opex_scale)
            gross_margin = float(np.clip(rng.normal(sector["gross_margin_pct"], 4), 10, 90))
            base_growth = float(rng.normal(sector["monthly_revenue_growth_pct"], 1.4))

            for date in dates:
                monthly_growth = float(np.clip(rng.normal(base_growth, sector["revenue_growth_volatility_pct"] * 0.45), -12, 20))
                revenue = max(0.0, revenue * (1 + monthly_growth / 100.0))
                fixed_opex = max(0.0, fixed_opex * (1 + rng.normal(sector["monthly_opex_growth_pct"], 0.9) / 100.0))
                cogs = revenue * (1 - gross_margin / 100.0)
                capex = float(max(0, rng.normal(sector["monthly_capex_inr"], max(1, sector["monthly_capex_inr"] * 0.25))))
                dso = int(np.clip(rng.normal(sector["collection_delay_days"], 10), 5, 150))
                overrun_pct = float(max(0, rng.normal(sector["cost_overrun_severity_pct"], 8)))

                rows.append({
                    "startup_id": startup_id,
                    "month": date.strftime("%Y-%m-%d"),
                    "sector": sector["sector"],
                    "monthly_revenue_inr": round(revenue, 2),
                    "fixed_opex_inr": round(fixed_opex, 2),
                    "cogs_inr": round(cogs, 2),
                    "capex_inr": round(capex, 2),
                    "gross_margin_pct": round(gross_margin, 2),
                    "monthly_revenue_growth_pct": round(monthly_growth, 2),
                    "collection_delay_days": dso,
                    "project_cost_overrun_pct": round(overrun_pct, 2),
                    "data_type": "synthetic_demo",
                })

    output = DATA_DIR / "startup_financials.csv"
    pd.DataFrame(rows).to_csv(output, index=False)
    print(f"Created {len(rows)} rows: {output}")


if __name__ == "__main__":
    main()
