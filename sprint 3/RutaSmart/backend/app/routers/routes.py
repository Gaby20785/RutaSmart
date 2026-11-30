from datetime import UTC, date, datetime, time

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.deps import get_current_user, require_roles, staff
from app.models import (
    CustomerNotification,
    Driver,
    DriverNotification,
    Order,
    OrderStatus,
    Role,
    Route,
    RoutePlan,
    RouteStatus,
    RouteStop,
    StopStatus,
    User,
    Vehicle,
)
from app.schemas import (
    AvailableDriverOut,
    CheckInIn,
    CustomerNotificationOut,
    DeliveryCompleteIn,
    DriverNotificationOut,
    IntegrationStatusOut,
    OptimizeRequest,
    OrderOut,
    RouteAssignmentIn,
    RouteDirectionsOut,
    RouteOut,
    RoutePlanOut,
    UnassignedOut,
)
from app.services.customer_notify import notify_customers, tracking_url
from app.services.integrations import IntegrationError, mapbox_directions, send_sms
from app.services.optimizer import Location, OrderInput, VehicleInput, optimize_routes

router = APIRouter(prefix="/api/routes", tags=["Rutas"])


def _driver_route_or_404(db: Session, route_id: int, user: User) -> Route:
    route = db.get(Route, route_id)
    if route is None or route.driver is None or route.driver.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Ruta no encontrada para este conductor")
    return route


def _notify_driver(db: Session, route: Route, driver: Driver) -> None:
    user = driver.user
    if user is None:
        return
    message = (
        f"Ruta #{route.id} asignada para {route.plan.plan_date:%d/%m/%Y}: "
        f"{len(route.stops)} paradas."
    )
    channel, status_name, error = send_sms(driver.phone, message)
    db.add(
        DriverNotification(
            user_id=user.id,
            route_id=route.id,
            message=message,
            channel=channel,
            status=status_name,
            error=error,
        )
    )


def _to_minutes(t: time) -> int:
    return t.hour * 60 + t.minute


