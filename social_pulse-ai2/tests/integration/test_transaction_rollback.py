import pytest
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError
from social_pulse_ai.warehouse.loader import WarehouseLoaderStage
from tests.conftest_postgres import engine, get_inspector

@pytest.fixture(scope="function")
def loader(engine):
    return WarehouseLoaderStage()

def test_transaction_rollback(engine, loader):
    # Start a transaction manually
    connection = engine.connect()
    trans = connection.begin()
    try:
        # Insert a row into fact_post (minimal required columns)
        connection.execute(
            "INSERT INTO fact_post (canonical_id, platform_key, category_key, content_type_key, date_key) VALUES (\'test1\', 1, 1, 1, 1)"
        )
        # Simulate failure that raises IntegrityError (duplicate primary key)
        connection.execute(
            "INSERT INTO fact_post (post_key, canonical_id, platform_key, category_key, content_type_key, date_key) VALUES (1, \'duplicate\', 1, 1, 1, 1)"
        )
        trans.commit()
    except Exception as exc:
        trans.rollback()
        # Ensure exception is IntegrityError
        assert isinstance(exc, IntegrityError)
    finally:
        connection.close()

    # Verify that no rows remain after rollback
    inspector = inspect(engine)
    rows = list(engine.execute("SELECT post_key FROM fact_post"))
    assert len(rows) == 0, "Rows should be rolled back on IntegrityError"
