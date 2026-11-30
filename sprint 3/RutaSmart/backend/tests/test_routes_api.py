from datetime import date, time

import pytest

from app.models import (
    Driver,
    DriverNotification,
    Order,
    OrderStatus,
    Route,
    RoutePlan,
    RouteStatus,
    Vehicle,
)

PLAN_DATE = date(2026, 10, 19)


@pytest.fixture
def fleet_and_orders(db_session, users):
    driver = db_session.query(Driver).filter_by(license_number="LIC-T1").one()
    db_session.add_all(
        [
            Vehicle(plate="1111AAA", capacity_kg=300, capacity_m3=3, driver_id=driver.id),
            Vehicle(plate="2222BBB", capacity_kg=300, capacity_m3=3),
        ]
    )
    for i in range(10):
        db_session.add(
            Order(
                reference=f"R-{i}",
                customer_name="Cliente",
                address=f"Calle {i}, Madrid",
                lat=40.38 + i * 0.008,
                lng=-3.74 + (i % 4) * 0.02,
                delivery_date=PLAN_DATE,
                window_start=time(9, 0),
                window_end=time(19, 0),
                weight_kg=20,
                volume_m3=0.1,
            )
        )
    db_session.add(
        Order(
            reference="HEAVY",
            customer_name="Cliente",
            address="Calle X, Madrid",
            lat=40.4,
            lng=-3.7,
            delivery_date=PLAN_DATE,
            window_start=time(9, 0),
            window_end=time(19, 0),
            weight_kg=900,
            volume_m3=0.1,
        )
    )
    db_session.commit()


def optimize(client, headers):
    return client.post("/api/routes/optimize", json={"plan_date": str(PLAN_DATE)}, headers=headers)


def test_optimize_creates_plan_and_updates_status(
    client, dispatcher_headers, fleet_and_orders, db_session
):
    response = optimize(client, dispatcher_headers)
    assert response.status_code == 201, response.text
    plan = response.json()
    assert plan["orders_planned"] == 10
    assert plan["total_distance_km"] > 0
    assert [u["order"]["reference"] for u in plan["unassigned"]] == ["HEAVY"]
    for route in plan["routes"]:
        assert route["load_kg"] <= route["vehicle"]["capacity_kg"]
        assert route["stops"][0]["sequence"] == 1

    statuses = {o.reference: o.status for o in db_session.query(Order)}
    assert statuses["HEAVY"] == OrderStatus.pending
    assert statuses["R-0"] == OrderStatus.planned


def test_get_plan_by_date(client, dispatcher_headers, fleet_and_orders):
    plan_id = optimize(client, dispatcher_headers).json()["id"]
    response = client.get(f"/api/routes/plans?plan_date={PLAN_DATE}", headers=dispatcher_headers)
    assert response.json()["id"] == plan_id


def test_reoptimizing_does_not_overwrite_a_route_after_assignment(
    client, dispatcher_headers, fleet_and_orders, db_session
):
    first = optimize(client, dispatcher_headers).json()
    second = optimize(client, dispatcher_headers)
    assert second.status_code == 409
    assert db_session.query(RoutePlan).filter_by(plan_date=PLAN_DATE).count() == 1
    current = client.get(f"/api/routes/plans?plan_date={PLAN_DATE}", headers=dispatcher_headers)
    assert current.json()["id"] == first["id"]
    assert current.json()["orders_planned"] == 10


def test_optimizer_persists_assignment_and_notification(
    client, dispatcher_headers, fleet_and_orders, db_session
):
    response = optimize(client, dispatcher_headers)
    assert response.status_code == 201, response.text
    assert response.json()["routes"][0]["status"] == RouteStatus.assigned
    notices = db_session.query(DriverNotification).all()
    assert len(notices) == 1
    assert notices[0].status == "demo"
    assert "paradas" in notices[0].message


def test_driver_can_read_and_acknowledge_route_notification(
    client, dispatcher_headers, driver_headers, fleet_and_orders
):
    optimize(client, dispatcher_headers)
    notices = client.get("/api/routes/notifications/mine", headers=driver_headers)
    assert notices.status_code == 200
    notice = notices.json()[0]
    assert notice["read_at"] is None
    acknowledged = client.post(
        f"/api/routes/notifications/{notice['id']}/read",
        headers=driver_headers,
    )
    assert acknowledged.status_code == 200
    assert acknowledged.json()["read_at"] is not None


def test_route_directions_are_available_in_demo_mode(
    client, dispatcher_headers, driver_headers, fleet_and_orders
):
    route = optimize(client, dispatcher_headers).json()["routes"][0]
    directions = client.get(
        f"/api/routes/{route['id']}/directions",
        headers=driver_headers,
    )
    assert directions.status_code == 200
    assert directions.json()["provider"] == "demo_osm"
    assert directions.json()["geometry"][0] == [40.372, -3.695]
    assert len(directions.json()["steps"]) == len(route["stops"])


def test_integration_status_does_not_claim_unconfigured_providers(
    client, dispatcher_headers, users
):
    response = client.get("/api/routes/integrations/status", headers=dispatcher_headers)
    assert response.status_code == 200
    assert response.json()["mapbox_configured"] is False
    assert response.json()["sms_configured"] is False
    assert response.json()["notification_mode"].startswith("demo")


