"""RF11 · Medición de latencia de posición con N conductores simulados.

Mide el tiempo desde que cada "teléfono" envía su posición (PUT /position) hasta que
el panel de despacho la recibe por WebSocket. Requiere la API levantada.

    python -m app.latency_check --drivers 50 --rounds 5

Crea conductores, vehículos y rutas sintéticas en una fecha reservada (por defecto
2099-01-01) de la misma base que usa la API y los borra al terminar (salvo --keep).
"""

import argparse
import asyncio
import json
import statistics
import time
from datetime import UTC, date, datetime
from datetime import time as dtime

import httpx
import websockets
from sqlalchemy import delete, select

from app.config import settings
from app.database import Base, SessionLocal, engine
from app.models import (
    Driver,
    DriverPosition,
    Role,
    Route,
    RoutePlan,
    RouteStatus,
    User,
    Vehicle,
)
from app.security import hash_password

EMAIL_PREFIX = "latencia"
PASSWORD = "Latencia1234"


def percentile(values: list[float], pct: float) -> float:
    """Percentil por interpolación lineal (p95 → pct=95)."""
    if not values:
        return 0.0
    ordered = sorted(values)
    rank = (len(ordered) - 1) * pct / 100
    low = int(rank)
    high = min(low + 1, len(ordered) - 1)
    return ordered[low] + (ordered[high] - ordered[low]) * (rank - low)


def summarize(latencies_ms: list[float], expected: int, limit_ms: float = 5000) -> dict:
    p95 = percentile(latencies_ms, 95)
    return {
        "samples": len(latencies_ms),
        "expected": expected,
        "lost": expected - len(latencies_ms),
        "p50_ms": round(percentile(latencies_ms, 50), 1),
        "p95_ms": round(p95, 1),
        "max_ms": round(max(latencies_ms), 1) if latencies_ms else 0.0,
        "mean_ms": round(statistics.fmean(latencies_ms), 1) if latencies_ms else 0.0,
        "limit_ms": limit_ms,
        "passed": bool(latencies_ms) and p95 <= limit_ms and len(latencies_ms) == expected,
    }


def cleanup(plan_date: date) -> None:
    with SessionLocal() as db:
        plans = db.scalars(select(RoutePlan).where(RoutePlan.plan_date == plan_date)).all()
        route_ids = [route.id for plan in plans for route in plan.routes]
        if route_ids:
            db.execute(delete(DriverPosition).where(DriverPosition.route_id.in_(route_ids)))
        for plan in plans:
            db.delete(plan)
        db.flush()
        users = db.scalars(select(User).where(User.email.like(f"{EMAIL_PREFIX}%@rutasmart.test")))
        for user in users.all():
            driver = db.scalar(select(Driver).where(Driver.user_id == user.id))
            if driver is not None:
                db.execute(delete(Vehicle).where(Vehicle.driver_id == driver.id))
                db.delete(driver)
            db.delete(user)
        db.commit()


def create_fleet(count: int, plan_date: date) -> list[tuple[str, int]]:
    """Crea `count` conductores con su ruta asignada y devuelve (email, route_id)."""
    cleanup(plan_date)
    settings.bcrypt_rounds = 4  # solo para estas cuentas temporales
    hashed = hash_password(PASSWORD)
    created: list[tuple[str, int]] = []
    with SessionLocal() as db:
        plan = RoutePlan(plan_date=plan_date)
        db.add(plan)
        db.flush()
        for index in range(count):
            email = f"{EMAIL_PREFIX}{index:03}@rutasmart.test"
            user = User(
                email=email,
                full_name=f"Conductor Latencia {index:03}",
                hashed_password=hashed,
                role=Role.driver,
            )
            db.add(user)
            db.flush()
            driver = Driver(
                full_name=user.full_name,
                phone="",
                license_number=f"LAT-{index:04}",
                user_id=user.id,
            )
            db.add(driver)
            db.flush()
            vehicle = Vehicle(
                plate=f"LAT{index:04}",
                capacity_kg=500,
                capacity_m3=5,
                driver_id=driver.id,
            )
            db.add(vehicle)
            db.flush()
            route = Route(
                plan_id=plan.id,
                vehicle_id=vehicle.id,
                driver_id=driver.id,
                distance_km=0,
                duration_min=0,
                load_kg=0,
                load_m3=0,
                start_time=dtime(8),
                end_time=dtime(20),
                status=RouteStatus.assigned,
            )
            db.add(route)
            db.flush()
            created.append((email, route.id))
        db.commit()
    return created


