from datetime import UTC, date, datetime, time, timedelta

import pytest

from app.models import (
    Driver,
    DriverNotification,
    DriverPosition,
    Order,
    OrderStatus,
    ReassignmentEvent,
    Role,
    Route,
    RoutePlan,
    RouteStatus,
    RouteStop,
    StopStatus,
    User,
    Vehicle,
)

PLAN_DATE = date(2026, 11, 10)


@pytest.fixture
def fleet_and_orders(db_session):
    driver = db_session.query(Driver).filter_by(license_number="LIC-T1").one()
    db_session.add_all(
        [
            Vehicle(plate="1111AAA", capacity_kg=300, capacity_m3=3, driver_id=driver.id),
            Vehicle(plate="2222BBB", capacity_kg=300, capacity_m3=3),
        ]
    )
    for index in range(8):
        db_session.add(
            Order(
                reference=f"P-{index}",
                customer_name="Cliente de prueba",
                address=f"Calle {index}, Madrid",
                lat=40.38 + index * 0.008,
                lng=-3.74 + (index % 4) * 0.02,
                delivery_date=PLAN_DATE,
                window_start=time(9),
                window_end=time(19),
                weight_kg=20,
                volume_m3=0.1,
            )
        )
    db_session.commit()


def make_assigned_plan(db_session, users, *, order_count=8):
    driver_one = db_session.query(Driver).filter_by(license_number="LIC-T1").one()
    user_two = User(
        email="driver2@test.dev",
        full_name="Conductora Dos",
        hashed_password=users[Role.admin].hashed_password,
        role=Role.driver,
    )
    db_session.add(user_two)
    db_session.flush()
    driver_two = Driver(
        full_name="Conductora Dos",
        phone="600000002",
        license_number="LIC-T2",
        user_id=user_two.id,
    )
    db_session.add(driver_two)
    vehicles = [
        Vehicle(plate="1111AAA", capacity_kg=100, capacity_m3=10, driver_id=driver_one.id),
        Vehicle(plate="2222BBB", capacity_kg=100, capacity_m3=10, driver_id=driver_two.id),
    ]
    db_session.add_all(vehicles)
    db_session.flush()
    plan = RoutePlan(plan_date=PLAN_DATE, created_by_id=users[Role.dispatcher].id)
    db_session.add(plan)
    db_session.flush()
    routes = [
        Route(
            plan_id=plan.id,
            vehicle_id=vehicle.id,
            driver_id=driver.id,
            distance_km=20,
            duration_min=100,
            load_kg=order_count * 10 / 2,
            load_m3=order_count * 0.1 / 2,
            start_time=time(9),
            end_time=time(11),
            status=RouteStatus.assigned,
        )
        for vehicle, driver in zip(vehicles, [driver_one, driver_two], strict=True)
    ]
    db_session.add_all(routes)
    db_session.flush()
    for index in range(order_count):
        order = Order(
            reference=f"S3-{index:03}",
            customer_name=f"Cliente {index}",
            address=f"Calle {index}, Madrid",
            lat=40.37 + index * 0.002,
            lng=-3.70 + index * 0.002,
            delivery_date=PLAN_DATE,
            window_start=time(9),
            window_end=time(18),
            weight_kg=10,
            volume_m3=0.1,
            status=OrderStatus.planned,
        )
        db_session.add(order)
        db_session.flush()
        db_session.add(
            RouteStop(
                route_id=routes[index % 2].id,
                order_id=order.id,
                sequence=index // 2 + 1,
                eta=time(10, index),
                status=StopStatus.pending,
            )
        )
    db_session.commit()
    return plan, routes, vehicles


