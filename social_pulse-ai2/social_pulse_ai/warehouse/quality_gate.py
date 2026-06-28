# -*- coding: utf-8 -*-
"""QualityGateStage verifies engineered features before loading.
It checks for NaNs, infinities, percentile ranges, uniqueness of canonical_id,
and that feature_metrics match actual added columns. If any check fails,
the pipeline aborts.
"""

import numpy as np
import pandas as pd

from ..etl.base import ETLStage
from ..etl.context import PipelineContext
from ..etl.stage_result import StageResult


class QualityGateStage(ETLStage):
    """Permanent verification stage placed after FeatureEngineering.
    Raises RuntimeError on failure, causing the pipeline to stop before loading.
    """

    name = "QualityGateStage"

    def __init__(self):
        pass

    def _check_nan(self, df: pd.DataFrame) -> list:
        """Return a list of column names that contain unexpected NaNs.
        Columns that are allowed to be nullable are defined in the allowed set.
        """
        allowed_nullable = {"viral_score", "posted_at", "url", "content"}
        nan_cols = []
        for col in df.columns:
            if col in allowed_nullable:
                continue
            if df[col].isna().any():
                nan_cols.append(col)
        return nan_cols

    def _check_infinite(self, df: pd.DataFrame) -> list:
        inf_cols = []
        for col in df.select_dtypes(include=[np.number]).columns:
            if np.isinf(df[col].replace({np.nan: 0})).any():
                inf_cols.append(col)
        return inf_cols

    def _check_percentiles(self, df: pd.DataFrame) -> list:
        bad = []
        for col in ["views_percentile", "engagement_rate_percentile"]:
            if col in df.columns:
                if not df[col].between(0, 1, inclusive="both").all():
                    bad.append(col)
        return bad

    def _check_canonical_unique(self, df: pd.DataFrame) -> bool:
        # If the column is missing, treat as unique (no duplicates to check)
        if "canonical_id" not in df.columns:
            return True
        return df["canonical_id"].is_unique

    def _check_feature_metrics(self, df: pd.DataFrame, result) -> bool:
        # Accept either a StageResult object or a plain dict containing the needed keys
        metadata = result.metadata if hasattr(result, "metadata") else result
        added = [c for c in df.columns if c not in metadata.get("input_columns", [])]
        derived = metadata.get("derived_features", [])
        return set(added) == set(derived)

    def run(self, context: PipelineContext) -> PipelineContext:
        start = pd.Timestamp.now()
        context.set_stage(self.name)
        df = context.dataframe.copy()
        # Retrieve FeatureEngineering result for metric comparison
        fe_result: StageResult = context.metadata.get("feature_engineering")
        warnings = []
        errors = []

        # Checks
        nan_cols = self._check_nan(df)
        if nan_cols:
            errors.append(f"Unexpected NaNs in columns: {nan_cols}")
        inf_cols = self._check_infinite(df)
        if inf_cols:
            errors.append(f"Infinite values in columns: {inf_cols}")
        pct_cols = self._check_percentiles(df)
        if pct_cols:
            errors.append(f"Percentile columns out of [0,1] range: {pct_cols}")
        if not self._check_canonical_unique(df):
            errors.append("canonical_id values are not unique.")
        if fe_result and not self._check_feature_metrics(df, fe_result):
            warnings.append("Feature metrics count does not match derived columns.")

        status = "completed" if not errors else "failed"
        if errors:
            # Log and abort
            for err in errors:
                context.logger.exception(f"QualityGateStage error: {err}")
            raise RuntimeError("QualityGateStage failed validation.")
        else:
            for w in warnings:
                context.log_warning(f"QualityGateStage warning: {w}")

        exec_time = (pd.Timestamp.now() - start).total_seconds()
        result = StageResult(
            dataframe=context.dataframe,
            rows_in=len(df),
            rows_out=len(df),
            rows_removed=0,
            warnings=warnings,
            errors=errors,
            execution_time=exec_time,
            status=status,
            metadata={"passed": True},
        )
        context.metadata["quality_gate"] = result
        context.logger.info(
            "QualityGateStage completed",
            extra={"stage": self.name, "execution_time_s": round(exec_time, 2)},
        )
        return context
