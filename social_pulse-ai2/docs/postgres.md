# PostgreSQL Documentation

This guide explains how to set up and use PostgreSQL with **SocialPulse AI** on a Windows development environment.

## Installing PostgreSQL

1. Download the Windows installer from the official site:
   https://www.postgresql.org/download/windows/
2. Run the installer and follow the prompts (default port **5432** is fine).
3. Remember the password you set for the `postgres` super‑user – you’ll need it for the `.env` file.

## Configuring the Project

Create a `.env` file (or edit the existing one) with the following variables:

```dotenv
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=socialpulse
POSTGRES_USER=postgres
POSTGRES_PASSWORD=<your‑password>
```

The `connection.get_engine()` helper reads these variables and builds a SQLAlchemy engine.

## Running the Database Locally

You can start the PostgreSQL service via the Windows Services manager, or use the command line:

```powershell
net start postgresql-x64-14
```

To stop it:

```powershell
net stop postgresql-x64-14
```

## Using Testcontainers for CI

The integration tests use **Testcontainers** to spin up a temporary PostgreSQL container. On Windows, Docker Desktop must be running for these tests. The test suite automatically skips Docker‑dependent tests when Docker is unavailable, as implemented in `tests/conftest.py`.

## Common Issues on Windows

- **Port conflicts**: Ensure no other service is using port 5432.
- **Docker not running**: Integration tests marked `@pytest.mark.postgres` will be skipped if Docker Desktop isn’t started.
- **Firewall**: Allow `postgres.exe` through the Windows firewall if you encounter connection errors.

## Verifying the Connection

Run the following snippet to confirm the engine can connect:

```python
from social_pulse_ai.warehouse.connection import get_engine
engine = get_engine()
with engine.connect() as conn:
    result = conn.execute("SELECT version();")
    print(result.fetchone())
```

If you see the PostgreSQL version printed, the setup is complete.
