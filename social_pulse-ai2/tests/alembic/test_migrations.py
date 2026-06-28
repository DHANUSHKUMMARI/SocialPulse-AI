import pytest
from pathlib import Path
from alembic.config import Config
from alembic import command
from sqlalchemy import inspect


@pytest.fixture(scope="function")
def alembic_cfg(engine):
    """Create an Alembic Config object pointing at the test engine."""
    # alembic.ini resides at project root
    ini_path = Path(__file__).resolve().parents[2] / "alembic.ini"
    cfg = Config(str(ini_path))
    cfg.set_main_option("sqlalchemy.url", str(engine.url))
    return cfg


@pytest.mark.integration
@pytest.mark.postgres
def test_alembic_migration_flow(engine, alembic_cfg):
    """Run Alembic upgrade to head and downgrade to base, verifying schema objects."""
    # Upgrade to latest migration
    command.upgrade(alembic_cfg, "head")
    insp = inspect(engine)
    tables = set(insp.get_table_names())
    # Verify core tables are present
    for tbl in [
        "dim_platform",
        "dim_category",
        "dim_content_type",
        "dim_date",
        "fact_post",
        "fact_comment",
    ]:
        assert tbl in tables
    # Verify primary key on a dimension table
    pk = insp.get_pk_constraint("dim_platform")["constrained_columns"]
    assert pk == ["platform_key"]
    # Verify foreign keys on fact table reference dimensions
    fks = insp.get_foreign_keys("fact_post")
    referred = {(fk["referred_table"], fk["referred_columns"][0]) for fk in fks}
    expected_refs = {
        ("dim_platform", "platform_key"),
        ("dim_category", "category_key"),
        ("dim_content_type", "content_type_key"),
        ("dim_date", "date_key"),
    }
    assert expected_refs.issubset(referred)

    # Downgrade all the way back to base (no tables)
    command.downgrade(alembic_cfg, "base")
    insp = inspect(engine)
    assert insp.get_table_names() == []
