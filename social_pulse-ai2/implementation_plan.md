# Code Cleanup and Lint Fix Plan

## Goal

Resolve linting errors, undefined names, and import ordering issues across the project to ensure the codebase passes `ruff --fix`, `black`, and the test suite.

## User Review Required

> [!IMPORTANT]
> No breaking API changes are introduced. The fixes are purely structural (imports, type hints, unused variables).

## Open Questions

- None.

## Proposed Changes

---
### [MODIFY] warehouse/connection.py
- Import `Engine` from `sqlalchemy.engine` for proper type hinting.

---
### [MODIFY] warehouse/dimension_loader.py
- Add `from datetime import datetime` import for type hint.

---
### [MODIFY] Multiple ETL stage files (`bronze.py`, `cleaning.py`, etc.)
- Move all imports to the top of each file.
- Remove duplicate or stray imports inside functions.

---
### [MODIFY] collectors/youtube.py
- Consolidate all imports at the top of the file.
- Ensure `load_dotenv` is called after imports.

---
### [MODIFY] analytics/api/routes/model_info.py
- Remove the unused `settings = get_settings()` assignment.

---
### [MODIFY] Various files with `E402` errors
- Re‑order imports to satisfy `ruff` (standard library first, then third‑party, then local).
- Add missing imports for any referenced names (e.g., `Engine`, `datetime`).

---
## Verification Plan

- Run `python -m ruff check "d:/Social Engagement Initiative/social_pulse-ai2/social_pulse_ai" --fix`.
- Run `python -m black "d:/Social Engagement Initiative/social_pulse-ai2/social_pulse_ai"`.
- Execute `python -m pytest -q`.
- Ensure the FastAPI app starts without import errors.
