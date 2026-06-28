"""
SocialPulse AI - Data Validator

Data quality gateway that catches issues before they reach the database.

Business Purpose:
    Garbage in, garbage out. A virality prediction model trained on
    corrupt data produces corrupt predictions. This validator is the
    quality gate that protects the entire downstream ML pipeline.
"""

from dataclasses import dataclass, field
import logging
import pandas as pd
from typing import Tuple, List

from backend.processors.schema_normalizer import SchemaNormalizer

logger = logging.getLogger(__name__)


@dataclass
class ValidationResult:
    """Contains results of a dataset validation run."""

    is_valid: bool = True
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    records_passed: int = 0
    records_failed: int = 0


class DataValidator:
    """Performs schema, type, and value boundary validation on normalized DataFrames."""

    VALID_PLATFORMS = ["youtube", "instagram", "tiktok"]
    VALID_CONTENT_TYPES = ["video", "short", "reel", "image", "carousel", "live"]

    @classmethod
    def validate(cls, df: pd.DataFrame) -> ValidationResult:
        """Validates a normalized DataFrame against schema and boundary rules.

        Args:
            df: The DataFrame to validate.

        Returns:
            ValidationResult: Audit details of the validation.
        """
        result = ValidationResult()

        if df.empty:
            result.is_valid = True
            result.warnings.append("Dataset is empty.")
            return result

        # 1. Required Columns Check
        missing_cols = [
            col
            for col in SchemaNormalizer.UNIFIED_SCHEMA_COLUMNS
            if col not in df.columns
        ]
        if missing_cols:
            result.is_valid = False
            result.errors.append(f"Missing required schema columns: {missing_cols}")
            return result

        # 2. Check for null values in primary keys
        null_ids = df["post_id"].isna().sum()
        if null_ids > 0:
            result.is_valid = False
            result.errors.append(f"Found {null_ids} rows with missing or null post_id.")

        # 3. Value Range and Boundary Checks
        # Views, likes, comments, shares, saves must be >= 0
        for col in [
            "views",
            "likes",
            "comments",
            "shares",
            "saves",
            "followers_gained",
        ]:
            if col in df.columns:
                negatives = (df[col] < 0).sum()
                if negatives > 0:
                    result.warnings.append(
                        f"Found {negatives} rows with negative values in '{col}'. These will be forced to 0."
                    )

        # Retention rate must be between 0.0 and 1.0 (or 0.0 and 100.0)
        if "retention_rate" in df.columns:
            out_of_bounds = (
                (df["retention_rate"] < 0.0) | (df["retention_rate"] > 1.0)
            ).sum()
            if out_of_bounds > 0:
                result.warnings.append(
                    f"Found {out_of_bounds} rows with 'retention_rate' out of bounds [0.0, 1.0]. "
                    "These will be clipped to boundaries."
                )

        # Platform check
        if "platform" in df.columns:
            invalid_platforms = (~df["platform"].isin(cls.VALID_PLATFORMS)).sum()
            if invalid_platforms > 0:
                result.is_valid = False
                result.errors.append(
                    f"Found {invalid_platforms} rows with invalid platform names. "
                    f"Must be one of: {cls.VALID_PLATFORMS}"
                )

        # Date validity (no future dates allowed)
        if "posted_at" in df.columns:
            future_dates = (df["posted_at"] > pd.Timestamp.utcnow()).sum()
            if future_dates > 0:
                result.warnings.append(
                    f"Found {future_dates} rows with future publishing timestamps ('posted_at')."
                )

        # Duplicate check (Warning only)
        if "post_id" in df.columns:
            duplicates = df["post_id"].duplicated().sum()
            if duplicates > 0:
                result.warnings.append(
                    f"Found {duplicates} duplicate post_ids. Downstream load will upsert (overwrite) these."
                )

        return result

    @classmethod
    def clean_and_quarantine(
        cls, df: pd.DataFrame
    ) -> Tuple[pd.DataFrame, pd.DataFrame, ValidationResult]:
        """Separates valid records from invalid records, fixing minor warning-level issues on the fly.

        Args:
            df: Normalized DataFrame.

        Returns:
            Tuple[pd.DataFrame, pd.DataFrame, ValidationResult]:
                - valid_df: Cleaned, compliant records.
                - quarantine_df: Records failing critical rules, isolated.
                - result: Validation metrics log.
        """
        if df.empty:
            return (
                pd.DataFrame(columns=df.columns),
                pd.DataFrame(columns=df.columns),
                ValidationResult(),
            )

        result = cls.validate(df)

        # Make a copy to avoid side-effects
        working_df = df.copy()

        # Define critical filter masks
        # Rule A: post_id must be non-null and non-empty
        valid_id_mask = working_df["post_id"].notna() & (
            working_df["post_id"].astype(str).str.strip() != ""
        )

        # Rule B: platform must be valid
        valid_platform_mask = working_df["platform"].isin(cls.VALID_PLATFORMS)

        # Rule C: posted_at must be valid (not null)
        valid_date_mask = working_df["posted_at"].notna()

        # Combine critical masks
        critical_mask = valid_id_mask & valid_platform_mask & valid_date_mask

        # Separate
        valid_df = working_df[critical_mask].copy()
        quarantine_df = working_df[~critical_mask].copy()

        # Repair minor warnings on valid rows in place
        if not valid_df.empty:
            # 1. Floor negative metrics to 0
            for col in [
                "views",
                "likes",
                "comments",
                "shares",
                "saves",
                "followers_gained",
            ]:
                valid_df[col] = valid_df[col].clip(lower=0)

            # 2. Clip retention rate to [0.0, 1.0]
            if "retention_rate" in valid_df.columns:
                valid_df["retention_rate"] = valid_df["retention_rate"].clip(0.0, 1.0)

            # 3. Cap future dates to current timestamp
            now_utc = pd.Timestamp.utcnow()
            valid_df["posted_at"] = valid_df["posted_at"].apply(
                lambda d: now_utc if d > now_utc else d
            )

        # Update stats
        result.records_passed = len(valid_df)
        result.records_failed = len(quarantine_df)
        result.is_valid = len(quarantine_df) == 0

        logger.info(
            f"Validation complete | total={len(df)} | passed={result.records_passed} | "
            f"failed/quarantined={result.records_failed}"
        )
        return valid_df, quarantine_df, result
