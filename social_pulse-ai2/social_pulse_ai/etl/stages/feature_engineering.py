import pandas as pd
import numpy as np

from ..base import ETLStage
from ..context import PipelineContext
from ..stage_result import StageResult


class FeatureEngineeringStage(ETLStage):
    """Enterprise‑grade Feature Engineering (Gold) stage.

    This stage creates a rich set of derived analytics and ML features without
    mutating the original columns. Features are grouped into logical helper
    methods for maintainability and testability.
    """

    name = "FeatureEngineeringStage"

    def __init__(self):
        # No configurable parameters for now.
        pass

    # ---------------------------------------------------------------------
    # Helper groups – each returns a transformed DataFrame
    # ---------------------------------------------------------------------
    def _generate_engagement_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Basic engagement metrics and ratios."""
        df = df.copy()
        # avoid division by zero – replace 0 views with NaN then compute
        views = df["views"].replace({0: np.nan})
        df["engagement_rate"] = (df["likes"] + df["comments"] + df["shares"]) / views
        df["like_ratio"] = df["likes"] / views
        df["comment_ratio"] = df["comments"] / views
        df["share_ratio"] = df["shares"] / views
        df["save_ratio"] = df["saves"] / views
        # follower conversion rate – add 1 to avoid division by zero
        df["follower_conversion_rate"] = df["followers_gained"] / (df["views"] + 1)
        return df

    def _generate_time_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Temporal features derived from ``posted_at``."""
        df = df.copy()
        if "posted_at" in df.columns:
            df["posted_at"] = pd.to_datetime(df["posted_at"], utc=True, errors="coerce")
            dt = df["posted_at"].dt
            df["post_hour"] = dt.hour
            df["post_day"] = dt.day
            df["post_dayofweek"] = dt.dayofweek
            df["post_month"] = dt.month
            df["post_quarter"] = dt.quarter
            df["is_weekend"] = df["post_dayofweek"].isin([5, 6]).astype(int)
        return df

    def _generate_content_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Features based on the post content and hashtags."""
        df = df.copy()
        # word count and average word length
        if "content" in df.columns:
            content_series = df["content"].fillna("")
            df["word_count"] = content_series.str.split().apply(len)

            # average word length (excluding punctuation)
            def _avg_len(text: str):
                words = text.split()
                if not words:
                    return 0.0
                return sum(len(w) for w in words) / len(words)

            df["average_word_length"] = content_series.apply(_avg_len)
            df["caption_length"] = content_series.str.len()
        # hashtag statistics – normalized as pipe‑separated string
        if "hashtags" in df.columns:

            def _hash_stats(val):
                if pd.isna(val) or not isinstance(val, str) or not val:
                    return 0, 0
                tags = [t for t in val.split("|") if t]
                return len(tags), len(set(tags))

            df[["hashtag_count", "unique_hashtag_count"]] = (
                df["hashtags"].apply(_hash_stats).apply(pd.Series)
            )
        return df

    def _generate_platform_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Binary flags for platform‑specific content types."""
        df = df.copy()
        if "content_type" in df.columns:
            ct = df["content_type"].str.lower()
            df["is_short_form"] = ct.isin(["short", "reel"]).astype(int)
            df["is_video"] = (ct == "video").astype(int)
            df["is_image"] = (ct == "image").astype(int)
            df["is_carousel"] = (ct == "carousel").astype(int)
        return df

    def _generate_popularity_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Log‑scaled popularity metrics to reduce skew."""
        df = df.copy()
        for col in ["views", "likes", "comments", "shares", "saves"]:
            if col in df.columns:
                df[f"log1p_{col}"] = np.log1p(df[col].astype(float))
        return df

    def _generate_ranking_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Platform‑specific percentile ranks for key metrics."""
        df = df.copy()
        if "platform" in df.columns:
            if "engagement_rate" in df.columns:
                df["engagement_rate_percentile"] = df.groupby("platform")[
                    "engagement_rate"
                ].rank(pct=True)
            if "views" in df.columns:
                df["views_percentile"] = df.groupby("platform")["views"].rank(pct=True)
        return df

    def _generate_composite_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Higher‑level scores combining existing metrics."""
        df = df.copy()
        if {"engagement_rate", "retention_rate"}.issubset(df.columns):
            df["audience_interaction_score"] = (
                df["engagement_rate"] * df["retention_rate"] * 100
            )
        if {"follower_conversion_rate", "engagement_rate"}.issubset(df.columns):
            df["creator_growth_score"] = (
                df["follower_conversion_rate"] * df["engagement_rate"] * 100
            )
        if {"engagement_rate", "retention_rate", "save_ratio"}.issubset(df.columns):
            df["content_quality_score"] = (
                0.4 * df["engagement_rate"]
                + 0.3 * df["retention_rate"]
                + 0.3 * df["save_ratio"]
            ) * 100
        return df

    def _generate_virality_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Features that capture speed of interaction over time."""
        df = df.copy()
        if "posted_at" in df.columns:
            now = pd.Timestamp.utcnow()
            hours_since = (now - df["posted_at"]).dt.total_seconds() / 3600
            # protect against zero/negative hours
            hours_since = hours_since.replace(0, np.nan)
            if "engagement_rate" in df.columns:
                df["engagement_per_hour"] = df["engagement_rate"] / hours_since
            if "likes" in df.columns:
                df["likes_per_hour"] = df["likes"] / hours_since
            if "views" in df.columns:
                df["views_per_hour"] = df["views"] / hours_since
        return df

    def _generate_interaction_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Ratios between interaction counters."""
        df = df.copy()

        # avoid division by zero by replacing 0 with NaN where appropriate
        def _safe_div(num, denom):
            return np.where(denom == 0, np.nan, num / denom)

        if {"comments", "likes"}.issubset(df.columns):
            df["comment_like_ratio"] = _safe_div(
                df["comments"].astype(float), df["likes"].astype(float)
            )
        if {"shares", "likes"}.issubset(df.columns):
            df["share_like_ratio"] = _safe_div(
                df["shares"].astype(float), df["likes"].astype(float)
            )
        if {"saves", "likes"}.issubset(df.columns):
            df["save_like_ratio"] = _safe_div(
                df["saves"].astype(float), df["likes"].astype(float)
            )
        if {"shares", "comments"}.issubset(df.columns):
            df["share_comment_ratio"] = _safe_div(
                df["shares"].astype(float), df["comments"].astype(float)
            )
        return df

    def _finalize_dtype(self, df: pd.DataFrame) -> pd.DataFrame:
        """Cast all newly created float columns to nullable Float64."""
        for col in df.columns:
            if df[col].dtype == "float64":
                df[col] = df[col].astype("Float64")
        return df

    def _build_stage_result(
        self, df: pd.DataFrame, context: PipelineContext, exec_time: float
    ) -> StageResult:
        """Create the StageResult with detailed metadata.

        ``feature_metrics`` records counts of each feature group for auditing.
        """
        # Determine which columns were added compared to the input dataframe
        added_cols = [c for c in df.columns if c not in context.dataframe.columns]
        # Simple counters per group – we know which helpers added which prefixes
        feature_metrics = {
            "generated_features": len(added_cols),
            "engagement_features": len(
                [
                    c
                    for c in added_cols
                    if c
                    in {
                        "engagement_rate",
                        "like_ratio",
                        "comment_ratio",
                        "share_ratio",
                        "save_ratio",
                        "follower_conversion_rate",
                    }
                ]
            ),
            "time_features": len(
                [c for c in added_cols if c.startswith("post_") or c == "is_weekend"]
            ),
            "content_features": len(
                [
                    c
                    for c in added_cols
                    if c
                    in {
                        "word_count",
                        "average_word_length",
                        "caption_length",
                        "hashtag_count",
                        "unique_hashtag_count",
                    }
                ]
            ),
            "platform_features": len([c for c in added_cols if c.startswith("is_")]),
            "popularity_features": len(
                [c for c in added_cols if c.startswith("log1p_")]
            ),
            "ranking_features": len(
                [c for c in added_cols if c.endswith("_percentile")]
            ),
            "composite_features": len(
                [
                    c
                    for c in added_cols
                    if c
                    in {
                        "audience_interaction_score",
                        "creator_growth_score",
                        "content_quality_score",
                    }
                ]
            ),
            "virality_features": len(
                [
                    c
                    for c in added_cols
                    if c in {"engagement_per_hour", "likes_per_hour", "views_per_hour"}
                ]
            ),
            "interaction_features": len(
                [
                    c
                    for c in added_cols
                    if c.endswith("_ratio")
                    and c
                    not in {"like_ratio", "comment_ratio", "share_ratio", "save_ratio"}
                ]
            ),
        }
        result = StageResult(
            dataframe=df,
            rows_in=len(context.dataframe),
            rows_out=len(df),
            rows_removed=0,
            warnings=[],
            errors=[],
            execution_time=exec_time,
            status="completed",
            metadata={
                "derived_features": added_cols,
                "feature_metrics": feature_metrics,
            },
        )
        return result

    # ---------------------------------------------------------------------
    # ETLStage interface implementation
    # ---------------------------------------------------------------------
    def run(self, context: PipelineContext) -> PipelineContext:
        start = pd.Timestamp.now()
        context.set_stage(self.name)

        df_original = context.dataframe.copy()
        context.metadata["before_feature_engineering"] = df_original.copy()

        # Sequential feature generation – each helper returns a new DataFrame
        df = self._generate_engagement_features(df_original)
        df = self._generate_time_features(df)
        df = self._generate_content_features(df)
        df = self._generate_platform_features(df)
        df = self._generate_popularity_features(df)
        df = self._generate_ranking_features(df)
        df = self._generate_composite_features(df)
        df = self._generate_virality_features(df)
        df = self._generate_interaction_features(df)
        df = self._finalize_dtype(df)

        exec_time = (pd.Timestamp.now() - start).total_seconds()
        result = self._build_stage_result(df, context, exec_time)

        context.metadata["feature_engineering"] = result
        context.dataframe = df
        context.logger.info(
            "FeatureEngineeringStage completed",
            extra={
                "stage": self.name,
                "rows_in": len(df_original),
                "rows_out": len(df),
                "execution_time_s": round(exec_time, 2),
                "generated_features": result.metadata["feature_metrics"],
            },
        )
        return context
