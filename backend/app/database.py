"""
SQLAlchemy engine + session management.

Vercel Functions are stateless and may reuse warm processes. Use Neon's
pooled endpoint with NullPool so each request checks out a short-lived
connection through PgBouncer instead of retaining idle sockets.
"""
from contextlib import contextmanager
from typing import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from sqlalchemy.pool import NullPool

from app.config import get_settings

settings = get_settings()
is_vercel = bool(__import__("os").environ.get("VERCEL"))

engine_options = {
    "pool_pre_ping": True,
    "future": True,
}
if settings.DATABASE_URL.startswith("sqlite"):
    engine_options["connect_args"] = {"check_same_thread": False}
elif is_vercel:
    engine_options["poolclass"] = NullPool
else:
    engine_options.update({"pool_size": 5, "max_overflow": 2, "pool_recycle": 300})

engine = create_engine(settings.DATABASE_URL, **engine_options)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)


class Base(DeclarativeBase):
    """Shared declarative base for all ORM models."""
    pass


def get_db() -> Generator:
    """FastAPI dependency: yields a request-scoped DB session and always closes it."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@contextmanager
def session_scope():
    """Context manager for scripts/services outside a FastAPI request."""
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
