from collections.abc import Generator

from sqlmodel import Session, SQLModel, create_engine

from .config import settings

connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
engine = create_engine(settings.database_url, connect_args=connect_args, pool_pre_ping=True)


def init_db() -> None:
    from . import models  # noqa: F401  (register tables)

    SQLModel.metadata.create_all(engine)
    _ensure_user_token_version()
    _ensure_booking_whiteboard_link()


def _ensure_user_token_version() -> None:
    """Add users.token_version to pre-existing databases (create_all never alters)."""
    from sqlalchemy import inspect, text

    if "users" not in inspect(engine).get_table_names():
        return
    columns = {c["name"] for c in inspect(engine).get_columns("users")}
    if "token_version" not in columns:
        with engine.begin() as conn:
            conn.execute(text("ALTER TABLE users ADD COLUMN token_version INTEGER NOT NULL DEFAULT 0"))


def _ensure_booking_whiteboard_link() -> None:
    """Add bookings.whiteboard_link to pre-existing databases."""
    from sqlalchemy import inspect, text

    if "bookings" not in inspect(engine).get_table_names():
        return
    columns = {c["name"] for c in inspect(engine).get_columns("bookings")}
    if "whiteboard_link" not in columns:
        with engine.begin() as conn:
            conn.execute(text("ALTER TABLE bookings ADD COLUMN whiteboard_link VARCHAR NOT NULL DEFAULT ''"))


def get_session() -> Generator[Session, None, None]:
    with Session(engine) as session:
        yield session
