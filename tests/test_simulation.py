from backend.schemas import SimulationRequest
from backend.simulation import run_simulation


def test_simulation_shapes_and_probabilities():
    config = SimulationRequest(months=12, simulations=500, seed=7)
    result = run_simulation(config)
    assert len(result["monthly_bands"]) == 13  # includes month zero
    assert 0 <= result["metrics"]["probability_of_cashout_pct"] <= 100
    assert 0 <= result["metrics"]["survival_through_horizon_pct"] <= 100
    assert len(result["sample_paths"]) <= 80


def test_seed_makes_result_reproducible():
    config = SimulationRequest(months=6, simulations=500, seed=123)
    first = run_simulation(config)
    second = run_simulation(config)
    assert first["metrics"] == second["metrics"]
    assert first["monthly_bands"] == second["monthly_bands"]
