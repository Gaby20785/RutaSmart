from app.simulate import generate_case, run_simulation


def test_synthetic_case_is_reproducible_for_the_same_seed():
    first = generate_case(12, seed=17)
    second = generate_case(12, seed=17)
    assert first == second


def test_simulation_reports_a_comparable_result():
    result = run_simulation(12, seed=23)
    assert result["orders_requested"] == 12
    assert result["orders_assigned"] + result["orders_unassigned"] == 12
    assert result["sequential_distance_km"] > 0
    assert result["optimized_distance_km"] >= 0
    assert result["optimizer_seconds"] >= 0
