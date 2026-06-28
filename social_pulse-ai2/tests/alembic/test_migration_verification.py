import os
import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import inspect

# Skip tests on Windows when Docker is unavailable
try:
    from tests.conftest_postgres import _docker_available
except Exception:
    _docker_available = lambda: False

if not _docker_available():
    pytest.skip(
        "Docker not available on this system; skipping Alembic migration verification.",
        allow_module_level=True,
    )


ALEMBIC_INI = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..", "alembic.ini")
)


@pytest.fixture(scope="function")
def alembic_cfg():
    cfg = Config(ALEMBIC_INI)
    # Override URL to use the test container's engine URL
    cfg.set_main_option("sqlalchemy.url", os.getenv("POSTGRES_URL"))
    return cfg


def test_alembic_migration_cycle(engine, alembic_cfg):
    # Upgrade to head
    command.upgrade(alembic_cfg, "head")
    inspector = inspect(engine)
    # Verify expected tables exist
    tables = inspector.get_table_names()
    expected_tables = [
        "dim_platform",
        "dim_category",
        "dim_content_type",
        "dim_date",
        "fact_post",
    ]
    for tbl in expected_tables:
        assert tbl in tables
    # Downgrade to base (no revisions should leave no tables)
    command.downgrade(alembic_cfg, "base")
    tables_after_down = inspector.get_table_names()
    assert not tables_after_down, "All tables should be dropped after downgrade to base"
    # Upgrade again to ensure re‑creation works
    command.upgrade(alembic_cfg, "head")
    inspector2 = inspect(engine)
    tables2 = inspector2.get_table_names()
    for tbl in expected_tables:
        assert tbl in tables2