def test_driver_position_is_saved_and_listed_for_staff(
    client, driver_headers, dispatcher_headers, fleet_and_orders
):
    plan_date = PLAN_DATE
    plan = client.post(
        "/api/routes/optimize",
        json={"plan_date": str(plan_date)},
        headers=dispatcher_headers,
    ).json()
    route = next(route for route in plan["routes"] if route["driver"])
    response = client.put(
        f"/api/routes/{route['id']}/position",
        json={"lat": 40.41, "lng": -3.71, "accuracy_m": 12},
        headers=driver_headers,
    )
    assert response.status_code == 200, response.text
    assert response.json()["lat"] == 40.41
    assert response.json()["driver_name"] == "Conductor Test"
    assert datetime.fromisoformat(response.json()["updated_at"]).tzinfo is not None

    tracking = client.get(f"/api/routes/tracking?plan_date={plan_date}", headers=dispatcher_headers)
    assert tracking.status_code == 200
    assert tracking.json()[0]["route_id"] == route["id"]


def test_driver_cannot_post_position_for_another_driver_route(
    client, driver_headers, dispatcher_headers, db_session, users, fleet_and_orders
):
    plan = client.post(
        "/api/routes/optimize",
        json={"plan_date": str(PLAN_DATE)},
        headers=dispatcher_headers,
    ).json()
    other_route = Route(
        plan_id=plan["id"],
        vehicle_id=db_session.query(Vehicle).filter_by(plate="2222BBB").one().id,
        driver_id=None,
        distance_km=1,
        duration_min=10,
        load_kg=0,
        load_m3=0,
        start_time=time(9),
        end_time=time(10),
        status=RouteStatus.assigned,
    )
    db_session.add(other_route)
    db_session.commit()
    response = client.put(
        f"/api/routes/{other_route.id}/position",
        json={"lat": 40.4, "lng": -3.7},
        headers=driver_headers,
    )
    assert response.status_code == 404
    assert db_session.query(DriverPosition).count() == 0


def test_breakdown_reassigns_pending_stops_and_preserves_history(
    client, dispatcher_headers, db_session, users
):
    plan, routes, vehicles = make_assigned_plan(db_session, users)
    source = routes[0]
    completed_stop = source.stops[0]
    completed_stop.status = StopStatus.delivered
    completed_stop.arrived_at = datetime(2026, 11, 10, 10, tzinfo=UTC)
    completed_stop.arrived_lat = completed_stop.order.lat
    completed_stop.arrived_lng = completed_stop.order.lng
    completed_stop.completed_at = datetime(2026, 11, 10, 10, 5, tzinfo=UTC)
    completed_stop.signature_data = "firma de prueba conservada"
    completed_stop.order.status = OrderStatus.delivered
    db_session.commit()
    db_session.add(
        DriverPosition(
            route_id=source.id,
            driver_id=source.driver_id,
            lat=40.4,
            lng=-3.7,
        )
    )
    db_session.commit()
    response = client.post(
        f"/api/routes/{source.id}/breakdown",
        json={"reason": "Pinchazo en ruta"},
        headers=dispatcher_headers,
    )
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["vehicle_plate"] == "1111AAA"
    assert len(result["moved_orders"]) == 3
    assert len(result["assignments"]) == 3
    assert all(item["route_id"] == routes[1].id for item in result["assignments"])
    assert vehicles[0].is_broken is True
    assert source.status == RouteStatus.cancelled
    assert db_session.query(ReassignmentEvent).count() == 1
    assert db_session.query(DriverNotification).count() == 2
    assert db_session.query(DriverPosition).count() == 0
    db_session.refresh(completed_stop)
    assert completed_stop.route_id == source.id
    assert completed_stop.status == StopStatus.delivered
    assert completed_stop.signature_data == "firma de prueba conservada"
    assert source.distance_km > 0
    updated_plan = client.get(
        f"/api/routes/plans?plan_date={PLAN_DATE}", headers=dispatcher_headers
    ).json()
    assert updated_plan["total_distance_km"] == round(
        sum(route["distance_km"] for route in updated_plan["routes"]), 2
    )
    moved_stops = (
        db_session.query(RouteStop).filter(RouteStop.order_id.in_(result["moved_orders"])).all()
    )
    assert all(stop.route_id == routes[1].id for stop in moved_stops)


