from sqlalchemy import inspect, text

from app.database import make_engine, upgrade_sprint2_columns


def test_sprint2_schema_upgrade_adds_execution_fields_to_legacy_tables():
    engine = make_engine("sqlite://")
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE routes (id INTEGER PRIMARY KEY)"))
        connection.execute(text("CREATE TABLE route_stops (id INTEGER PRIMARY KEY)"))
        connection.execute(text("CREATE TABLE vehicles (id INTEGER PRIMARY KEY)"))

    upgrade_sprint2_columns(engine)
    route_columns = {column["name"] for column in inspect(engine).get_columns("routes")}
    stop_columns = {column["name"] for column in inspect(engine).get_columns("route_stops")}
    vehicle_columns = {column["name"] for column in inspect(engine).get_columns("vehicles")}
    assert {"status", "assigned_at", "started_at", "completed_at"} <= route_columns
    assert {
        "status",
        "arrived_at",
        "arrived_lat",
        "arrived_lng",
        "delivery_notes",
        "failure_reason",
        "signature_data",
        "photo_data",
    } <= stop_columns
    assert "is_broken" in vehicle_columns
    engine.dispose()
