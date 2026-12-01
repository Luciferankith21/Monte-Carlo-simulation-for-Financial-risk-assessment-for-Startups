from pathlib import Path
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
FINANCIALS_FILE = DATA_DIR / "startup_financials.csv"
SECTORS_FILE = DATA_DIR / "sector_assumptions.csv"


def get_sector_assumptions() -> list[dict]:
    """Return sector presets, calibrating operating inputs from the demo panel.

    Starting cash, project cost, overrun probability, and volatility are
    illustrative assumptions. Revenue, fixed opex, gross margin, average
    revenue growth, capex, collection delay, and overrun severity are seeded
    from the synthetic monthly panel so the sample dataset is actually used.
    """
    if not SECTORS_FILE.exists():
        return []
    preset_df = pd.read_csv(SECTORS_FILE)
    if FINANCIALS_FILE.exists():
        history = pd.read_csv(FINANCIALS_FILE)
        columns = {
            "monthly_revenue_inr": "monthly_revenue_inr",
            "fixed_opex_inr": "fixed_monthly_opex_inr",
            "gross_margin_pct": "gross_margin_pct",
            "monthly_revenue_growth_pct": "monthly_revenue_growth_pct",
            "capex_inr": "monthly_capex_inr",
            "collection_delay_days": "collection_delay_days",
            "project_cost_overrun_pct": "cost_overrun_severity_pct",
        }
        available = {source: target for source, target in columns.items() if source in history.columns}
        means = history.groupby("sector")[list(available)].mean(numeric_only=True)
        # Cast integer-looking preset columns before inserting fractional means.
        for target in available.values():
            preset_df[target] = pd.to_numeric(preset_df[target], errors="coerce").astype(float)
        for index, row in preset_df.iterrows():
            if row["sector"] in means.index:
                for source, target in available.items():
                    preset_df.loc[index, target] = float(means.loc[row["sector"], source])
    return preset_df.fillna(0).to_dict(orient="records")


def get_dataset_summary() -> dict:
    if not FINANCIALS_FILE.exists():
        return {"available": False, "message": "Sample dataset was not found."}

    df = pd.read_csv(FINANCIALS_FILE)
    df["month"] = pd.to_datetime(df["month"], errors="coerce")
    return {
        "available": True,
        "dataset_name": "Synthetic engineering startup monthly financials",
        "rows": int(len(df)),
        "start_month": df["month"].min().strftime("%Y-%m") if df["month"].notna().any() else None,
        "end_month": df["month"].max().strftime("%Y-%m") if df["month"].notna().any() else None,
        "startup_count": int(df["startup_id"].nunique()),
        "sectors": sorted(df["sector"].dropna().unique().tolist()),
        "average_monthly_revenue_inr": round(float(df["monthly_revenue_inr"].mean()), 2),
        "average_gross_margin_pct": round(float(df["gross_margin_pct"].mean()), 2),
        "note": "Synthetic demonstration data generated for this project; not audited or observed company accounts.",
        "columns": df.columns.tolist(),
    }
