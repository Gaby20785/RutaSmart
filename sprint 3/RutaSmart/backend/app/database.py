from collections.abc import Iterator

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.config import settings


class Base(DeclarativeBase):
    pass


def make_engine(url: str):
    if url.startswith("sqlite"):
        kwargs = {"connect_args": {"check_same_thread": False}}
        if url in ("sqlite://", "sqlite:///:memory:"):
            kwargs["poolclass"] = StaticPool
        return create_engine(url, **kwargs)
    return create_engine(url, pool_pre_ping=True)


def upgrade_sprint2_columns(engine) -> None:
    """Añade los campos de ejecución al esquema Sprint 1 sin tocar datos existentes."""
    columns = {
        "routes": {
            "status": "VARCHAR(20) NOT NULL DEFAULT 'planned'",
            "assigned_at": "TIMESTAMP NULL",
            "started_at": "TIMESTAMP NULL",
            "completed_at": "TIMESTAMP NULL",
        },
        "vehicles": {"is_broken": "BOOLEAN NOT NULL DEFAULT FALSE"},
        "orders": {"tracking_token": "VARCHAR(40) NULL"},
        "route_stops": {
            "status": "VARCHAR(20) NOT NULL DEFAULT 'pending'",
            "arrived_at": "TIMESTAMP NULL",
            "arrived_lat": "DOUBLE PRECISION NULL",
            "arrived_lng": "DOUBLE PRECISION NULL",
            "completed_at": "TIMESTAMP NULL",
            "delivery_notes": "VARCHAR(1000) NULL",
            "failure_reason": "VARCHAR(300) NULL",
            "signature_data": "TEXT NULL",
            "photo_data": "TEXT NULL",
        },
    }
    inspector = inspect(engine)
    tables = set(inspector.get_table_names())
    with engine.begin() as connection:
        for table, additions in columns.items():
            if table not in tables:
                continue
            existing = {column["name"] for column in inspect(connection).get_columns(table)}
            for name, definition in additions.items():
                if name not in existing:
                    connection.execute(text(f"ALTER TABLE {table} ADD COLUMN {name} {definition}"))


engine = make_engine(settings.database_url)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db() -> Iterator[Session]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
