# Testing Documentation

This guide explains how to run the project's test suite and how to extend it.

## Running the Tests

```powershell
# Activate your virtual environment first
.venv\Scripts\activate

# Run all tests (fast unit tests + integration tests that do not require Docker)
python -m pytest -q
```

To include the PostgreSQL integration tests (requires Docker), ensure Docker Desktop is running and execute:

```powershell
python -m pytest -m postgres -q
```

## Test Organization

- **Unit Tests** – under `tests/` without any markers. Fast and run on every commit.
- **Integration Tests** – marked with `@pytest.mark.integration` or `@pytest.mark.postgres` and use Testcontainers. They are skipped on Windows when Docker is unavailable.
- **Performance Benchmarks** – located in `tests/performance/`. Run with:

```powershell
python -m pytest tests/performance/ --benchmark-only
```

## Adding New Tests

1. Create a file `tests/<module>/test_<feature>.py`.
2. Follow the existing naming and fixture patterns.
3. Add a short docstring describing the purpose.
4. Run the suite locally to ensure it passes before committing.

## Continuous Integration

The GitHub Actions workflow `postgres.yml` runs the full suite on Ubuntu containers where Docker is available. Skipped tests are reported as `s` in the CI logs.
