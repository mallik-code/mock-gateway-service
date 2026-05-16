import os
from contextlib import contextmanager
from typing import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.db.models import Base

_engine = None
_SessionLocal = None
_db_available = False


def init_db() -> bool:
    """
    Initialise the database engine and create tables.

    Returns True if successful, False if DATABASE_URL is not set or
    the database is unreachable.  The gateway operates normally either way.
    """
    global _engine, _SessionLocal, _db_available

    database_url = os.getenv("DATABASE_URL", "").strip()
    if not database_url:
        print("[DB] DATABASE_URL not set — running without persistence.")
        _db_available = False
        return False

    try:
        _engine = create_engine(
            database_url,
            pool_pre_ping=True,
            pool_size=5,
            max_overflow=10,
            connect_args={"connect_timeout": 5},
        )
        # Verify connectivity
        with _engine.connect() as conn:
            conn.execute(text("SELECT 1"))

        Base.metadata.create_all(_engine)
        _SessionLocal = sessionmaker(bind=_engine, autoflush=False, autocommit=False)
        _db_available = True
        print("[DB] Connected and schema initialised.")
        return True
    except Exception as exc:
        print(f"[DB] Failed to connect — running without persistence. Reason: {exc}")
        _db_available = False
        _engine = None
        _SessionLocal = None
        return False


def is_db_available() -> bool:
    return _db_available


@contextmanager
def get_session() -> Generator[Session, None, None]:
    """
    Context manager that yields a SQLAlchemy Session.

    Callers must check is_db_available() before calling this, or guard
    against RuntimeError themselves.
    """
    if not _db_available or _SessionLocal is None:
        raise RuntimeError("Database is not available.")
    session: Session = _SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
