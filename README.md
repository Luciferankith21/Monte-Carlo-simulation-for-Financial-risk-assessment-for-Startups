# Monte Carlo-Based Financial Risk Assessment for Engineering Startups

A complete educational project with a **FastAPI backend**, **Streamlit frontend**, a vectorised **NumPy Monte Carlo engine**, and reproducible sample CSV datasets.

> **Important:** The included dataset and sector presets are synthetic examples. They are not audited company accounts, market benchmarks, or investment advice. The simulation shows outcomes conditional on the assumptions entered.

## 1. Features

- Neat dark-themed dashboard with editable financial assumptions.
- Five engineering-startup presets: Robotics & Hardware, Industrial IoT, Engineering Services, Deep-tech SaaS, and Clean-tech & Energy.
- Monte Carlo simulation with 500–20,000 paths.
- Uncertain revenue growth and operating-cost growth.
- Gross margin, monthly capital spend, customer payment delay, and one-time project-cost overrun risk.
- Optional funding injection in a selected month.
- Cash runway chart with 5th, median, and 95th percentile paths.
- Cash-out probability, liquidity stress probability, ending-cash percentiles, and tail-risk estimate.
- Downloadable forecast CSV and full simulation JSON.
- API documentation at `http://127.0.0.1:8000/docs`.

## 2. Project structure

```text
monte_carlo_startup_risk/
├── backend/
│   ├── __init__.py
│   ├── main.py              # FastAPI endpoints
│   ├── schemas.py           # Validated API input model
│   ├── simulation.py        # Monte Carlo calculation
│   └── data_service.py      # Reads the bundled CSV datasets
├── frontend/
│   └── app.py               # Streamlit dashboard
├── data/
│   ├── startup_financials.csv
│   └── sector_assumptions.csv
├── tests/
│   └── test_simulation.py
├── generate_dataset.py      # Regenerate the synthetic monthly dataset
├── requirements.txt
├── start_backend.bat
├── start_frontend.bat
└── README.md
```

## 3. Run it on Windows (VS Code)

### Step 1 — Install Python

Install Python 3.11 or newer and make sure the Python launcher (`py`) works in PowerShell.

### Step 2 — Open the project

Extract the ZIP file, open the `monte_carlo_startup_risk` folder in VS Code, and open **Terminal → New Terminal**.

### Step 3 — Create a virtual environment

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, use Command Prompt and run:

```bat
.venv\Scripts\activate.bat
```

### Step 4 — Install libraries

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### Step 5 — Generate the sample data (optional)

The generated CSV is already included. Operating values used to prefill the dashboard are averaged by sector from this monthly dataset. To recreate it:

```powershell
python generate_dataset.py
```

### Step 6 — Start the backend

In the first terminal, from the project root:

```powershell
uvicorn backend.main:app --reload --port 8000
```

Check that `http://127.0.0.1:8000/api/health` returns `{"status":"ok", ...}`. Interactive API documentation is at `http://127.0.0.1:8000/docs`.

### Step 7 — Start the frontend

Open a **second terminal** in the same project folder. Activate the environment again, then run:

```powershell
.venv\Scripts\Activate.ps1
streamlit run frontend/app.py
```

The dashboard normally opens at `http://localhost:8501`.

### Step 8 — Run the tests

With the virtual environment activated:

```powershell
python -m pytest -q
```

## 4. How the model works

The simulation creates many possible monthly cash-flow paths. Each path starts from the same user-entered assumptions, but receives different random growth shocks.

### Revenue

For each simulated path and month:

```text
Revenue(t) = Revenue(t-1) × (1 + random revenue growth)
```

The random revenue growth is sampled from a normal distribution using the user-entered average monthly growth and volatility. A lower and upper bound is applied to avoid implausible mathematical extremes.

### Operating expenses

```text
Operating cost(t) = Operating cost(t-1) × (1 + random cost growth)
```

The normal distribution is controlled by the average monthly operating-cost growth and its volatility.

### Monthly cash flow

```text
Cash(t) = Cash(t-1)
        + Cash collections
        - Cost of goods sold
        - Fixed operating expenses
        - Monthly capital expenditure
        - Project cost (month 1 only)
        + Funding (selected month only)
```

Gross margin determines cost of goods sold:

```text
COGS = Revenue × (1 − Gross Margin)
```

