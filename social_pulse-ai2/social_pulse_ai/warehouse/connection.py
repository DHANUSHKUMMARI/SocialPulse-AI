# -*- coding: utf-8 -*-
"""SQLAlchemy ORM connection helper.
Creates an engine based on environment variables.
Defaults to a local SQLite database for development.
"""

import os
from contextlib import contextmanager
from sqlalchemy import create_engine
from sqlalchemy.orm import scoped_session, sessionmaker
from sqlalchemy.engine import Engine
from sqlalchemy.engine.url import make_url, URL

# Default SQLite database URL (no leading "./")
DEFAULT_DB_URL = "sqlite:///warehouse.db"

# Cache mapping resolved DB URL string to Engine instances
_engine_cache: dict[str, "Engine"] = {}


def _resolve_db_url() -> URL:
    """Resolve the database URL with precedence:
    1. ``POSTGRES_URL``
    2. ``WAREHOUSE_URL``
    3. ``DEFAULT_DB_URL``
    Returns a :class:`sqlalchemy.engine.URL` object. SQLite paths are normalized
    so ``engine.url.database`` equals ``warehouse.db``.
    """
    # Highest precedence: POSTGRES_URL
    db_url = os.getenv("POSTGRES_URL")
    # Fallback to WAREHOUSE_URL or the default SQLite URL
    if not db_url:
        db_url = os.getenv("WAREHOUSE_URL", DEFAULT_DB_URL)
    # Parse and validate the URL
    try:
        url_obj: URL = make_url(db_url)
    except Exception as exc:
        raise Exception(f"Invalid database URL: {db_url}") from exc
    # Only sqlite and postgresql are supported for this project
    if url_obj.drivername not in {"sqlite", "postgresql"}:
        raise Exception(f"Unsupported database URL: {db_url}")
    # Normalise SQLite paths – strip a leading "./" if present
    if url_obj.drivername == "sqlite" and isinstance(url_obj.database, str):
        clean_db = url_obj.database.lstrip("./")
        url_obj = url_obj._replace(database=clean_db)
    return url_obj


def get_engine():
    """Return a cached SQLAlchemy ``Engine`` for the resolved DB URL.
    A new engine is created only when the resolved URL changes.
    """
    url_obj = _resolve_db_url()
    cache_key = str(url_obj)
    if cache_key not in _engine_cache:
        # SQLite requires ``check_same_thread`` disabled
        connect_args = (
            {"check_same_thread": False} if url_obj.drivername == "sqlite" else {}
        )
        _engine_cache[cache_key] = create_engine(
            url_obj, echo=False, future=True, connect_args=connect_args
        )
    return _engine_cache[cache_key]


# Session factory – scoped for thread‑safety.
SessionLocal = scoped_session(
    sessionmaker(autocommit=False, autoflush=False, bind=get_engine())
)


@contextmanager
def get_session():
    """Convenient context manager for a SQLAlchemy session.
    Example:
        with get_session() as session:
            ...
    """
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
