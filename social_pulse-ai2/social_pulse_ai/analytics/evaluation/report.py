# analytics/evaluation/report.py
"""Utility to write model evaluation reports.

Creates an ``evaluation.json`` file alongside the model artefacts containing the
metrics dictionary and a timestamp. This file is later served via the
``/evaluation`` API endpoint.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any


def write_evaluation_report(metrics: Dict[str, Any], model_path: Path) -> Path:
    """Write ``evaluation.json`` next to ``model_path``.

    Args:
        metrics: Dictionary of evaluation metrics.
        model_path: Path to the saved model file (e.g., ``model.joblib``).

    Returns:
        Path to the created ``evaluation.json`` file.
    """
    report_path = model_path.parent / "evaluation.json"
    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "metrics": metrics,
    }
    with report_path.open("w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    return report_path