def test_driver_checks_in_and_records_delivery_evidence(
    client, driver_headers, dispatcher_headers, fleet_and_orders
):
    plan = optimize(client, dispatcher_headers).json()
    stop = plan["routes"][0]["stops"][0]
    arrival = client.post(
        f"/api/routes/stops/{stop['id']}/arrive",
        json={"lat": 40.42, "lng": -3.71},
        headers=driver_headers,
    )
    assert arrival.status_code == 200, arrival.text
    assert arrival.json()["status"] == "in_progress"
    assert arrival.json()["stops"][0]["status"] == "arrived"

    missing_evidence = client.post(
        f"/api/routes/stops/{stop['id']}/complete",
        json={"status": "delivered"},
        headers=driver_headers,
    )
    assert missing_evidence.status_code == 422

    image = (
        "data:image/png;base64,"
        "iVBORw0KGgoAAAANSUhEUgAAAAIAAAACCAIAAAD91JpzAAAAE0lEQVR4nGP8//8/"
        "AwMDEwMYAAAkBgMBXaJOiAAAAABJRU5ErkJggg=="
    )
    completed = client.post(
        f"/api/routes/stops/{stop['id']}/complete",
        json={
            "status": "delivered",
            "notes": "Entregado en recepción",
            "signature_data": image,
            "photo_data": image,
        },
        headers=driver_headers,
    )
    assert completed.status_code == 200, completed.text
    recorded_stop = next(item for item in completed.json()["stops"] if item["id"] == stop["id"])
    assert recorded_stop["status"] == "delivered"
    assert recorded_stop["has_signature"] and recorded_stop["has_photo"]
    evidence = client.get(f"/api/routes/stops/{stop['id']}/evidence", headers=dispatcher_headers)
    assert evidence.status_code == 200
    assert evidence.json()["signature_data"] == image
    assert evidence.json()["notes"] == "Entregado en recepción"


def test_delivery_rejects_image_with_invalid_content(
    client, driver_headers, dispatcher_headers, fleet_and_orders
):
    route = optimize(client, dispatcher_headers).json()["routes"][0]
    stop = route["stops"][0]
    client.post(
        f"/api/routes/stops/{stop['id']}/arrive",
        json={"lat": 40.4, "lng": -3.7},
        headers=driver_headers,
    )
    response = client.post(
        f"/api/routes/stops/{stop['id']}/complete",
        json={
            "status": "delivered",
            "signature_data": "data:image/png;base64,c2lnbmF0dXJl",
            "photo_data": "data:image/png;base64,c2lnbmF0dXJl",
        },
        headers=driver_headers,
    )
    assert response.status_code == 422


def test_route_assignment_rejects_driver_with_another_active_route(
    client, dispatcher_headers, fleet_and_orders, db_session
):
    plan = optimize(client, dispatcher_headers).json()
    driver = db_session.query(Driver).filter_by(license_number="LIC-T1").one()
    second = Route(
        plan_id=plan["id"],
        vehicle_id=db_session.query(Vehicle).filter_by(plate="2222BBB").one().id,
        driver_id=None,
        distance_km=2,
        duration_min=20,
        load_kg=10,
        load_m3=0.1,
        start_time=time(9),
        end_time=time(10),
        status=RouteStatus.planned,
    )
    db_session.add(second)
    db_session.commit()
    availability = client.get(
        f"/api/routes/available-drivers?plan_date={PLAN_DATE}&route_id={second.id}",
        headers=dispatcher_headers,
    )
    assert availability.json()[0]["id"] == driver.id
    assert availability.json()[0]["is_available"] is False
    response = client.put(
        f"/api/routes/{second.id}/assign",
        json={"driver_id": driver.id},
        headers=dispatcher_headers,
    )
    assert response.status_code == 409
    assert "ruta activa" in response.json()["detail"]


def test_driver_cannot_check_in_before_the_previous_stop(
    client, driver_headers, dispatcher_headers, fleet_and_orders
):
    route = optimize(client, dispatcher_headers).json()["routes"][0]
    assert len(route["stops"]) > 1
    next_stop = route["stops"][1]
    response = client.post(
        f"/api/routes/stops/{next_stop['id']}/arrive",
        json={"lat": 40.4, "lng": -3.7},
        headers=driver_headers,
    )
    assert response.status_code == 409


def test_failed_delivery_requires_a_reason(
    client, driver_headers, dispatcher_headers, fleet_and_orders
):
    route = optimize(client, dispatcher_headers).json()["routes"][0]
    stop = route["stops"][0]
    arrived = client.post(
        f"/api/routes/stops/{stop['id']}/arrive",
        json={"lat": 40.4, "lng": -3.7},
        headers=driver_headers,
    )
    assert arrived.status_code == 200
    response = client.post(
        f"/api/routes/stops/{stop['id']}/complete",
        json={"status": "failed"},
        headers=driver_headers,
    )
    assert response.status_code == 422
    completed = client.post(
        f"/api/routes/stops/{stop['id']}/complete",
        json={"status": "failed", "failure_reason": "Cliente ausente"},
        headers=driver_headers,
    )
    assert completed.status_code == 200
    assert completed.json()["stops"][0]["order"]["status"] == "failed"


def test_optimize_without_orders_returns_400(client, dispatcher_headers, users):
    response = client.post(
        "/api/routes/optimize", json={"plan_date": "2030-01-01"}, headers=dispatcher_headers
    )
    assert response.status_code == 400


def test_plan_not_found(client, dispatcher_headers, users):
    response = client.get("/api/routes/plans?plan_date=2030-01-01", headers=dispatcher_headers)
    assert response.status_code == 404


def test_driver_cannot_optimize(client, driver_headers, fleet_and_orders):
    assert optimize(client, driver_headers).status_code == 403


def test_driver_sees_only_own_routes(client, dispatcher_headers, driver_headers, fleet_and_orders):
    optimize(client, dispatcher_headers)
    response = client.get(f"/api/routes/mine?plan_date={PLAN_DATE}", headers=driver_headers)
    assert response.status_code == 200
    for route in response.json():
        assert route["vehicle"]["plate"] == "1111AAA"
