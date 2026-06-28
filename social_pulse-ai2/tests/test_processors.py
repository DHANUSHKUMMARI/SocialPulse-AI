"""
SocialPulse AI - Data Processors Unit Tests

Tests schema standardization, value range boundary checks, active quarantine
isolation, and derived analytics calculations.
"""

import pandas as pd

from backend.processors.schema_normalizer import SchemaNormalizer
from backend.processors.data_validator import DataValidator
from backend.processors.metric_calculator import MetricCalculator


class TestSchemaNormalizer:
    """Validates platform-specific vocabulary mappings and datetime extraction."""

    def test_normalize_standardizes_casing_and_names(self, sample_youtube_raw):
        """Verifies platform mapping and default column filling."""
        df_raw = pd.DataFrame(sample_youtube_raw)

        # Run normalizer
        df_norm = SchemaNormalizer.normalize(df_raw, "YT")

        assert (df_norm["platform"] == "youtube").all()
        assert "posting_hour" in df_norm.columns
        assert "posting_day_of_week" in df_norm.columns
        assert (df_norm["topic"] == "Career").all()

    def test_standardize_content_types(self):
        """Checks alignment of platform-specific types to vocabulary."""
        assert (
            SchemaNormalizer._standardize_content_type("youtube", "Shorts") == "short"
        )
        assert (
            SchemaNormalizer._standardize_content_type("youtube", "Upload") == "video"
        )
        assert (
            SchemaNormalizer._standardize_content_type("instagram", "REELS") == "reel"
        )
        assert (
            SchemaNormalizer._standardize_content_type("instagram", "Carousel_Album")
            == "carousel"
        )
        assert SchemaNormalizer._standardize_content_type("tiktok", "live") == "live"


class TestDataValidator:
    """Validates quality control rules, warning repairs, and quarantine router."""

    def test_valid_data_passes_cleanly(self, sample_posts_df):
        """Verifies that a correct schema-compliant dataset passes with no errors."""
        result = DataValidator.validate(sample_posts_df)
        assert result.is_valid is True
        assert len(result.errors) == 0

    def test_invalid_records_are_quarantined(self, sample_invalid_df):
        """Verifies that critical anomalies are separated into the quarantine log."""
        valid_df, quarantine_df, result = DataValidator.clean_and_quarantine(
            sample_invalid_df
        )

        # 3 critical rows: Null post_id, snapchat platform, Null posted_at
        assert len(quarantine_df) == 3
        assert len(valid_df) == len(sample_invalid_df) - 3
        assert result.is_valid is False
        assert result.records_failed == 3
        assert result.records_passed == len(sample_invalid_df) - 3

    def test_warning_corrections_in_place(self, sample_invalid_df):
        """Verifies minor warning-level boundary errors are corrected in place."""
        valid_df, quarantine_df, _ = DataValidator.clean_and_quarantine(
            sample_invalid_df
        )

        # Row 3 had negative views (-100) -> should be clipped to 0
        # Row 4 had negative likes (-10) -> should be clipped to 0
        # Row 5 had retention 1.5 -> should be clipped to 1.0
        # Row 6 had a future date -> should be capped to now

        # Locate indices in valid_df (which keeps original index)
        assert valid_df.loc[3, "views"] == 0
        assert valid_df.loc[4, "likes"] == 0
        assert valid_df.loc[5, "retention_rate"] == 1.0
        assert valid_df.loc[6, "posted_at"] <= pd.Timestamp.utcnow()


class TestMetricCalculator:
    """Validates derived analytics formulas, scoring weights, and BI metrics."""

    def test_engagement_rate_formula(self):
        """Verifies engagement rate percentage formula and zero views handling."""
        data = {
            "views": [1000, 0, 500],
            "likes": [50, 0, 10],
            "comments": [10, 0, 5],
            "shares": [15, 0, 5],
            "saves": [25, 0, 0],
        }
        df = pd.DataFrame(data)

        er = MetricCalculator.calculate_engagement_rate(df)

        # Row 0: (50+10+15+25) / 1000 * 100 = 10%
        assert er.iloc[0] == 10.0
        # Row 1: 0 views -> 0%
        assert er.iloc[1] == 0.0
        # Row 2: (10+5+5) / 500 * 100 = 4%
        assert er.iloc[2] == 4.0

    def test_viral_score_and_classification(self, sample_posts_df):
        """Verifies virality scoring and classification ranges."""
        df_enriched = MetricCalculator.add_all_metrics(sample_posts_df)

        assert "viral_score" in df_enriched.columns
        assert "engagement_rate" in df_enriched.columns
        assert "growth_efficiency_score" in df_enriched.columns

        # Verify scores are bounded between 0 and 100
        assert (df_enriched["viral_score"] >= 0.0).all()
        assert (df_enriched["viral_score"] <= 100.0).all()

        # Test classifier
        assert MetricCalculator.classify_viral_potential(20.0) == "Low Viral Potential"
        assert (
            MetricCalculator.classify_viral_potential(50.0) == "Medium Viral Potential"
        )
        assert MetricCalculator.classify_viral_potential(85.0) == "High Viral Potential"

    def test_topic_performance(self, sample_posts_df):
        """Verifies topic aggregation and ranking."""
        df_enriched = MetricCalculator.add_all_metrics(sample_posts_df)
        summary = MetricCalculator.get_topic_performance(df_enriched)

        assert not summary.empty
        assert "topic" in summary.columns
        assert "avg_engagement_rate" in summary.columns
        # Ordered descending by engagement rate
        assert (
            summary["avg_engagement_rate"].iloc[0]
            >= summary["avg_engagement_rate"].iloc[-1]
        )
