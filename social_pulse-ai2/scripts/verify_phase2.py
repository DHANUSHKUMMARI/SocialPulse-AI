import json
import sys
import pandas as pd
import numpy as np
from pathlib import Path

# Ensure the project root is on sys.path for module imports
sys.path.append(str(Path(__file__).resolve().parents[1]))
from datetime import datetime

from social_pulse_ai.services.synthetic_data_generator import SyntheticDataGenerator


def compute_stats(df: pd.DataFrame, metric_columns):
    stats = {}
    for col in metric_columns:
        if col in df.columns:
            series = df[col]
            # Convert numpy scalar types to native Python types for JSON compatibility
            stats[col] = {
                "mean": (
                    series.mean().item()
                    if hasattr(series.mean(), "item")
                    else series.mean()
                ),
                "median": (
                    series.median().item()
                    if hasattr(series.median(), "item")
                    else series.median()
                ),
                "min": (
                    series.min().item()
                    if hasattr(series.min(), "item")
                    else series.min()
                ),
                "max": (
                    series.max().item()
                    if hasattr(series.max(), "item")
                    else series.max()
                ),
                "std": (
                    series.std().item()
                    if hasattr(series.std(), "item")
                    else series.std()
                ),
            }
    return stats


def main():
    # Generate data
    generator = SyntheticDataGenerator(overwrite=True)
    generator.generate()
    generator.export_csv()

    # Paths to the exported CSVs
    data_dir = Path("data/raw")
    posts_path = data_dir / "posts.csv"
    comments_path = data_dir / "comments.csv"

    # Load data
    posts_df = pd.read_csv(posts_path)
    comments_df = pd.read_csv(comments_path)
    # Compute duplicate counts for posts and comments
    duplicate_posts = posts_df.duplicated(subset=["platform_post_id"]).sum()
    duplicate_comments = comments_df.duplicated(subset=["comment_id"]).sum()

    # Compute statistics
    metric_cols = [
        "views",
        "likes",
        "comments",
        "shares",
        "saves",
        "watch_time_minutes",
        "retention_rate",
        "followers_gained",
        "engagement_rate",
        "viral_score",
        "like_ratio",
        "comment_ratio",
        "share_ratio",
        "save_ratio",
        "follower_conversion_rate",
    ]
    posts_stats = compute_stats(posts_df, metric_cols)

    verification_report = {
        "timestamp": datetime.utcnow().isoformat(),
        "dataset_version": "v0.2.0",
        "row_counts": {"posts": len(posts_df), "comments": len(comments_df)},
        "engineered_metric_statistics": posts_stats,
        "missing_value_summary": posts_df.isnull().sum().to_dict(),
        "duplicate_posts": duplicate_posts,
        "duplicate_comments": duplicate_comments,
    }

    # Ensure report directory exists
    report_dir = Path("reports/verification")
    report_dir.mkdir(parents=True, exist_ok=True)
    report_path = report_dir / "phase2_verification.json"
    with report_path.open("w", encoding="utf-8") as f:
        # Convert possible numpy scalar types to native Python types for JSON serialization
        # Row counts may be numpy integers
        verification_report["row_counts"] = {
            k: int(v) for k, v in verification_report["row_counts"].items()
        }
        # Missing value summary values may be numpy int64
        verification_report["missing_value_summary"] = {
            k: int(v) for k, v in verification_report["missing_value_summary"].items()
        }
        # Duplicate counts may be numpy int64
        verification_report["duplicate_posts"] = (
            int(verification_report["duplicate_posts"])
            if isinstance(verification_report["duplicate_posts"], (int, np.integer))
            else verification_report["duplicate_posts"]
        )
        verification_report["duplicate_comments"] = (
            int(verification_report["duplicate_comments"])
            if isinstance(verification_report["duplicate_comments"], (int, np.integer))
            else verification_report["duplicate_comments"]
        )
        json.dump(verification_report, f, indent=2)
    print(f"Verification report written to {report_path}")


if __name__ == "__main__":
    main()
