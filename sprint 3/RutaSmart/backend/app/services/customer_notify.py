"""RF10 · Notificación al cliente final con ETA y enlace de seguimiento."""

import logging
import secrets
from collections.abc import Iterable
from datetime import time

from sqlalchemy.orm import Session

from app.config import settings
from app.models import CustomerNotification, Order, Route, RouteStop, StopStatus
from app.services.integrations import send_sms
from app.services.privacy import mask_phone

logger = logging.getLogger("app.customer_notify")

ETA_MARGIN_MIN = 15


def ensure_tracking_token(order: Order) -> str:
    if not order.tracking_token:
        order.tracking_token = secrets.token_urlsafe(16)
    return order.tracking_token


def tracking_url(token: str) -> str:
    return f"{settings.public_base_url.rstrip('/')}/rastreo/{token}"


def eta_window(eta: time) -> tuple[time, time]:
    """Ventana de ±15 min alrededor de la ETA calculada por el optimizador."""
    minutes = eta.hour * 60 + eta.minute
    start = max(0, minutes - ETA_MARGIN_MIN)
    end = min(23 * 60 + 59, minutes + ETA_MARGIN_MIN)
    return time(start // 60, start % 60), time(end // 60, end % 60)


def build_message(stop: RouteStop, updated: bool) -> str:
    start, end = eta_window(stop.eta)
    order = stop.order
    opening = "nueva hora estimada" if updated else "llega"
    return (
        f"RutaSmart: tu pedido {order.reference} {opening} el "
        f"{order.delivery_date:%d/%m} entre {start:%H:%M} y {end:%H:%M}. "
        f"Sigue tu entrega: {tracking_url(ensure_tracking_token(order))}"
    )


def notify_customers(
    db: Session,
    route: Route,
    stops: Iterable[RouteStop] | None = None,
    *,
    updated: bool = False,
) -> list[CustomerNotification]:
    """Envía (o simula) un SMS por cada parada pendiente y deja registro auditable."""
    created: list[CustomerNotification] = []
    for stop in stops if stops is not None else route.stops:
        if stop.status != StopStatus.pending:
            continue
        message = build_message(stop, updated)
        channel, status_name, error = send_sms(stop.order.customer_phone, message)
        notice = CustomerNotification(
            order_id=stop.order_id,
            route_id=route.id,
            phone_masked=mask_phone(stop.order.customer_phone),
            message=message,
            channel=channel,
            status=status_name,
            error=error,
        )
        db.add(notice)
        created.append(notice)
        logger.info(
            "Aviso al cliente del pedido %s (%s) por %s: %s",
            stop.order.reference,
            notice.phone_masked or "sin teléfono",
            channel,
            status_name,
        )
    return created
