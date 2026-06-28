import pytest
import sqlalchemy
from sqlalchemy import inspect

# Fixture to provide a fresh in‑memory SQLite engine for each test
@pytest.fixture(scope="function")
def engine(monkeypatch):
    """Create a new SQLite engine and clear any cached engine.
    The tests use the ``connection`` module's ``get_engine`` helper so
    that the same code path used in production is exercised.
    """
    monkeypatch.setenv("WAREHOUSE_URL", "sqlite:///:memory:")
    from social_pulse_ai.warehouse import connection as conn_mod
    conn_mod._engine_cache.clear()
    return conn_mod.get_engine()


def test_schema_tables_created(engine):
    """Create all tables defined in ``schema`` and verify their existence.
    This exercises the ``metadata.create_all`` call and ensures the
    Table objects are correctly configured.
    """
    from social_pulse_ai.warehouse import schema
    # Create tables
    schema.metadata.create_all(engine)

    insp = inspect(engine)
    tables = set(insp.get_table_names())
    expected_tables = {
        "dim_platform",
        "dim_category",
        "dim_content_type",
        "dim_date",
        "fact_post",
        "fact_comment",
    }
    assert expected_tables.issubset(tables)

    # Verify a few column definitions and constraints on a dimension table
    platform_cols = {c["name"] for c in insp.get_columns("dim_platform")}
    assert {"platform_key", "platform"}.issubset(platform_cols)
    # Primary key
    pk = insp.get_pk_constraint("dim_platform")["constrained_columns"]
    assert pk == ["platform_key"]
    # Unique constraint on platform column
    uniques = insp.get_unique_constraints("dim_platform")
    assert any(u["column_names"] == ["platform"] for u in uniques)

    # Verify foreign keys on the fact table reference all dimension tables
    fks = insp.get_foreign_keys("fact_post")
    referred = {(fk["referred_table"], fk["referred_columns"][0]) for fk in fks}
    expected_refs = {
        ("dim_platform", "platform_key"),
        ("dim_category", "category_key"),
        ("dim_content_type", "content_type_key"),
        ("dim_date", "date_key"),
    }
    assert expected_refs.issubset(referred)


def test_schema_drop_all(engine):
    """After dropping all tables the schema should be empty.
    This ensures ``metadata.drop_all`` works without raising errors.
    """
    from social_pulse_ai.warehouse import schema
    schema.metadata.create_all(engine)
    schema.metadata.drop_all(engine)
    insp = inspect(engine)
    assert insp.get_table_names() == []
