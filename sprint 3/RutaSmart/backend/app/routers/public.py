"""RF10 · Página pública de seguimiento para el cliente final (sin inicio de sesión)."""

from datetime import UTC

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import (
    DriverPosition,
    Order,
    Route,
    RouteStatus,
    RouteStop,
    StopStatus,
)
from app.schemas import PublicPositionOut, PublicTrackingOut
from app.services.customer_notify import eta_window

router = APIRouter(prefix="/api/public", tags=["Seguimiento para el cliente"])

STATUS_LABELS = {
    "scheduled": "Programado",
    "on_the_way": "En camino",
    "arriving": "El repartidor está en tu dirección",
    "delivered": "Entregado",
    "failed": "No se pudo entregar",
    "unassigned": "Pendiente de asignar",
}


@router.get("/tracking/{token}", response_model=PublicTrackingOut)
def public_tracking(token: str, db: Session = Depends(get_db)):
    if len(token) < 16:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Enlace de seguimiento no válido")
    order = db.scalar(select(Order).where(Order.tracking_token == token))
    if order is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Enlace de seguimiento no válido")

    # La parada vigente es la de una ruta no cancelada; tras una avería el pedido cambia de ruta.
    stop = db.scalar(
        select(RouteStop)
        .join(Route, RouteStop.route_id == Route.id)
        .where(RouteStop.order_id == order.id, Route.status != RouteStatus.cancelled)
        .order_by(RouteStop.id.desc())
    )
    # Coordenadas redondeadas (~100 m): el enlace puede reenviarse.
    destination = (round(order.lat, 3), round(order.lng, 3))
    if stop is None:
        return PublicTrackingOut(
            reference=order.reference,
            delivery_date=order.delivery_date,
            status="unassigned",
            status_label=STATUS_LABELS["unassigned"],
            eta_from=None,
            eta_to=None,
            stops_before=None,
            driver_first_name=None,
            vehicle_position=None,
            destination_lat=destination[0],
            destination_lng=destination[1],
            completed_at=None,
        )

    route = stop.route
    if stop.status == StopStatus.delivered:
        code = "delivered"
    elif stop.status == StopStatus.failed:
        code = "failed"
    elif stop.status == StopStatus.arrived:
        code = "arriving"
    elif route.status == RouteStatus.in_progress:
        code = "on_the_way"
    else:
        code = "scheduled"

    open_stop = code in ("scheduled", "on_the_way", "arriving")
    stops_before = (
        sum(
            1
            for other in route.stops
            if other.sequence < stop.sequence
            and other.status in (StopStatus.pending, StopStatus.arrived)
        )
        if open_stop
        else None
    )
    position_out = None
    if open_stop and route.driver_id is not None:
        position = db.scalar(
            select(DriverPosition).where(
                DriverPosition.route_id == route.id,
                DriverPosition.driver_id == route.driver_id,
            )
        )
        if position is not None:
            updated_at = position.updated_at
            if updated_at.tzinfo is None:
                updated_at = updated_at.replace(tzinfo=UTC)
            position_out = PublicPositionOut(
                lat=position.lat, lng=position.lng, updated_at=updated_at
            )
    eta_from, eta_to = eta_window(stop.eta) if open_stop else (None, None)
    first_name = route.driver.full_name.split()[0] if route.driver else None
    return PublicTrackingOut(
        reference=order.reference,
        delivery_date=order.delivery_date,
        status=code,
        status_label=STATUS_LABELS[code],
        eta_from=eta_from,
        eta_to=eta_to,
        stops_before=stops_before,
        driver_first_name=first_name,
        vehicle_position=position_out,
        destination_lat=destination[0],
        destination_lng=destination[1],
        completed_at=stop.completed_at if not open_stop else None,
    )