The customer collection-delay field uses a simplified one-month working-capital proxy. It is not a full invoice-by-invoice receivables model.

A project-cost overrun is sampled once per simulation path. If it occurs, the one-time project/prototype cost is increased by the entered overrun severity.

### Main risk metrics

- **Cash-out probability:** percentage of paths where month-end cash is negative at least once.
- **Liquidity-stress probability:** percentage of paths ending below three months of the starting fixed operating cost.
- **5th percentile ending cash:** a downside threshold; 5% of simulated paths end at or below it.
- **Expected shortfall (worst 5%):** average ending cash among the lowest 5% of paths.
- **Runway:** first month-end with negative cash. Paths that never become negative are capped at the selected forecast horizon.
- **Composite risk score:** `70% × cash-out probability + 30% × liquidity-stress probability`. This is a project-defined indicator, not an industry-standard credit score.

## 5. Included datasets

### `startup_financials.csv`

A reproducible **synthetic** panel of 30 example startups (6 in each of 5 sectors) with 24 monthly observations per startup. It contains monthly revenue, fixed operating expenses, cost of goods sold, capital expenditure, gross margin, revenue growth, collection-delay days, and a project-overrun field. It is provided for demonstration, dashboard testing, and practice with data analysis.

### `sector_assumptions.csv`

Contains illustrative starting cash and project-risk assumptions. Operating inputs such as revenue, fixed costs, gross margin, average growth, capex, and collection delay are recalculated from the synthetic monthly dataset when the API starts. The resulting values remain synthetic examples, not real sector benchmarks.

## 6. Optional real-world reference datasets

Open datasets rarely provide complete monthly revenue, cost, cash balance, and project-spend histories for early-stage engineering startups. Do not treat a funding-round announcement as revenue or cash flow. You can use these sources for supplementary context:

1. **Indian startup funding rounds:** Fliar BI's Indian Startup Funding Rounds dataset covers funding announcements, not monthly operating accounts. The free sample is published under CC BY-NC 4.0, so attribute it and check the licence before redistribution or commercial use: https://fliarbi.com/datasets/india-startup-funding/ .
2. **World Bank Entrepreneurship Database:** annual new-firm, total-firm, and closed-firm indicators can help describe business formation and closure trends, but they are not company-level cash-flow records: https://www.worldbank.org/en/programs/entrepreneurship/total-number-of-firms .
3. **FRED economic data:** useful for optional macroeconomic scenario variables such as interest rates or inflation-related series. API documentation: https://fred.stlouisfed.org/docs/api/fred/ .

For the actual Monte Carlo cash-flow inputs, use a clearly labelled synthetic dataset for the classroom demo or company-provided, permissioned financial data. Keep the source, units, dates, and transformations documented.

## 7. API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Backend health check |
| GET | `/api/sectors` | Get dashboard sector presets |
| GET | `/api/dataset/summary` | Dataset summary and column list |
| GET | `/api/dataset/download` | Download synthetic CSV |
| POST | `/api/simulate` | Run Monte Carlo simulation |

Example simulation request body:

```json
{
  "startup_name": "Astra Engineering Labs",
  "sector": "Robotics & Hardware",
  "initial_cash_inr": 28000000,
  "monthly_revenue_inr": 2400000,
  "fixed_monthly_opex_inr": 2000000,
  "gross_margin_pct": 38,
  "monthly_revenue_growth_pct": 3.2,
  "revenue_growth_volatility_pct": 9,
  "monthly_opex_growth_pct": 0.7,
  "opex_growth_volatility_pct": 2,
  "monthly_capex_inr": 350000,
  "project_cost_inr": 4000000,
  "cost_overrun_probability_pct": 30,
  "cost_overrun_severity_pct": 25,
  "collection_delay_days": 45,
  "planned_funding_inr": 0,
  "funding_month": 6,
  "months": 24,
  "simulations": 5000,
  "seed": 42
}
```

## 8. Limitations and next improvements

This starter version keeps the model understandable and testable. It does not model taxes, debt amortisation, depreciation, dilution, multiple funding rounds, detailed invoices, customer churn, or correlated macroeconomic shocks. For a more advanced final-year project, add a validated monthly-data import workflow, scenario comparison, sensitivity analysis, and a model-validation report.
