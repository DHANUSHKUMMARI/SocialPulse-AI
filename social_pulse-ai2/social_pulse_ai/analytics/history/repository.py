# analytics/history/repository.py
"""SQLite repository for storing prediction history.

Each prediction is stored with its request_id, timestamp, model version, prediction
value, confidence, reaction, and optionally the raw input features (as JSON).
"""

import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from ..config import get_settings


class PredictionHistoryRepository:
    def __init__(self) -> None:
        settings = get_settings()
        self.base_dir = Path(settings.FEATURE_STORE_DIRECTORY)  # reuse feature store directory for simplicity
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.db_path = self.base_dir / "prediction_history.db"
        self.conn = sqlite3.connect(str(self.db_path))
        self._ensure_table()

    def _ensure_table(self) -> None:
        cur = self.conn.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS predictions (
                request_id TEXT PRIMARY KEY,
                timestamp TEXT NOT NULL,
                model_version TEXT NOT NULL,
                prediction REAL NOT NULL,
                confidence REAL NOT NULL,
                reaction TEXT NOT NULL,
                features TEXT
            );
            """
        )
        self.conn.commit()

    def record(self, entry: Dict[str, Any]) -> None:
        """Insert a prediction record.

        Expected keys in *entry*: request_id, timestamp (ISO), model_version,
        prediction, confidence, reaction, optional features dict.
        """
        cur = self.conn.cursor()
        cur.execute(
            """
            INSERT OR REPLACE INTO predictions
            (request_id, timestamp, model_version, prediction, confidence, reaction, features)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                entry["request_id"],
                entry["timestamp"],
                entry["model_version"],
                entry["prediction"],
                entry["confidence"],
                entry["reaction"],
                json.dumps(entry.get("features", {})),
            ),
        )
        self.conn.commit()

    def list(self, limit: int = 100) -> List[Dict[str, Any]]:
        cur = self.conn.cursor()
        cur.execute(
            "SELECT request_id, timestamp, model_version, prediction, confidence, reaction, features "
            "FROM predictions ORDER BY timestamp DESC LIMIT ?",
            (limit,),
        )
        rows = cur.fetchall()
        result: List[Dict[str, Any]] = []
        for r in rows:
            features_json = r[6]
            features = json.loads(features_json) if features_json else {}
            result.append(
                {
                    "request_id": r[0],
                    "timestamp": r[1],
                    "model_version": r[2],
                    "prediction": r[3],
                    "confidence": r[4],
                    "reaction": r[5],
                    "features": features,
                }
            )
        return result