def test_breakdown_rolls_back_when_a_stop_is_in_service(
    client, dispatcher_headers, db_session, users
):
    _, routes, vehicles = make_assigned_plan(db_session, users)
    stop = routes[0].stops[0]
    stop.status = StopStatus.arrived
    db_session.commit()
    response = client.post(
        f"/api/routes/{routes[0].id}/breakdown",
        json={"reason": "Falla mecánica"},
        headers=dispatcher_headers,
    )
    assert response.status_code == 409
    db_session.refresh(vehicles[0])
    assert vehicles[0].is_broken is False


def test_breakdown_does_not_partially_move_orders_when_capacity_is_insufficient(
    client, dispatcher_headers, db_session, users
):
    _, routes, vehicles = make_assigned_plan(db_session, users, order_count=12)
    response = client.post(
        f"/api/routes/{routes[0].id}/breakdown",
        json={"reason": "Avería de prueba"},
        headers=dispatcher_headers,
    )
    assert response.status_code == 409
    db_session.refresh(vehicles[0])
    assert vehicles[0].is_broken is False
    assert db_session.query(ReassignmentEvent).count() == 0
    assert db_session.query(RouteStop).filter_by(route_id=routes[0].id).count() == 6


def test_kpi_report_uses_closed_stops_and_exports_csv(
    client, dispatcher_headers, db_session, users
):
    plan = RoutePlan(plan_date=PLAN_DATE, created_by_id=users[Role.dispatcher].id)
    driver = db_session.query(Driver).filter_by(license_number="LIC-T1").one()
    vehicle = Vehicle(plate="3333CCC", capacity_kg=100, capacity_m3=10, driver_id=driver.id)
    db_session.add_all([plan, vehicle])
    db_session.flush()
    route = Route(
        plan_id=plan.id,
        vehicle_id=vehicle.id,
        driver_id=driver.id,
        distance_km=10,
        duration_min=60,
        load_kg=20,
        load_m3=0.2,
        start_time=time(9),
        end_time=time(10),
        status=RouteStatus.completed,
    )
    db_session.add(route)
    db_session.flush()
    base = datetime(2026, 11, 10, 10, tzinfo=UTC)
    for index, stop_status in enumerate(
        [StopStatus.delivered, StopStatus.delivered, StopStatus.failed]
    ):
        order = Order(
            reference=f"KPI-{index}",
            customer_name="Cliente",
            address="Calle KPI, Madrid",
            lat=40.4,
            lng=-3.7,
            delivery_date=PLAN_DATE,
            window_start=time(9),
            window_end=time(18),
            weight_kg=5,
            volume_m3=0.1,
            status=OrderStatus(stop_status.value),
        )
        db_session.add(order)
        db_session.flush()
        db_session.add(
            RouteStop(
                route_id=route.id,
                order_id=order.id,
                sequence=index + 1,
                eta=time(10, index),
                status=stop_status,
                arrived_at=base,
                completed_at=base + timedelta(minutes=10 + index * 10),
            )
        )
    db_session.commit()

    response = client.get(
        f"/api/reports/kpis?start_date={PLAN_DATE}&end_date={PLAN_DATE}",
        headers=dispatcher_headers,
    )
    assert response.status_code == 200, response.text
    report = response.json()
    assert report["delivered"] == 2
    assert report["failed"] == 1
    assert report["success_rate_pct"] == 66.7
    assert report["avg_minutes"] == 20

    csv_response = client.get(
        f"/api/reports/kpis/export.csv?start_date={PLAN_DATE}&end_date={PLAN_DATE}",
        headers=dispatcher_headers,
    )
    assert csv_response.status_code == 200
    assert "text/csv" in csv_response.headers["content-type"]
    assert "KPI" not in csv_response.text
    assert "2026-11-10,2,1,3,20.0,66.7" in csv_response.text


def test_driver_cannot_read_operational_kpis(client, driver_headers):
    response = client.get(
        f"/api/reports/kpis?start_date={PLAN_DATE}&end_date={PLAN_DATE}",
        headers=driver_headers,
    )
    assert response.status_code == 403
