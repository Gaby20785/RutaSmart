from datetime import UTC, date, datetime

import jwt
from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    HTTPException,
    WebSocket,
    WebSocketDisconnect,
    status,
)
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.database import SessionLocal, get_db
from app.deps import require_roles
from app.models import (
    DriverPosition,
    Role,
    Route,
    RoutePlan,
    RouteStatus,
    User,
)
from app.schemas import DriverPositionIn, DriverPositionOut
from app.security import decode_access_token
from app.services.realtime import tracking_hub

router = APIRouter(prefix="/api/routes", tags=["Seguimiento en vivo"])


def _position_out(position: DriverPosition) -> DriverPositionOut:
    updated_at = position.updated_at
    if updated_at.tzinfo is None:
        updated_at = updated_at.replace(tzinfo=UTC)
    return DriverPositionOut(
        route_id=position.route_id,
        driver_id=position.driver_id,
        driver_name=position.driver.full_name,
        vehicle_plate=position.route.vehicle.plate,
        plan_date=position.route.plan.plan_date,
        lat=position.lat,
        lng=position.lng,
        accuracy_m=position.accuracy_m,
        updated_at=updated_at,
        client_sent_at=getattr(position, "client_sent_at", None),
    )


@router.get("/tracking", response_model=list[DriverPositionOut])
def current_positions(
    plan_date: date,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(Role.admin, Role.dispatcher)),
):
    positions = db.scalars(
        select(DriverPosition)
        .join(Route, DriverPosition.route_id == Route.id)
        .join(RoutePlan, Route.plan_id == RoutePlan.id)
        .where(
            RoutePlan.plan_date == plan_date,
            Route.status.in_([RouteStatus.assigned, RouteStatus.in_progress]),
        )
        .options(
            joinedload(DriverPosition.driver),
            joinedload(DriverPosition.route).joinedload(Route.vehicle),
            joinedload(DriverPosition.route).joinedload(Route.plan),
        )
    ).all()
    return [_position_out(position) for position in positions]


@router.put("/{route_id}/position", response_model=DriverPositionOut)
def update_position(
    route_id: int,
    data: DriverPositionIn,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.driver)),
):
    route = db.scalar(
        select(Route)
        .where(Route.id == route_id)
        .options(
            joinedload(Route.driver),
            joinedload(Route.vehicle),
            joinedload(Route.plan),
        )
    )
    if route is None or route.driver is None or route.driver.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Ruta no encontrada para este conductor")
    if route.status not in (RouteStatus.assigned, RouteStatus.in_progress):
        raise HTTPException(status.HTTP_409_CONFLICT, "La ruta no está activa para seguimiento")
    if route.vehicle.is_broken:
        raise HTTPException(status.HTTP_409_CONFLICT, "El vehículo está marcado como averiado")

    position = db.scalar(
        select(DriverPosition).where(
            DriverPosition.route_id == route.id,
            DriverPosition.driver_id == route.driver_id,
        )
    )
    if position is None:
        position = DriverPosition(route_id=route.id, driver_id=route.driver_id)
        db.add(position)
    position.lat = data.lat
    position.lng = data.lng
    position.accuracy_m = data.accuracy_m
    position.updated_at = datetime.now(UTC)
    db.commit()
    db.refresh(position)
    # RF11: se reenvía la hora de envío del teléfono (no se guarda) para medir la latencia.
    position.client_sent_at = data.client_sent_at
    payload = _position_out(position).model_dump(mode="json")
    background_tasks.add_task(tracking_hub.broadcast, {"type": "position", "position": payload})
    return _position_out(position)


@router.websocket("/stream")
async def tracking_stream(websocket: WebSocket):
    """Canal de solo lectura para personal autenticado de despacho."""
    offered_protocols = [
        value.strip() for value in websocket.headers.get("sec-websocket-protocol", "").split(",")
    ]
    token_protocol = next(
        (value for value in offered_protocols if value.startswith("bearer.")), None
    )
    token = token_protocol.removeprefix("bearer.") if token_protocol else ""
    try:
        user_id = int(decode_access_token(token)["sub"])
    except (jwt.PyJWTError, KeyError, TypeError, ValueError):
        await websocket.close(code=1008, reason="Token inválido")
        return
    with SessionLocal() as db:
        user = db.get(User, user_id)
        if user is None or not user.is_active or user.role not in (Role.admin, Role.dispatcher):
            await websocket.close(code=1008, reason="Acceso reservado a despacho")
            return
    await tracking_hub.connect(websocket, subprotocol="rutasmart")
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        await tracking_hub.disconnect(websocket)
