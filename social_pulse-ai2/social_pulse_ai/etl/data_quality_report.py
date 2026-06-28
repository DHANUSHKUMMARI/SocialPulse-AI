from dataclasses import dataclass, field
from typing import Dict, List, Optional
import json


@dataclass
class DataQualityReport:
    """Container for data quality metrics produced by ETL stages.

    Includes severity counts, a weighted quality score, and helper
    serialization methods for downstream reporting.
    """

    # Row metrics
    total_rows: int = 0
    rows_out: int = 0
    valid_rows: int = 0
    invalid_rows: int = 0
    duplicate_rows: int = 0

    # Missing / null information
    null_counts: Dict[str, int] = field(default_factory=dict)
    missing_values: Dict[str, int] = field(default_factory=dict)

    # Issue collections
    warnings: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    schema_errors: List[str] = field(default_factory=list)
    business_rule_violations: List[str] = field(default_factory=list)
    url_issues: List[str] = field(default_factory=list)
    referential_issues: List[str] = field(default_factory=list)

    # Severity bookkeeping
    severity_counts: Dict[str, int] = field(
        default_factory=lambda: {"INFO": 0, "WARNING": 0, "ERROR": 0, "CRITICAL": 0}
    )

    # Scoring & timing
    quality_score: float = 0.0
    validation_duration: float = 0.0

    # Stage status and extensibility
    stage_status: str = "pending"
    extra_metrics: Dict[str, Optional[object]] = field(default_factory=dict)

    # ---------------------------------------------------------------------
    # Serialization helpers
    # ---------------------------------------------------------------------
    def to_dict(self) -> Dict[str, object]:
        """Return a plain‑dict representation suitable for JSON encoding."""
        return {
            "total_rows": self.total_rows,
            "rows_out": self.rows_out,
            "valid_rows": self.valid_rows,
            "invalid_rows": self.invalid_rows,
            "duplicate_rows": self.duplicate_rows,
            "null_counts": self.null_counts,
            "missing_values": self.missing_values,
            "warnings": self.warnings,
            "errors": self.errors,
            "schema_errors": self.schema_errors,
            "business_rule_violations": self.business_rule_violations,
            "url_issues": self.url_issues,
            "referential_issues": self.referential_issues,
            "severity_counts": self.severity_counts,
            "quality_score": self.quality_score,
            "validation_duration": self.validation_duration,
            "stage_status": self.stage_status,
            "extra_metrics": self.extra_metrics,
        }

    def to_json(self, *, indent: int = 2) -> str:
        """Serialize the report to a JSON string (pretty‑printed)."""
        return json.dumps(self.to_dict(), indent=indent, default=str)