def _to_time(minutes: int) -> time:
    minutes = max(0, min(minutes, 23 * 60 + 59))
    return time(minutes // 60, minutes % 60)


def _plan_out(db: Session, plan: RoutePlan) -> RoutePlanOut:
    unassigned_ids = [u["order_id"] for u in plan.unassigned]
    orders = {o.id: o for o in db.scalars(select(Order).where(Order.id.in_(unassigned_ids)))}
    unassigned = [
        UnassignedOut(order=OrderOut.model_validate(orders[u["order_id"]]), reason=u["reason"])
        for u in plan.unassigned
        if u["order_id"] in orders
    ]
    savings = 0.0
    if plan.baseline_distance_km > 0:
        savings = round((1 - plan.total_distance_km / plan.baseline_distance_km) * 100, 1)
    return RoutePlanOut(
        id=plan.id,
        plan_date=plan.plan_date,
        created_at=plan.created_at,
        total_distance_km=plan.total_distance_km,
        baseline_distance_km=plan.baseline_distance_km,
        savings_pct=savings,
        orders_planned=sum(len(r.stops) for r in plan.routes),
        vehicles_used=len(plan.routes),
        routes=[RouteOut.model_validate(r) for r in plan.routes],
        unassigned=unassigned,
    )


@router.post("/optimize", response_model=RoutePlanOut, status_code=status.HTTP_201_CREATED)
def optimize(req: OptimizeRequest, db: Session = Depends(get_db), user: User = Depends(staff)):
    """Genera las rutas óptimas y avisa a los conductores ya asignados a sus vehículos."""
    orders = db.scalars(
        select(Order)
        .where(Order.delivery_date == req.plan_date)
        .where(Order.status.in_([OrderStatus.pending, OrderStatus.planned]))
        .order_by(Order.id)
    ).all()
    if not orders:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "No hay pedidos para planificar en esa fecha"
        )

    existing_plans = db.scalars(select(RoutePlan).where(RoutePlan.plan_date == req.plan_date)).all()
    if any(
        route.status != RouteStatus.planned
        for existing_plan in existing_plans
        for route in existing_plan.routes
    ):
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "No se puede reoptimizar: existe una ruta asignada o en ejecución. "
            "Finaliza la operación o planifica otra fecha.",
        )

    vehicle_query = (
        select(Vehicle).where(Vehicle.is_active, ~Vehicle.is_broken).order_by(Vehicle.id)
    )
    if req.vehicle_ids:
        vehicle_query = vehicle_query.where(Vehicle.id.in_(req.vehicle_ids))
    vehicles = db.scalars(vehicle_query).all()
    if not vehicles:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "No hay vehículos activos disponibles")

    drivers_by_id = {
        driver.id: driver
        for driver in db.scalars(
            select(Driver)
            .join(User, Driver.user_id == User.id)
            .where(Driver.is_active, User.is_active)
        )
    }
    active_driver_ids = set(drivers_by_id)
    assigned_driver_ids: set[int] = set()

    result = optimize_routes(
        Location(settings.depot_lat, settings.depot_lng),
        [VehicleInput(v.id, v.capacity_kg, v.capacity_m3) for v in vehicles],
        [
            OrderInput(
                id=o.id,
                lat=o.lat,
                lng=o.lng,
                weight_kg=o.weight_kg,
                volume_m3=o.volume_m3,
                window_start=_to_minutes(o.window_start),
                window_end=_to_minutes(o.window_end),
                service_minutes=o.service_minutes,
            )
            for o in orders
        ],
        shift_start=_to_minutes(settings.shift_start),
        shift_end=_to_minutes(settings.shift_end),
        speed_kmh=settings.avg_speed_kmh,
        road_factor=settings.road_factor,
        time_limit_s=settings.optimizer_time_limit_s,
        balance_coefficient=settings.balance_coefficient if req.balance_workload else 0,
    )

    for old in existing_plans:
        db.delete(old)
    db.flush()

    vehicles_by_id = {v.id: v for v in vehicles}
    plan = RoutePlan(
        plan_date=req.plan_date,
        created_by_id=user.id,
        total_distance_km=result.total_distance_km,
        baseline_distance_km=result.baseline_distance_km,
        unassigned=[
            {"order_id": oid, "reason": reason} for oid, reason in result.unassigned.items()
        ],
    )
    routes_to_notify: list[tuple[Route, Driver]] = []
    for r in result.routes:
        vehicle_driver_id = vehicles_by_id[r.vehicle_id].driver_id
        assigned_driver_id = (
            vehicle_driver_id
            if vehicle_driver_id in active_driver_ids
            and vehicle_driver_id not in assigned_driver_ids
            else None
        )
        if assigned_driver_id is not None:
            assigned_driver_ids.add(assigned_driver_id)
        route = Route(
            vehicle_id=r.vehicle_id,
            driver_id=assigned_driver_id,
            distance_km=r.distance_km,
            duration_min=r.end_minute - r.start_minute,
            load_kg=r.load_kg,
            load_m3=r.load_m3,
            start_time=_to_time(r.start_minute),
            end_time=_to_time(r.end_minute),
            status=RouteStatus.assigned if assigned_driver_id else RouteStatus.planned,
            assigned_at=datetime.now(UTC) if assigned_driver_id else None,
            stops=[
                RouteStop(order_id=s.order_id, sequence=s.sequence, eta=_to_time(s.arrival_minute))
                for s in r.stops
            ],
        )
        plan.routes.append(route)
        if assigned_driver_id:
            routes_to_notify.append((route, drivers_by_id[assigned_driver_id]))
    for o in orders:
        o.status = OrderStatus.pending if o.id in result.unassigned else OrderStatus.planned

    db.add(plan)
    db.flush()
    for route, driver in routes_to_notify:
        _notify_driver(db, route, driver)
        notify_customers(db, route)
    db.commit()
    db.refresh(plan)
    return _plan_out(db, plan)


@router.get("/available-drivers", response_model=list[AvailableDriverOut])
def available_drivers(
    plan_date: date,
    route_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(staff),
):
    route = db.get(Route, route_id)
    if route is None or route.plan.plan_date != plan_date:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Ruta no encontrada para esa fecha")
    active_route_driver_ids = set(
        db.scalars(
            select(Route.driver_id)
            .join(RoutePlan)
            .where(
                RoutePlan.plan_date == plan_date,
                Route.id != route_id,
                Route.driver_id.is_not(None),
                Route.status.in_([RouteStatus.assigned, RouteStatus.in_progress]),
            )
        ).all()
    )
    drivers = db.scalars(
        select(Driver)
        .join(User, Driver.user_id == User.id)
        .where(Driver.is_active, User.is_active)
        .order_by(Driver.full_name)
    ).all()
    return [
        AvailableDriverOut(
            id=driver.id,
            full_name=driver.full_name,
            phone=driver.phone,
            is_available=driver.id not in active_route_driver_ids or driver.id == route.driver_id,
        )
        for driver in drivers
    ]


