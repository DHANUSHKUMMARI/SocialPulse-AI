"""
SocialPulse AI - Database Connection Manager

Manages SQLAlchemy engine, session factory, and connection pooling.
Designed for PostgreSQL with connection pool tuned for analytics workloads,
with a fallback to SQLite for local development and testing.

Business Purpose:
    Provides a reliable, pool-managed database connection layer that
    can handle concurrent read/write operations from the ETL pipeline,
    Streamlit dashboard, and ML training jobs simultaneously.
"""

import logging
from contextlib import contextmanager
from typing import Generator
import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, declarative_base, Session
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.exc import SQLAlchemyError

from backend.config import settings

logger = logging.getLogger(__name__)

# Base class for SQLAlchemy ORM models
Base = declarative_base()

# Initialize SQLAlchemy engine with robust connection pooling
try:
    # Use SQLite for testing/development if DB_HOST is sqlite
    if "sqlite" in settings.db.url or settings.app.env == "testing":
        logger.info("Using SQLite database configuration.")
        engine = create_engine(
            settings.db.url,
            connect_args={
                "check_same_thread": False
            },  # Needed for SQLite multi-threading
        )
    else:
        logger.info(
            f"Connecting to PostgreSQL at {settings.db.host}:{settings.db.port}"
        )
        engine = create_engine(
            settings.db.url,
            pool_size=settings.db.pool_size,
            max_overflow=settings.db.max_overflow,
            pool_pre_ping=True,  # Verifies connections before using them
            pool_recycle=3600,  # Recycle connections older than 1 hour
            connect_args={"connect_timeout": 10},
        )

    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
except Exception as e:
    logger.error(f"Failed to create SQLAlchemy engine: {e}")
    raise


@contextmanager
def get_db() -> Generator[Session, None, None]:
    """Context manager for database sessions.

    Yields:
        Session: Active SQLAlchemy session.

    Rolls back automatically on exception and always closes the session.
    """
    db = SessionLocal()
    try:
        yield db
    except Exception as e:
        db.rollback()
        logger.error(f"Database session exception occurred, rolled back: {e}")
        raise
    finally:
        db.close()


def init_db() -> None:
    """Initialize the database schema by creating all tables."""
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("Database schema initialized successfully.")
    except Exception as e:
        logger.error(f"Failed to initialize database schema: {e}")
        raise


def test_connection() -> bool:
    """Test connection to the database.

    Returns:
        bool: True if connection is successful, False otherwise.
    """
    try:
        with get_db() as db:
            db.execute(text("SELECT 1"))
            logger.info("Database connection test successful.")
            return True
    except Exception as e:
        logger.error(f"Database connection test failed: {e}")
        return False


class DatabaseManager:
    """Helper class for bulk database operations and pandas integration."""

    @staticmethod
    def bulk_insert(db: Session, model_class, data: list[dict]) -> int:
        """Bulk insert list of dictionaries into a table.

        Args:
            db: Active SQLAlchemy session.
            model_class: SQLAlchemy model class.
            data: List of dicts representing rows.

        Returns:
            int: Number of records inserted.
        """
        if not data:
            return 0
        try:
            db.bulk_insert_mappings(model_class, data)
            db.commit()
            logger.debug(
                f"Bulk inserted {len(data)} records into {model_class.__tablename__}"
            )
            return len(data)
        except SQLAlchemyError as e:
            db.rollback()
            logger.error(f"Bulk insert failed for {model_class.__tablename__}: {e}")
            raise

    @staticmethod
    def upsert_dataframe(
        db: Session, model_class, df: pd.DataFrame, index_elements: list[str]
    ) -> int:
        """Upsert a pandas DataFrame into a PostgreSQL table.

        Falls back to a row-by-row update for SQLite.

        Args:
            db: Active SQLAlchemy session.
            model_class: SQLAlchemy model class.
            df: Pandas DataFrame containing the data.
            index_elements: Primary key or unique constraint columns for conflict checking.

        Returns:
            int: Number of records upserted.
        """
        if df.empty:
            return 0

        # Convert DataFrame to list of dicts, handling NaNs
        records = df.to_dict(orient="records")
        # Replace NaN with None for database compatibility
        cleaned_records = []
        for record in records:
            cleaned_records.append(
                {k: (None if pd.isna(v) else v) for k, v in record.items()}
            )

        # Check if database is SQLite or PostgreSQL
        is_sqlite = db.bind.dialect.name == "sqlite"

        if is_sqlite:
            return DatabaseManager._upsert_sqlite(
                db, model_class, cleaned_records, index_elements
            )
        else:
            return DatabaseManager._upsert_postgresql(
                db, model_class, cleaned_records, index_elements
            )

    @staticmethod
    def _upsert_postgresql(
        db: Session, model_class, records: list[dict], index_elements: list[str]
    ) -> int:
        """PostgreSQL-specific high-performance upsert using ON CONFLICT DO UPDATE."""
        try:
            table = model_class.__table__
            inserted_count = 0

            # Batch upserts in chunks of 1000
            chunk_size = 1000
            for i in range(0, len(records), chunk_size):
                chunk = records[i : i + chunk_size]
                stmt = pg_insert(table).values(chunk)

                # Build update dict for all columns except conflict keys
                update_dict = {
                    col.name: stmt.excluded[col.name]
                    for col in table.columns
                    if col.name not in index_elements and not col.primary_key
                }

                upsert_stmt = stmt.on_conflict_do_update(
                    index_elements=index_elements, set_=update_dict
                )
                db.execute(upsert_stmt)
                inserted_count += len(chunk)

            db.commit()
            logger.info(
                f"Upserted {inserted_count} records into PostgreSQL table {model_class.__tablename__}"
            )
            return inserted_count
        except SQLAlchemyError as e:
            db.rollback()
            logger.error(
                f"PostgreSQL upsert failed for {model_class.__tablename__}: {e}"
            )
            raise

    @staticmethod
    def _upsert_sqlite(
        db: Session, model_class, records: list[dict], index_elements: list[str]
    ) -> int:
        """SQLite-compatible upsert (row-by-row or INSERT OR REPLACE)."""
        try:
            inserted_count = 0
            for record in records:
                # Find existing record by conflict keys
                query = db.query(model_class)
                for key in index_elements:
                    query = query.filter(getattr(model_class, key) == record[key])

                existing = query.first()
                if existing:
                    # Update existing fields
                    for k, v in record.items():
                        if k not in index_elements:
                            setattr(existing, k, v)
                else:
                    # Insert new record
                    new_obj = model_class(**record)
                    db.add(new_obj)
                inserted_count += 1

            db.commit()
            logger.info(
                f"Upserted {inserted_count} records into SQLite table {model_class.__tablename__}"
            )
            return inserted_count
        except SQLAlchemyError as e:
            db.rollback()
            logger.error(f"SQLite upsert failed for {model_class.__tablename__}: {e}")
            raise
