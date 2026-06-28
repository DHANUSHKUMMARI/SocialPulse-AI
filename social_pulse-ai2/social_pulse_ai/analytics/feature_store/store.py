import json
from typing import List, Dict, Any

from .repository import FeatureRepository
from .validators import (
    validate_missing,
    validate_types,
    validate_nan,
    validate_inf,
    validate_range,
    validate_numeric,
    validate_empty_strings,
    validate_columns,
)
from .transformers import prepare as transformer_prepare


class FeatureStore:
    """Public API for the Feature Store.

    The workflow is:
        1. validate(feature_dict)
        2. prepare(feature_dict) -> dict (JSON‑serialisable)
        3. Persist via FeatureRepository
    """

    def __init__(self) -> None:
        self.repo = FeatureRepository()
        # Configuration for validation and transformation could be loaded from Settings.
        # For MVP we keep them simple and expect the caller to provide the necessary lists.

    # ---------------------------------------------------------------------
    # Validation helpers
    # ---------------------------------------------------------------------
    def validate(
        self,
        feature: Dict[str, Any],
        *,
        required: List[str] = None,
        schema: Dict[str, type] = None,
        numeric_keys: List[str] = None,
        string_keys: List[str] = None,
        ranges: Dict[str, tuple] = None,
        allowed_columns: List[str] = None,
    ) -> None:
        """Run the full validation pipeline.

        Parameters are optional – only the checks for which data is provided will be executed.
        """
        if required:
            validate_missing(feature, required)
        if allowed_columns:
            validate_columns(feature, allowed_columns)
        if schema:
            validate_types(feature, schema)
        # NaN / Inf checks are generic
        validate_nan(feature)
        validate_inf(feature)
        if ranges:
            validate_range(feature, ranges)
        if numeric_keys:
            validate_numeric(feature, numeric_keys)
        if string_keys:
            validate_empty_strings(feature, string_keys)

    # ---------------------------------------------------------------------
    # Transformation helper
    # ---------------------------------------------------------------------
    def prepare(
        self, feature: Dict[str, Any], config: Dict[str, List[str]]
    ) -> Dict[str, Any]:
        """Apply the transformer pipeline and return a JSON‑serialisable dict.

        ``config`` must contain ``numeric``, ``categorical`` and ``timestamp`` lists.
        """
        df = transformer_prepare(feature, config)
        # Convert the single‑row DataFrame back to a dict
        return json.loads(df.to_json(orient="records"))[0]

    # ---------------------------------------------------------------------
    # CRUD operations
    # ---------------------------------------------------------------------
    def store(
        self,
        canonical_id: str,
        feature: Dict[str, Any],
        *,
        validation_kwargs: Dict[str, Any] = None,
        transform_config: Dict[str, List[str]] = None,
    ) -> str:
        """Validate, transform and persist a new feature record.

        Returns the ``canonical_id`` used for storage.
        """
        if validation_kwargs is None:
            validation_kwargs = {}
        if transform_config is None:
            transform_config = {}
        # Validation
        self.validate(feature, **validation_kwargs)
        # Transformation
        prepared = self.prepare(feature, transform_config)
        # Persist
        self.repo.save(canonical_id, prepared)
        return canonical_id

    def get(self, canonical_id: str) -> Dict[str, Any]:
        return self.repo.load(canonical_id)

    def update(
        self,
        canonical_id: str,
        feature: Dict[str, Any],
        *,
        validation_kwargs: Dict[str, Any] = None,
        transform_config: Dict[str, List[str]] = None,
    ) -> None:
        if validation_kwargs is None:
            validation_kwargs = {}
        if transform_config is None:
            transform_config = {}
        self.validate(feature, **validation_kwargs)
        prepared = self.prepare(feature, transform_config)
        self.repo.update(canonical_id, prepared)

    def delete(self, canonical_id: str) -> None:
        self.repo.delete(canonical_id)

    def exists(self, canonical_id: str) -> bool:
        return self.repo.exists(canonical_id)

    def list(self, limit: int = 100, offset: int = 0) -> List[Dict[str, Any]]:
        """Return a list of stored feature dictionaries (no pagination on DB side)."""
        keys = self.repo.list_keys()
        selected = keys[offset : offset + limit]
        return [self.repo.load(k) for k in selected]

    # ---------------------------------------------------------------------
    # Additional convenience methods
    # ---------------------------------------------------------------------
    def search(self, query: Dict[str, str]) -> List[Dict[str, Any]]:
        """Substring search on JSON ``data``.

        For each ``key: value`` pair, records where the stored JSON string contains the
        ``value`` as a substring (case‑insensitive) are returned.
        """
        # Build a simple LIKE query for each key/value pair.
        conn = self.repo.conn  # type: ignore[attr-defined]
        base_query = "SELECT canonical_id FROM feature_store"
        conditions = []
        params: List[Any] = []
        for k, v in query.items():
            conditions.append("json_extract(data, ?) LIKE ?")
            params.extend([f"$.{k}", f"%{v}%"])
        if conditions:
            base_query += " WHERE " + " AND ".join(conditions)
        cursor = conn.execute(base_query, params)
        ids = [row[0] for row in cursor.fetchall()]
        return [self.repo.load(i) for i in ids]

    def count(self) -> int:
        cursor = self.repo.conn.execute("SELECT COUNT(*) FROM feature_store")
        return cursor.fetchone()[0]

    def clear(self) -> None:
        self.repo.conn.execute("DELETE FROM feature_store")
        self.repo.conn.commit()
