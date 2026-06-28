import os
import sqlite3
import json
from typing import List, Dict, Any

from ..config import Settings

class FeatureRepository:
    """SQLite repository for feature storage.

    Table schema:
        canonical_id TEXT PRIMARY KEY,
        data TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    """

    def __init__(self) -> None:
        # Ensure the directory exists
        self.store_dir = Settings().FEATURE_STORE_DIRECTORY
        os.makedirs(self.store_dir, exist_ok=True)
        self.db_path = os.path.join(self.store_dir, "feature_store.db")
        self.conn = sqlite3.connect(self.db_path, detect_types=sqlite3.PARSE_DECLTYPES)
        self._ensure_table()

    def _ensure_table(self) -> None:
        query = """
        CREATE TABLE IF NOT EXISTS feature_store (
            canonical_id TEXT PRIMARY KEY,
            data TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """
        self.conn.execute(query)
        self.conn.commit()

    def save(self, canonical_id: str, data: Dict[str, Any]) -> None:
        """Insert a new feature record.
        Raises sqlite3.IntegrityError if the id already exists.
        """
        query = "INSERT INTO feature_store (canonical_id, data) VALUES (?, ?);"
        self.conn.execute(query, (canonical_id, json.dumps(data)))
        self.conn.commit()

    def load(self, canonical_id: str) -> Dict[str, Any]:
        """Load a feature record by id.
        Raises KeyError if not found.
        """
        cursor = self.conn.execute(
            "SELECT data FROM feature_store WHERE canonical_id = ?;",
            (canonical_id,)
        )
        row = cursor.fetchone()
        if row is None:
            raise KeyError(f"Feature with id {canonical_id} not found")
        return json.loads(row[0])

    def update(self, canonical_id: str, data: Dict[str, Any]) -> None:
        """Update an existing record.
        Raises KeyError if the record does not exist.
        """
        query = """
        UPDATE feature_store
        SET data = ?, updated_at = CURRENT_TIMESTAMP
        WHERE canonical_id = ?;
        """
        cur = self.conn.execute(query, (json.dumps(data), canonical_id))
        if cur.rowcount == 0:
            raise KeyError(f"Feature with id {canonical_id} not found")
        self.conn.commit()

    def delete(self, canonical_id: str) -> None:
        query = "DELETE FROM feature_store WHERE canonical_id = ?;"
        cur = self.conn.execute(query, (canonical_id,))
        if cur.rowcount == 0:
            raise KeyError(f"Feature with id {canonical_id} not found")
        self.conn.commit()

    def exists(self, canonical_id: str) -> bool:
        cursor = self.conn.execute(
            "SELECT 1 FROM feature_store WHERE canonical_id = ?;",
            (canonical_id,)
        )
        return cursor.fetchone() is not None

    def list_keys(self) -> List[str]:
        cursor = self.conn.execute("SELECT canonical_id FROM feature_store;")
        return [row[0] for row in cursor.fetchall()]
