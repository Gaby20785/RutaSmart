from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.config import settings
from app.database import get_db
from app.deps import staff
from app.models import (
    DriverNotification,
    DriverPosition,
    OrderStatus,
    ReassignmentEvent,
    Route,
    RouteStatus,
    RouteStop,
    StopStatus,
    User,
    Vehicle,
)
from app.schemas import BreakdownIn, ReassignedOrderOut, ReassignmentOut
from app.services.customer_notify import notify_customers
from app.services.geo import haversine_km
from app.services.optimizer import Location, OrderInput, VehicleInput, optimize_routes

router = APIRouter(prefix="/api/routes", tags=["Incidencias y reasignación"])


def _minutes(value) -> int:
    return value.hour * 60 + value.minute


def _time(minutes: int):
    minutes = max(0, min(minutes, 23 * 60 + 59))
    from datetime import time

    return time(minutes // 60, minutes % 60)


@router.post("/{route_id}/breakdown", response_model=ReassignmentOut)
def report_breakdown(
    route_id: int,
    data: BreakdownIn,
    db: Session = Depends(get_db),
    user: User = Depends(staff),
):
    route = db.scalar(
        select(Route)
        .where(Route.id == route_id)
        .options(
            joinedload(Route.plan),
            joinedload(Route.vehicle),
            joinedload(Route.driver),
            selectinload(Route.stops).joinedload(RouteStop.order),
        )
    )
    if route is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Ruta no encontrada")
    if route.status not in (RouteStatus.assigned, RouteStatus.in_progress):
        raise HTTPException(status.HTTP_409_CONFLICT, "La ruta no está activa")
    if route.vehicle.is_broken:
        raise HTTPException(status.HTTP_409_CONFLICT, "El vehículo ya está marcado como averiado")
    if any(stop.status == StopStatus.arrived for stop in route.stops):
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Registra el resultado de la parada en curso antes de reasignar la ruta",
        )

    movable = [stop for stop in route.stops if stop.status == StopStatus.pending]
    candidate_routes = db.scalars(
        select(Route)
        .where(
            Route.plan_id == route.plan_id,
            Route.id != route.id,
            Route.status == RouteStatus.assigned,
            Route.driver_id.is_not(None),
        )
        .options(
            joinedload(Route.vehicle),
            joinedload(Route.driver),
            selectinload(Route.stops).joinedload(RouteStop.order),
        )
        .order_by(Route.id)
    ).all()
    candidate_routes = [
        candidate
        for candidate in candidate_routes
        if not candidate.vehicle.is_broken
        and all(stop.status == StopStatus.pending for stop in candidate.stops)
    ]

    all_stops = [stop for candidate in candidate_routes for stop in candidate.stops] + movable
    if all_stops and not candidate_routes:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "No hay rutas asignadas disponibles para recibir las paradas pendientes",
        )

    results_by_route: dict[int, list] = {}
    if all_stops:
        stop_by_order = {stop.order_id: stop for stop in all_stops}
        optimized = optimize_routes(
            Location(settings.depot_lat, settings.depot_lng),
            [
                VehicleInput(
                    id=candidate.id,
                    capacity_kg=candidate.vehicle.capacity_kg,
                    capacity_m3=candidate.vehicle.capacity_m3,
                )
                for candidate in candidate_routes
            ],
            [
                OrderInput(
                    id=stop.order.id,
                    lat=stop.order.lat,
                    lng=stop.order.lng,
                    weight_kg=stop.order.weight_kg,
                    volume_m3=stop.order.volume_m3,
                    window_start=_minutes(stop.order.window_start),
                    window_end=_minutes(stop.order.window_end),
                    service_minutes=stop.order.service_minutes,
                )
                for stop in all_stops
            ],
            shift_start=_minutes(settings.shift_start),
            shift_end=_minutes(settings.shift_end),
            speed_kmh=settings.avg_speed_kmh,
            road_factor=settings.road_factor,
            time_limit_s=settings.optimizer_time_limit_s,
            balance_coefficient=settings.balance_coefficient,
        )
        if optimized.unassigned:
            reasons = "; ".join(sorted(set(optimized.unassigned.values())))
            raise HTTPException(
                status.HTTP_409_CONFLICT,
                f"No se puede reasignar toda la carga respetando capacidad y ventanas: {reasons}",
            )

        routes_by_id = {candidate.id: candidate for candidate in candidate_routes}
        for optimized_route in optimized.routes:
            target = routes_by_id[optimized_route.vehicle_id]
            results_by_route[target.id] = optimized_route.stops
            for stop_result in optimized_route.stops:
                stop = stop_by_order[stop_result.order_id]
                stop.route = target
                stop.sequence = stop_result.sequence
                stop.eta = _time(stop_result.arrival_minute)
            target.distance_km = optimized_route.distance_km
            target.duration_min = max(0, optimized_route.end_minute - optimized_route.start_minute)
            target.load_kg = optimized_route.load_kg
            target.load_m3 = optimized_route.load_m3
            target.start_time = _time(optimized_route.start_minute)
            target.end_time = _time(optimized_route.end_minute)

        for candidate in candidate_routes:
            if not results_by_route.get(candidate.id):
                candidate.status = RouteStatus.cancelled
                candidate.distance_km = 0
                candidate.load_kg = 0
                candidate.load_m3 = 0
                candidate.duration_min = 0

    now = datetime.now(UTC)
    route.vehicle.is_broken = True
    route.status = RouteStatus.cancelled
    completed_stops = [
        stop for stop in route.stops if stop.status in (StopStatus.delivered, StopStatus.failed)
    ]
    path = [(settings.depot_lat, settings.depot_lng)]
    path.extend(
        (
            stop.arrived_lat if stop.arrived_lat is not None else stop.order.lat,
            stop.arrived_lng if stop.arrived_lng is not None else stop.order.lng,
        )
        for stop in completed_stops
    )
    if completed_stops:
        path.append((settings.depot_lat, settings.depot_lng))
    route.distance_km = round(
        sum(
            haversine_km(path[index][0], path[index][1], path[index + 1][0], path[index + 1][1])
            * settings.road_factor
            for index in range(len(path) - 1)
        ),
        2,
    )
    route.load_kg = sum(stop.order.weight_kg for stop in completed_stops)
    route.load_m3 = sum(stop.order.volume_m3 for stop in completed_stops)
    for stop in movable:
        stop.order.status = OrderStatus.planned
    db.flush()
    plan_routes = db.scalars(select(Route).where(Route.plan_id == route.plan_id)).all()
    route.plan.total_distance_km = round(sum(item.distance_km for item in plan_routes), 2)
    stale_position = db.scalar(select(DriverPosition).where(DriverPosition.route_id == route.id))
    if stale_position is not None:
        db.delete(stale_position)

    moved_orders = [stop.order_id for stop in movable]
    moved_order_set = set(moved_orders)
    distribution = [
        {
            "route_id": candidate_id,
            "driver_id": next(r.driver_id for r in candidate_routes if r.id == candidate_id),
            "order_ids": [
                result.order_id for result in stop_results if result.order_id in moved_order_set
            ],
        }
        for candidate_id, stop_results in results_by_route.items()
        if any(result.order_id in moved_order_set for result in stop_results)
    ]
    event = ReassignmentEvent(
        route_id=route.id,
        vehicle_id=route.vehicle_id,
        reported_by_id=user.id,
        reason=data.reason.strip(),
        moved_orders=moved_orders,
        distribution=distribution,
    )
    db.add(event)

    notified_driver_ids: set[int] = set()
    if route.driver is not None and route.driver.user_id is not None:
        message = (
            f"Ruta #{route.id}: vehículo {route.vehicle.plate} averiado. "
            f"Se reasignaron {len(moved_orders)} paradas pendientes."
        )
        db.add(
            DriverNotification(
                user_id=route.driver.user_id,
                route_id=route.id,
                message=message,
                channel="in_app",
                status="demo",
            )
        )
        notified_driver_ids.add(route.driver.id)
    for candidate in candidate_routes:
        if candidate.id not in results_by_route or candidate.driver is None:
            continue
        if candidate.driver.user_id is not None and candidate.driver.id not in notified_driver_ids:
            message = (
                f"Ruta #{candidate.id} actualizada: se redistribuyeron paradas por una avería "
                f"en {route.vehicle.plate}."
            )
            db.add(
                DriverNotification(
                    user_id=candidate.driver.user_id,
                    route_id=candidate.id,
                    message=message,
                    channel="in_app",
                    status="demo",
                )
            )
            notified_driver_ids.add(candidate.driver.id)
    # RF10: los clientes de los pedidos movidos reciben su nueva hora estimada.
    for candidate in candidate_routes:
        moved_stops = [stop for stop in candidate.stops if stop.order_id in moved_order_set]
        if moved_stops:
            notify_customers(db, candidate, moved_stops, updated=True)
    db.commit()
    db.refresh(event)

    order_by_id = {stop.order_id: stop.order for stop in all_stops}
    driver_by_route = {candidate.id: candidate.driver.full_name for candidate in candidate_routes}
    assignments = [
        ReassignedOrderOut(
            order_id=order_id,
            reference=order_by_id[order_id].reference,
            route_id=candidate_id,
            driver_name=driver_by_route[candidate_id],
        )
        for allocation in distribution
        for candidate_id in [allocation["route_id"]]
        for order_id in allocation["order_ids"]
    ]
    return ReassignmentOut(
        id=event.id,
        broken_route_id=route.id,
        vehicle_id=route.vehicle_id,
        vehicle_plate=route.vehicle.plate,
        reason=event.reason,
        moved_orders=moved_orders,
        assignments=assignments,
        created_at=event.created_at or now,
    )


@router.post("/vehicles/{vehicle_id}/repair")
def repair_vehicle(
    vehicle_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(staff),
):
    vehicle = db.get(Vehicle, vehicle_id)
    if vehicle is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Vehículo no encontrado")
    vehicle.is_broken = False
    db.commit()
    return {"vehicle_id": vehicle.id, "is_broken": False, "message": "Vehículo disponible"}