@router.put("/{route_id}/assign", response_model=RouteOut)
def assign_route(
    route_id: int,
    data: RouteAssignmentIn,
    db: Session = Depends(get_db),
    _: User = Depends(staff),
):
    route = db.get(Route, route_id)
    if route is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Ruta no encontrada")
    if route.status not in (RouteStatus.planned, RouteStatus.assigned):
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "No se puede cambiar una ruta que ya está en ejecución",
        )
    driver = db.scalar(
        select(Driver)
        .join(User, Driver.user_id == User.id)
        .where(Driver.id == data.driver_id, Driver.is_active, User.is_active)
    )
    if driver is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "El conductor no tiene una cuenta activa")
    conflict = db.scalar(
        select(Route.id)
        .join(RoutePlan)
        .where(
            RoutePlan.plan_date == route.plan.plan_date,
            Route.id != route_id,
            Route.driver_id == driver.id,
            Route.status.in_([RouteStatus.assigned, RouteStatus.in_progress]),
        )
    )
    if conflict:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "El conductor ya tiene otra ruta activa ese día",
        )
    if route.driver_id != driver.id:
        for prior_notice in db.scalars(
            select(DriverNotification).where(
                DriverNotification.route_id == route.id,
                DriverNotification.read_at.is_(None),
            )
        ):
            prior_notice.read_at = datetime.now(UTC)
        first_assignment = route.status == RouteStatus.planned
        route.driver_id = driver.id
        route.status = RouteStatus.assigned
        route.assigned_at = datetime.now(UTC)
        _notify_driver(db, route, driver)
        if first_assignment:
            # RF10: el cliente recibe la ETA cuando su ruta tiene conductor.
            notify_customers(db, route)
    db.commit()
    db.refresh(route)
    return route


@router.get("/{route_id}/customer-notices", response_model=list[CustomerNotificationOut])
def customer_notices(route_id: int, db: Session = Depends(get_db), _: User = Depends(staff)):
    """Avisos RF10 enviados a los clientes de una ruta, con su enlace de seguimiento."""
    route = db.get(Route, route_id)
    if route is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Ruta no encontrada")
    order_ids = [stop.order_id for stop in route.stops]
    notices = db.scalars(
        select(CustomerNotification)
        .where(CustomerNotification.order_id.in_(order_ids))
        .order_by(CustomerNotification.created_at.desc(), CustomerNotification.id.desc())
    ).all()
    latest: dict[int, CustomerNotification] = {}
    for notice in notices:
        latest.setdefault(notice.order_id, notice)
    return [
        CustomerNotificationOut(
            id=notice.id,
            order_id=notice.order_id,
            route_id=notice.route_id,
            reference=notice.order.reference,
            phone_masked=notice.phone_masked,
            channel=notice.channel,
            status=notice.status,
            tracking_url=tracking_url(notice.order.tracking_token or ""),
            created_at=notice.created_at,
        )
        for notice in latest.values()
    ]


@router.get("/plans", response_model=RoutePlanOut)
def get_plan(plan_date: date, db: Session = Depends(get_db), _: User = Depends(staff)):
    plan = db.scalar(select(RoutePlan).where(RoutePlan.plan_date == plan_date))
    if plan is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No hay rutas planificadas para esa fecha")
    return _plan_out(db, plan)


@router.get("/mine", response_model=list[RouteOut])
def my_routes(
    plan_date: date,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.driver)),
):
    """Rutas asignadas al conductor autenticado (base de la app del repartidor, Sprint 2)."""
    return db.scalars(
        select(Route)
        .join(RoutePlan)
        .join(Driver, Route.driver_id == Driver.id)
        .where(RoutePlan.plan_date == plan_date, Driver.user_id == user.id)
    ).all()


@router.get("/notifications/mine", response_model=list[DriverNotificationOut])
def my_notifications(
    db: Session = Depends(get_db), user: User = Depends(require_roles(Role.driver))
):
    return db.scalars(
        select(DriverNotification)
        .where(DriverNotification.user_id == user.id)
        .order_by(DriverNotification.created_at.desc(), DriverNotification.id.desc())
        .limit(20)
    ).all()


@router.post("/notifications/{notification_id}/read", response_model=DriverNotificationOut)
def mark_notification_read(
    notification_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.driver)),
):
    notification = db.scalar(
        select(DriverNotification).where(
            DriverNotification.id == notification_id,
            DriverNotification.user_id == user.id,
        )
    )
    if notification is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Notificación no encontrada")
    if notification.read_at is None:
        notification.read_at = datetime.now(UTC)
        db.commit()
        db.refresh(notification)
    return notification


