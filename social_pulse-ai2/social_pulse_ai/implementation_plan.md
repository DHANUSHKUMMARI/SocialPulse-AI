# Code Cleanup and Lint Fix Implementation Plan

## Goal
Consolidate the codebase, resolve linting issues reported by **ruff**, add missing imports, and ensure the project passes linting, type checking, and tests. This prepares the code for model retraining and API execution.

## User Review Required
> [!IMPORTANT]
> No breaking API changes are introduced. The modifications are limited to import clean‑ups, removal of unused variables, and adding missing imports for undefined names (`Engine`, `datetime`). Please confirm this approach.

## Open Questions
- Should we automatically apply `ruff --fix` to remove all unused imports and reorder imports, or would you prefer a manual review of each change?
- After lint fixes, should we re‑run `black` to ensure formatting consistency?

## Proposed Changes

### Lint Fixes
- Run `ruff` with `--fix` to auto‑remove unused imports, fix import order (`E402`), and eliminate dead code.
- Manually add missing imports:
  - In `social_pulse_ai/warehouse/connection.py`: add `from sqlalchemy.engine import Engine`.
  - In `social_pulse_ai/warehouse/dimension_loader.py`: add `from datetime import datetime` (and import `date` if needed).
- Remove dead variables such as `total_weight` in `services/synthetic_data_generator.py`.
- Ensure all files have imports at the top of the file (resolve `E402` errors).
- Add any missing `Optional` imports for Pydantic models where needed.

### Type Checking
- Verify that `canonical_id` and `platform` in `analytics/schemas/prediction.py` are declared as `Optional[str]` (already done).
- Add any required `from typing import Optional` statements.

### Formatting
- Run `python -m black .` after edits to keep formatting consistent.

### Testing
- Execute the test suite: `python -m pytest -q` to ensure all tests pass.
- Run `python -m ruff check social_pulse_ai/` again to confirm no remaining lint errors.

## Verification Plan

### Automated Tests
- `python -m ruff check social_pulse_ai/ --fix`
- `python -m pytest -q`
- `python -m black .`

### Manual Verification
- Start the FastAPI server: `uvicorn social_pulse_ai.analytics.main:app --reload --port 8080`.
- Perform a curl request to the `/predict` endpoint with a sample payload to confirm the service works.

---
