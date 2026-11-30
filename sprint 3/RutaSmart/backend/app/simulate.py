"""Reproducible synthetic comparison of the VRP optimizer and sequential dispatch."""

import argparse
import random
import time
from dataclasses import dataclass

from app.services.optimizer import (
    Location,
    OrderInput,
    VehicleInput,
    baseline_distance_km,
    optimize_routes,
)


@dataclass(frozen=True)
class SyntheticCase:
    orders: list[OrderInput]
    vehicles: list[VehicleInput]
    depot: Location


def generate_case(order_count: int = 40, seed: int = 20261128) -> SyntheticCase:
    if not 1 <= order_count <= 500:
        raise ValueError("order_count debe estar entre 1 y 500")
    rng = random.Random(seed)
    orders = [
        OrderInput(
            id=order_id,
            lat=40.20 + rng.random() * 0.34,
            lng=-3.90 + rng.random() * 0.40,
            weight_kg=round(rng.uniform(4, 18), 1),
            volume_m3=round(rng.uniform(0.02, 0.12), 3),
            window_start=8 * 60 + rng.randrange(0, 8 * 60),
            window_end=19 * 60 + rng.randrange(0, 61),
            service_minutes=rng.choice([5, 8, 10, 12]),
        )
        for order_id in range(1, order_count + 1)
    ]
    vehicles = [VehicleInput(id=index, capacity_kg=1000, capacity_m3=12) for index in range(1, 5)]
    return SyntheticCase(orders=orders, vehicles=vehicles, depot=Location(40.372, -3.695))


def run_simulation(order_count: int = 40, seed: int = 20261128) -> dict:
    case = generate_case(order_count, seed)
    naive_km = baseline_distance_km(case.depot, case.vehicles, case.orders)
    started = time.perf_counter()
    optimized = optimize_routes(
        case.depot,
        case.vehicles,
        case.orders,
        time_limit_s=3,
        balance_coefficient=2,
    )
    elapsed = time.perf_counter() - started
    assigned = sum(len(route.stops) for route in optimized.routes)
    return {
        "seed": seed,
        "orders_requested": order_count,
        "orders_assigned": assigned,
        "orders_unassigned": len(optimized.unassigned),
        "vehicles_used": len(optimized.routes),
        "sequential_distance_km": naive_km,
        "optimized_distance_km": optimized.total_distance_km,
        "savings_pct": optimized.savings_pct,
        "optimizer_seconds": round(elapsed, 3),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--orders", type=int, default=40, help="Pedidos sintéticos (1-500)")
    parser.add_argument("--seed", type=int, default=20261128, help="Semilla reproducible")
    args = parser.parse_args()
    for key, value in run_simulation(args.orders, args.seed).items():
        print(f"{key}: {value}")


if __name__ == "__main__":
    main()
