"""Pruebas del cierre del MVP: RF10 (aviso al cliente), RF11 (latencia) y RF14 (logs)."""

import logging
from datetime import UTC, date, datetime, time

import pytest
from fastapi.testclient import TestClient

from app.latency_check import percentile, summarize
from app.main import app
from app.models import (
    CustomerNotification,
    Driver,
    Order,
    Route,
    RouteStop,
    StopStatus,
    Vehicle,
)
from app.services.customer_notify import eta_window
from app.services.privacy import (
    PersonalDataFilter,
    mask_email,
    mask_name,
    mask_phone,
    redact,
)
from tests.test_sprint3_api import make_assigned_plan

PLAN_DATE = date(2026, 11, 10)
CUSTOMER_PHONE = "+56 9 1234 5678"


@pytest.fixture
def orders_with_phone(db_session):
    driver = db_session.query(Driver).filter_by(license_number="LIC-T1").one()
    db_session.add(Vehicle(plate="1111AAA", capacity_kg=300, capacity_m3=3, driver_id=driver.id))
    for index in range(4):
        db_session.add(
            Order(
                reference=f"RF10-{index}",
                customer_name="María José Pérez",
                customer_phone=CUSTOMER_PHONE,
                address=f"Calle Privada {index}, Madrid",
                lat=40.38 + index * 0.008,
                lng=-3.74,
                delivery_date=PLAN_DATE,
                window_start=time(9),
                window_end=time(19),
                weight_kg=10,
                volume_m3=0.1,
            )
        )
    db_session.commit()


def _optimize(client, headers):
    response = client.post(
        "/api/routes/optimize", json={"plan_date": str(PLAN_DATE)}, headers=headers
    )
    assert response.status_code == 201, response.text
    return response.json()


# ---------- RF14 · Anonimización en logs ----------


def test_masking_helpers_hide_personal_data():
    assert mask_phone(CUSTOMER_PHONE) == "*******5678"
    assert mask_phone("") == ""
    assert mask_name("María José Pérez") == "M. J. P."
    assert mask_email("cliente@correo.cl") == "c***@correo.cl"


def test_redact_masks_phones_emails_and_rut_but_keeps_dates_and_ips():
    text = (
        "Cliente +56 9 1234 5678 / 912345678 · mail ana@correo.cl · RUT 12.345.678-5 · "
        "fecha 2026-11-30 · 127.0.0.1:8000 · lat 40.41234"
    )
    cleaned = redact(text)
    assert "1234 5678" not in cleaned and "912345678" not in cleaned
    assert "ana@correo.cl" not in cleaned and "12.345.678-5" not in cleaned
    assert "2026-11-30" in cleaned and "127.0.0.1:8000" in cleaned and "40.41234" in cleaned


def test_log_filter_masks_message_and_args():
    record = logging.LogRecord(
        "app", logging.INFO, __file__, 1, "Llamar a %s (%s)", (CUSTOMER_PHONE, "ok"), None
    )
    PersonalDataFilter().filter(record)
    assert record.getMessage() == "Llamar a *******5678 (ok)"


def test_customer_notification_logs_never_contain_full_phone(
    client, dispatcher_headers, orders_with_phone, caplog
):
    with caplog.at_level(logging.INFO, logger="app.customer_notify"):
        _optimize(client, dispatcher_headers)
    messages = [record.getMessage() for record in caplog.records]
    assert messages, "se esperaba al menos un aviso registrado"
    assert all("1234 5678" not in message for message in messages)
    assert all("María" not in message for message in messages)
    assert any("*******5678" in message for message in messages)


# ---------- RF10 · Aviso al cliente con ETA y enlace ----------


def test_eta_window_is_thirty_minutes_around_eta():
    assert eta_window(time(10, 0)) == (time(9, 45), time(10, 15))
    assert eta_window(time(0, 5)) == (time(0, 0), time(0, 20))


def test_assigned_route_notifies_customers_with_eta_and_tracking_link(
    client, dispatcher_headers, driver_headers, db_session, orders_with_phone
):
    plan = _optimize(client, dispatcher_headers)
    route = next(item for item in plan["routes"] if item["driver"])
    notices = db_session.query(CustomerNotification).all()
    assert len(notices) == len(route["stops"])
    notice = notices[0]
    assert notice.phone_masked == "*******5678"
    assert notice.status == "demo"
    assert "/rastreo/" in notice.message and "entre" in notice.message
    assert notice.order.tracking_token and len(notice.order.tracking_token) >= 16

    listed = client.get(f"/api/routes/{route['id']}/customer-notices", headers=dispatcher_headers)
    assert listed.status_code == 200
    assert listed.json()[0]["tracking_url"].endswith(notice.order.tracking_token) or any(
        item["tracking_url"].endswith(notice.order.tracking_token) for item in listed.json()
    )
    forbidden = client.get(f"/api/routes/{route['id']}/customer-notices", headers=driver_headers)
    assert forbidden.status_code == 403


