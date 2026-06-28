# Analytics Documentation

This document outlines the new analytics package that provides an HTTP API for advanced data insights.

## Package Structure
```
social_pulse_ai/
├── analytics/
│   ├── __init__.py
│   └── api.py          # FastAPI application exposing analytics endpoints
```

## FastAPI Endpoint
- **GET /analytics/health** – Simple health‑check returning `{"status": "ok"}`.
- **POST /analytics/predict** – Placeholder that accepts a JSON payload with a list of feature values and returns a mock prediction (currently returns a static `{"prediction": 0.0}`).

The API is designed to be expanded with real ML models in Phase 4.

## Running the Service Locally
```powershell
# Activate virtual environment
.venv\Scripts\activate

# Install FastAPI and Uvicorn (added to requirements.txt)
pip install fastapi uvicorn

# Start the server
uvicorn social_pulse_ai.analytics.api:app --reload
```

## Integration with ETL
The `WarehouseLoaderStage` can be extended to push aggregated metrics to this service via HTTP requests.

---
