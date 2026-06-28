"""
SocialPulse AI - Metric Calculator

Computes all derived KPIs, scoring metrics, and business intelligence indicators.

Business Purpose:
    Transforms raw counts (likes, views) into actionable business metrics.
    The Viral Score formula is the core IP of SocialPulse AI — it weights
    engagement signals by their business impact on creator growth.
"""

import logging
import pandas as pd
import numpy as np

logger = logging.getLogger(__name__)


class MetricCalculator:
    """Calculates engagement rates, viral scores, ROI metrics, and aggregates performance."""

    @staticmethod
    def calculate_engagement_rate(df: pd.DataFrame) -> pd.Series:
        """Computes Engagement Rate as a percentage of views.

        Formula:
            (likes + comments + shares + saves) / views * 100

        Args:
            df: DataFrame containing views, likes, comments, shares, saves.

        Returns:
            pd.Series: Calculated engagement rates.
        """
        # Ensure columns exist, default to 0 if missing
        views = df["views"] if "views" in df.columns else pd.Series(0, index=df.index)
        likes = df["likes"] if "likes" in df.columns else pd.Series(0, index=df.index)
        comments = (
            df["comments"] if "comments" in df.columns else pd.Series(0, index=df.index)
        )
        shares = (
            df["shares"] if "shares" in df.columns else pd.Series(0, index=df.index)
        )
        saves = df["saves"] if "saves" in df.columns else pd.Series(0, index=df.index)

        total_interactions = likes + comments + shares + saves

        # Handle zero views to avoid DivisionByZero
        er = np.where(views > 0, (total_interactions / views) * 100.0, 0.0)
        return pd.Series(er, index=df.index, dtype=float)

    @staticmethod
    def calculate_viral_score(df: pd.DataFrame) -> pd.Series:
        """Computes the SocialPulse AI Virality Score (0-100).

        Formula:
            0.35 * norm_shares + 0.25 * norm_saves + 0.15 * norm_comments + 0.15 * retention_rate + 0.10 * norm_likes

        Where norm_X represents min-max normalized metrics (relative to their platform).

        Args:
            df: Input DataFrame containing metrics.

        Returns:
            pd.Series: Viral scores.
        """
        if df.empty:
            return pd.Series([], dtype=float)

        # Standardize columns
        shares = df["shares"].fillna(0).astype(float)
        saves = df["saves"].fillna(0).astype(float)
        comments = df["comments"].fillna(0).astype(float)
        likes = df["likes"].fillna(0).astype(float)
        retention = df["retention_rate"].fillna(0).astype(float)

        # Helper function for min-max normalization grouped by platform
        def normalize_by_platform(series, platforms):
            normalized = pd.Series(0.0, index=series.index)
            for platform in platforms.unique():
                mask = platforms == platform
                p_sub = series[mask]
                p_min = p_sub.min()
                p_max = p_sub.max()

                if p_max > p_min:
                    normalized[mask] = (p_sub - p_min) / (p_max - p_min)
                else:
                    normalized[mask] = 0.0
            return normalized

        platforms = (
            df["platform"]
            if "platform" in df.columns
            else pd.Series("youtube", index=df.index)
        )

        # Normalize raw interaction metrics by platform to ensure fairness across platforms
        norm_shares = normalize_by_platform(shares, platforms)
        norm_saves = normalize_by_platform(saves, platforms)
        norm_comments = normalize_by_platform(comments, platforms)
        norm_likes = normalize_by_platform(likes, platforms)

        # Apply weights
        # Weight distribution: Shares (35%), Saves (25%), Comments (15%), Retention (15%), Likes (10%)
        raw_score = (
            0.35 * norm_shares
            + 0.25 * norm_saves
            + 0.15 * norm_comments
            + 0.15 * retention
            + 0.10 * norm_likes
        )

        # Map to 0-100 scale
        viral_score = raw_score * 100.0
        return pd.Series(viral_score, index=df.index, dtype=float).round(2)

    @staticmethod
    def classify_viral_potential(score: float) -> str:
        """Classify a viral score into bucket labels.

        Args:
            score: A value between 0.0 and 100.0.

        Returns:
            str: 'Low Viral Potential', 'Medium Viral Potential', or 'High Viral Potential'.
        """
        if score < 35.0:
            return "Low Viral Potential"
        elif score < 70.0:
            return "Medium Viral Potential"
        else:
            return "High Viral Potential"

    @staticmethod
    def calculate_roi_metrics(df: pd.DataFrame) -> pd.DataFrame:
        """Calculates Business Intelligence growth efficiency indicators.

        Adds:
            - growth_efficiency_score: followers gained per 1000 views

        Args:
            df: Input DataFrame.

        Returns:
            pd.DataFrame: Enriched DataFrame.
        """
        df_out = df.copy()
        views = df_out["views"].fillna(0).astype(float)
        followers = df_out["followers_gained"].fillna(0).astype(float)

        # Growth Efficiency: Followers Gained per 1,000 Views
        df_out["growth_efficiency_score"] = np.where(
            views > 0, (followers / views) * 1000.0, 0.0
        )
        return df_out

    @classmethod
    def add_all_metrics(cls, df: pd.DataFrame) -> pd.DataFrame:
        """Master runner that applies all calculators to enrich the DataFrame.

        Args:
            df: Input normalized DataFrame.

        Returns:
            pd.DataFrame: Enriched DataFrame with engagement_rate, viral_score, and BI metrics.
        """
        if df.empty:
            return df

        df_enriched = df.copy()

        # 1. Compute engagement rate
        df_enriched["engagement_rate"] = cls.calculate_engagement_rate(df_enriched)

        # 2. Compute virality score
        df_enriched["viral_score"] = cls.calculate_viral_score(df_enriched)

        # 3. Add ROI indicators (growth efficiency)
        df_enriched = cls.calculate_roi_metrics(df_enriched)

        logger.info(f"Derived analytics calculated for {len(df_enriched)} records.")
        return df_enriched

    @staticmethod
    def get_topic_performance(df: pd.DataFrame) -> pd.DataFrame:
        """Ranks topics by median engagement and virality.

        Args:
            df: Enriched performance DataFrame.

        Returns:
            pd.DataFrame: Ranked topic summary DataFrame.
        """
        if df.empty:
            return pd.DataFrame()

        summary = (
            df.groupby("topic")
            .agg(
                total_posts=("post_id", "count"),
                total_views=("views", "sum"),
                avg_views=("views", "mean"),
                avg_engagement_rate=("engagement_rate", "mean"),
                avg_viral_score=("viral_score", "mean"),
                followers_gained=("followers_gained", "sum"),
            )
            .reset_index()
        )

        return summary.sort_values(by="avg_engagement_rate", ascending=False)

    @staticmethod
    def get_time_performance(df: pd.DataFrame) -> pd.DataFrame:
        """Aggregates engagement by hour and day of week to locate peak slots.

        Args:
            df: Enriched performance DataFrame.

        Returns:
            pd.DataFrame: Pivot table of day of week vs hour with mean engagement rate.
        """
        if df.empty:
            return pd.DataFrame()

        pivot = df.pivot_table(
            values="engagement_rate",
            index="posting_day_of_week",
            columns="posting_hour",
            aggfunc="mean",
        ).fillna(0.0)

        # Order days of week logically
        day_order = [
            "Monday",
            "Tuesday",
            "Wednesday",
            "Thursday",
            "Friday",
            "Saturday",
            "Sunday",
        ]
        existing_days = [day for day in day_order if day in pivot.index]
        if existing_days:
            pivot = pivot.reindex(existing_days)

        return pivot
