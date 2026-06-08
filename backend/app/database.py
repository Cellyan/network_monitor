from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy import inspect, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings


class Base(DeclarativeBase):
    pass


settings = get_settings()
connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
engine = create_engine(settings.database_url, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    from app import models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    ensure_compatible_schema()


def ensure_compatible_schema() -> None:
    inspector = inspect(engine)
    if "topology_links" in inspector.get_table_names():
        columns = {column["name"] for column in inspector.get_columns("topology_links")}
        if "color" not in columns:
            with engine.begin() as connection:
                connection.execute(text("ALTER TABLE topology_links ADD COLUMN color VARCHAR(32) DEFAULT '#66727f'"))
        if "line_style" not in columns:
            with engine.begin() as connection:
                connection.execute(text("ALTER TABLE topology_links ADD COLUMN line_style VARCHAR(24) DEFAULT 'solid' NOT NULL"))
    if "devices" in inspector.get_table_names():
        columns = {column["name"] for column in inspector.get_columns("devices")}
        if "port_columns" not in columns:
            with engine.begin() as connection:
                connection.execute(text("ALTER TABLE devices ADD COLUMN port_columns INTEGER DEFAULT 8 NOT NULL"))