def test_public_tracking_shows_eta_and_position_without_personal_data(
    client, dispatcher_headers, driver_headers, db_session, orders_with_phone
):
    plan = _optimize(client, dispatcher_headers)
    route = next(item for item in plan["routes"] if item["driver"])
    first_stop = db_session.get(RouteStop, route["stops"][0]["id"])
    token = first_stop.order.tracking_token

    public = client.get(f"/api/public/tracking/{token}")
    assert public.status_code == 200, public.text
    body = public.json()
    assert body["status"] == "scheduled"
    assert body["eta_from"] and body["eta_to"]
    assert body["stops_before"] == 0
    raw = public.text
    assert "María" not in raw and "5678" not in raw and "Calle Privada" not in raw

    client.put(
        f"/api/routes/{route['id']}/position",
        json={"lat": 40.39, "lng": -3.73},
        headers=driver_headers,
    )
    with_position = client.get(f"/api/public/tracking/{token}").json()
    assert with_position["vehicle_position"]["lat"] == 40.39

    arrive = client.post(
        f"/api/routes/stops/{first_stop.id}/arrive",
        json={"lat": 40.38, "lng": -3.74},
        headers=driver_headers,
    )
    assert arrive.status_code == 200
    assert client.get(f"/api/public/tracking/{token}").json()["status"] == "arriving"


def test_public_tracking_rejects_unknown_tokens(client, users):
    assert client.get("/api/public/tracking/corto").status_code == 404
    assert client.get("/api/public/tracking/" + "x" * 22).status_code == 404


def test_breakdown_sends_new_eta_to_customers_of_moved_orders(
    client, dispatcher_headers, db_session, users
):
    _, routes, _ = make_assigned_plan(db_session, users)
    response = client.post(
        f"/api/routes/{routes[0].id}/breakdown",
        json={"reason": "Pinchazo en ruta"},
        headers=dispatcher_headers,
    )
    assert response.status_code == 200, response.text
    moved = set(response.json()["moved_orders"])
    notices = db_session.query(CustomerNotification).all()
    assert {notice.order_id for notice in notices} == moved
    assert all(notice.route_id == routes[1].id for notice in notices)
    assert all("nueva hora estimada" in notice.message for notice in notices)

    token = notices[0].order.tracking_token
    tracking = client.get(f"/api/public/tracking/{token}").json()
    assert tracking["status"] == "scheduled"
    assert tracking["driver_first_name"] == "Conductora"


def test_public_tracking_reports_delivered_stop(client, dispatcher_headers, db_session, users):
    _, routes, _ = make_assigned_plan(db_session, users)
    stop = routes[0].stops[0]
    stop.order.tracking_token = "token-de-prueba-entregado"
    stop.status = StopStatus.delivered
    stop.completed_at = datetime(2026, 11, 10, 10, 30, tzinfo=UTC)
    db_session.commit()
    body = client.get("/api/public/tracking/token-de-prueba-entregado").json()
    assert body["status"] == "delivered"
    assert body["eta_from"] is None and body["vehicle_position"] is None


# ---------- RF11 · Latencia ----------


def test_percentile_and_summary_apply_five_second_limit():
    values = [float(v) for v in range(1, 101)]
    assert percentile(values, 50) == pytest.approx(50.5)
    assert percentile(values, 95) == pytest.approx(95.05)
    ok = summarize([100.0, 200.0, 300.0], expected=3)
    assert ok["passed"] is True and ok["lost"] == 0
    slow = summarize([100.0, 6000.0, 7000.0], expected=3)
    assert slow["passed"] is False
    lost = summarize([100.0], expected=2)
    assert lost["passed"] is False and lost["lost"] == 1


def test_position_reaches_dispatch_websocket_with_send_timestamp(
    db_session, users, dispatcher_headers, driver_headers
):
    _, routes, _ = make_assigned_plan(db_session, users)
    route: Route = next(item for item in routes if item.driver.license_number == "LIC-T1")
    token = dispatcher_headers["Authorization"].removeprefix("Bearer ")
    sent_at = datetime.now(UTC)
    with TestClient(app) as live:
        with live.websocket_connect(
            "/api/routes/stream", subprotocols=["rutasmart", f"bearer.{token}"]
        ) as socket:
            response = live.put(
                f"/api/routes/{route.id}/position",
                json={"lat": 40.4, "lng": -3.7, "client_sent_at": sent_at.isoformat()},
                headers=driver_headers,
            )
            assert response.status_code == 200, response.text
            message = socket.receive_json()
    received_at = datetime.now(UTC)
    assert message["type"] == "position"
    assert message["position"]["route_id"] == route.id
    echoed = datetime.fromisoformat(message["position"]["client_sent_at"])
    assert echoed == sent_at
    assert (received_at - echoed).total_seconds() < 5
