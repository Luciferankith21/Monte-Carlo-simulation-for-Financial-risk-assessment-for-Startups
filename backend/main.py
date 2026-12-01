from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from .schemas import SimulationRequest
from .simulation import run_simulation
from .data_service import get_dataset_summary, get_sector_assumptions, FINANCIALS_FILE

app = FastAPI(
    title="Engineering Startup Financial Risk API",
    description="Monte Carlo cash-flow risk simulation for an educational engineering-startup project.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8501", "http://127.0.0.1:8501"],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health_check():
    return {"status": "ok", "service": "engineering-startup-risk-api"}


@app.get("/api/sectors")
def sectors():
    return {"sectors": get_sector_assumptions()}


@app.get("/api/dataset/summary")
def dataset_summary():
    return get_dataset_summary()


@app.get("/api/dataset/download")
def download_dataset():
    if not FINANCIALS_FILE.exists():
        return {"error": "Sample dataset not found."}
    return FileResponse(
        FINANCIALS_FILE,
        media_type="text/csv",
        filename="startup_financials_synthetic.csv",
    )


@app.post("/api/simulate")
def simulate(config: SimulationRequest):
    return run_simulation(config)
