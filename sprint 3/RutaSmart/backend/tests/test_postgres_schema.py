import os

import pytest
from sqlalchemy import inspect

from app.database import Base, make_engine

POSTGRES_TEST_URL = os.environ.get("POSTGRES_TEST_URL")


@pytest.mark.skipif(
    not POSTGRES_TEST_URL, reason="PostgreSQL de integración solo está activo en CI"
)
def test_postgresql_schema_contains_sprint3_tables_and_vehicle_state():
    engine = make_engine(POSTGRES_TEST_URL)
    try:
        Base.metadata.create_all(engine)
        inspector = inspect(engine)
        assert {"driver_positions", "reassignment_events"} <= set(inspector.get_table_names())
        vehicle_columns = {column["name"] for column in inspector.get_columns("vehicles")}
        assert "is_broken" in vehicle_columns
    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()