async def login(client: httpx.AsyncClient, email: str, password: str) -> str:
    response = await client.post("/api/auth/login", data={"username": email, "password": password})
    response.raise_for_status()
    return response.json()["access_token"]


async def run(args: argparse.Namespace) -> dict:
    plan_date = date.fromisoformat(args.date)
    Base.metadata.create_all(engine)
    fleet = create_fleet(args.drivers, plan_date)
    route_ids = {route_id for _, route_id in fleet}
    received: dict[tuple[int, int], float] = {}
    sent: dict[tuple[int, int], float] = {}
    ws_url = args.api.replace("http", "ws", 1) + "/api/routes/stream"

    try:
        async with httpx.AsyncClient(base_url=args.api, timeout=30) as client:
            dispatcher_token = await login(client, args.dispatcher, args.dispatcher_password)
            driver_tokens = await asyncio.gather(
                *(login(client, email, PASSWORD) for email, _ in fleet)
            )
            async with websockets.connect(
                ws_url, subprotocols=["rutasmart", f"bearer.{dispatcher_token}"]
            ) as socket:

                async def listen() -> None:
                    async for raw in socket:
                        now = time.perf_counter()
                        payload = json.loads(raw)
                        position = payload.get("position", {})
                        route_id = position.get("route_id")
                        if route_id not in route_ids:
                            continue
                        # El número de ronda viaja en accuracy_m para emparejar envío y recepción.
                        key = (route_id, int(position.get("accuracy_m") or 0))
                        received.setdefault(key, now)

                listener = asyncio.create_task(listen())

                async def send(token: str, route_id: int, round_no: int) -> None:
                    key = (route_id, round_no)
                    sent[key] = time.perf_counter()
                    await client.put(
                        f"/api/routes/{route_id}/position",
                        json={
                            "lat": 40.40 + route_id * 1e-4,
                            "lng": -3.70,
                            "accuracy_m": round_no,
                            "client_sent_at": datetime.now(UTC).isoformat(),
                        },
                        headers={"Authorization": f"Bearer {token}"},
                    )

                for round_no in range(1, args.rounds + 1):
                    started = time.perf_counter()
                    await asyncio.gather(
                        *(
                            send(token, route_id, round_no)
                            for token, (_, route_id) in zip(driver_tokens, fleet, strict=True)
                        )
                    )
                    elapsed = time.perf_counter() - started
                    await asyncio.sleep(max(0.0, args.interval - elapsed))
                await asyncio.sleep(2)  # margen para recibir los últimos mensajes
                listener.cancel()
    finally:
        if not args.keep:
            cleanup(plan_date)

    latencies = [(received[key] - sent[key]) * 1000 for key in sent if key in received]
    result = summarize(latencies, expected=len(sent))
    result.update(drivers=args.drivers, rounds=args.rounds, interval_s=args.interval)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="RF11 · latencia de posición ≤ 5 s")
    parser.add_argument("--api", default="http://localhost:8000")
    parser.add_argument("--drivers", type=int, default=50)
    parser.add_argument("--rounds", type=int, default=5)
    parser.add_argument("--interval", type=float, default=3.0, help="segundos entre envíos")
    parser.add_argument("--date", default="2099-01-01", help="fecha reservada para la prueba")
    parser.add_argument("--dispatcher", default="despacho@rutasmart.dev")
    parser.add_argument("--dispatcher-password", default="Despacho1234")
    parser.add_argument("--out", help="guardar el resultado en un archivo JSON")
    parser.add_argument("--keep", action="store_true", help="no borrar los datos sintéticos")
    args = parser.parse_args()

    result = asyncio.run(run(args))
    for key, value in result.items():
        print(f"{key}: {value}")
    if args.out:
        with open(args.out, "w", encoding="utf-8") as handle:
            json.dump(result, handle, ensure_ascii=False, indent=2)
    raise SystemExit(0 if result["passed"] else 1)


if __name__ == "__main__":
    main()
