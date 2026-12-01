from typing import Optional
from pydantic import BaseModel, Field, ConfigDict


class SimulationRequest(BaseModel):
    """User-controlled assumptions for a single startup simulation."""

    model_config = ConfigDict( str_strip_whitespace=True )

    startup_name: str = Field(default="Demo Engineering Startup", min_length=1, max_length=100)
    sector: str = Field(default="Robotics & Hardware", min_length=1, max_length=80)

    initial_cash_inr: float = Field(default=28_000_000, ge=0)
    monthly_revenue_inr: float = Field(default=2_400_000, ge=0)
    fixed_monthly_opex_inr: float = Field(default=2_000_000, ge=0)
    gross_margin_pct: float = Field(default=38, ge=0, le=95)

    monthly_revenue_growth_pct: float = Field(default=3.2, ge=-80, le=100)
    revenue_growth_volatility_pct: float = Field(default=9, ge=0, le=100)
    monthly_opex_growth_pct: float = Field(default=0.7, ge=-30, le=50)
    opex_growth_volatility_pct: float = Field(default=2, ge=0, le=50)

    monthly_capex_inr: float = Field(default=350_000, ge=0)
    project_cost_inr: float = Field(default=4_000_000, ge=0)
    cost_overrun_probability_pct: float = Field(default=30, ge=0, le=100)
    cost_overrun_severity_pct: float = Field(default=25, ge=0, le=300)

    collection_delay_days: int = Field(default=45, ge=0, le=180)
    planned_funding_inr: float = Field(default=0, ge=0)
    funding_month: int = Field(default=6, ge=1, le=60)

    months: int = Field(default=24, ge=3, le=60)
    simulations: int = Field(default=5000, ge=500, le=50000)
    seed: Optional[int] = Field(default=42, ge=0, le=2**32 - 1)
