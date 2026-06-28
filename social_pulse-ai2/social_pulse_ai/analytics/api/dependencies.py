from sqlalchemy.orm import Session

# Reuse the existing warehouse connection session factory
from social_pulse_ai.warehouse.connection import SessionLocal


def get_db() -> Session:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_current_user() -> dict:
    """Placeholder authentication dependency.
    Returns a dummy user dict. Replace with real auth logic as needed.
    """
    return {"username": "test_user", "id": "dummy"}