@router.post("/stops/{stop_id}/arrive", response_model=RouteOut)
def check_in(
    stop_id: int,
    data: CheckInIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.driver)),
):
    stop = db.get(RouteStop, stop_id)
    if stop is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Parada no encontrada")
    route = _driver_route_or_404(db, stop.route_id, user)
    if route.status not in (RouteStatus.assigned, RouteStatus.in_progress):
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Esta ruta no está disponible para el check-in",
        )
    if stop.status != StopStatus.pending:
        raise HTTPException(status.HTTP_409_CONFLICT, "La parada ya inició o se completó")
    earlier_open_stop = any(
        prior.sequence < stop.sequence and prior.status in (StopStatus.pending, StopStatus.arrived)
        for prior in route.stops
    )
    if earlier_open_stop:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Completa primero la parada anterior de la ruta",
        )
    now = datetime.now(UTC)
    stop.status = StopStatus.arrived
    stop.arrived_at = now
    stop.arrived_lat = data.lat
    stop.arrived_lng = data.lng
    route.status = RouteStatus.in_progress
    route.started_at = route.started_at or now
    db.commit()
    db.refresh(route)
    return route


@router.post("/stops/{stop_id}/complete", response_model=RouteOut)
def complete_delivery(
    stop_id: int,
    data: DeliveryCompleteIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.driver)),
):
    stop = db.get(RouteStop, stop_id)
    if stop is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Parada no encontrada")
    route = _driver_route_or_404(db, stop.route_id, user)
    if stop.status != StopStatus.arrived:
        raise HTTPException(status.HTTP_409_CONFLICT, "Registra primero el check-in de esta parada")
    now = datetime.now(UTC)
    stop.status = data.status
    stop.completed_at = now
    stop.delivery_notes = data.notes
    stop.failure_reason = data.failure_reason
    stop.signature_data = data.signature_data
    stop.photo_data = data.photo_data
    stop.order.status = OrderStatus(data.status.value)
    if all(item.status in (StopStatus.delivered, StopStatus.failed) for item in route.stops):
        route.status = RouteStatus.completed
        route.completed_at = now
    db.commit()
    db.refresh(route)
    return route


@router.get("/stops/{stop_id}/evidence")
def get_delivery_evidence(
    stop_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    stop = db.get(RouteStop, stop_id)
    if stop is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Parada no encontrada")
    if user.role == Role.driver:
        _driver_route_or_404(db, stop.route_id, user)
    elif user.role not in (Role.admin, Role.dispatcher):
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            "No tienes permisos para consultar la evidencia",
        )
    return {
        "stop_id": stop.id,
        "status": stop.status,
        "notes": stop.delivery_notes,
        "failure_reason": stop.failure_reason,
        "signature_data": stop.signature_data,
        "photo_data": stop.photo_data,
        "arrived_at": stop.arrived_at,
        "completed_at": stop.completed_at,
        "arrived_lat": stop.arrived_lat,
        "arrived_lng": stop.arrived_lng,
    }


@router.get("/{route_id}/directions", response_model=RouteDirectionsOut)
def route_directions(
    route_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    route = db.get(Route, route_id)
    if route is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Ruta no encontrada")
    if user.role == Role.driver:
        _driver_route_or_404(db, route_id, user)
    elif user.role not in (Role.admin, Role.dispatcher):
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            "No tienes permisos para consultar esta ruta",
        )
    coordinates = (
        [(settings.depot_lat, settings.depot_lng)]
        + [(stop.order.lat, stop.order.lng) for stop in route.stops]
        + [(settings.depot_lat, settings.depot_lng)]
    )
    if settings.mapbox_access_token and len(coordinates) <= 25:
        try:
            return mapbox_directions(coordinates)
        except IntegrationError:
            pass
    geometry = [[lat, lng] for lat, lng in coordinates]
    steps = [f"Dirígete a {stop.order.address}" for stop in route.stops]
    return RouteDirectionsOut(
        provider="demo_osm",
        distance_km=route.distance_km,
        duration_min=route.duration_min,
        geometry=geometry,
        steps=steps,
    )


@router.get("/integrations/status", response_model=IntegrationStatusOut)
def integration_status(_: User = Depends(get_current_user)):
    sms_configured = bool(
        settings.sms_provider == "twilio"
        and settings.twilio_account_sid
        and settings.twilio_auth_token
        and settings.twilio_from_number
    )
    return IntegrationStatusOut(
        mapbox_configured=bool(settings.mapbox_access_token),
        geocoder=settings.geocoder,
        sms_configured=sms_configured,
        notification_mode=(
            "twilio + avisos dentro de la app"
            if sms_configured
            else "demo + avisos dentro de la app"
        ),
    )
