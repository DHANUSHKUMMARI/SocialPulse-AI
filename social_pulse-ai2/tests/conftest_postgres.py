import os
import pytest
from testcontainers.core.docker_client import DockerClient
from testcontainers.postgres import PostgresContainer


def _docker_available() -> bool:
    """Return True if a Docker daemon is reachable, else False."""
    try:
        client = DockerClient()
        client.version()
        return True
    except Exception:
        return False


@pytest.fixture(scope="session")
def postgres_container():
    """Start a PostgreSQL container for the test session using postgres:15-alpine.
    If Docker is not available, the tests that depend on this fixture will be skipped.
    """
    if not _docker_available():
        pytest.skip(
            "Docker daemon not available – skipping PostgreSQL integration tests"
        )
    with PostgresContainer(image="postgres:15-alpine") as container:
        postgres_url = container.get_connection_url()
        os.environ["POSTGRES_URL"] = postgres_url
        from social_pulse_ai.warehouse import connection as conn_mod

        conn_mod._engine_cache.clear()
        yield postgres_url
        os.environ.pop("POSTGRES_URL", None)
        conn_mod._engine_cache.clear()


@pytest.fixture(scope="function")
def engine(postgres_container):
    """Provide a SQLAlchemy Engine connected to the PostgreSQL container via the project helper."""
    from social_pulse_ai.warehouse import connection as conn_mod

    conn_mod._engine_cache.clear()
    return conn_mod.get_engine()


def get_inspector(engine):
    """Helper to obtain a SQLAlchemy Inspector for a given engine."""
    from sqlalchemy import inspect

    return inspect(engine)
