"""
SocialPulse AI - Synthetic Data Generator

Generates realistic social media performance data for all three platforms.
Data is statistically grounded with realistic distributions and correlations.

Business Purpose:
    Enables full development and testing of all SocialPulse AI modules
    (A/B testing, ML prediction, forecasting, dashboarding, NLP)
    without requiring real API credentials. Data includes realistic
    patterns (posting time effects, topic virality differences, platform
    benchmarks, growth over time) that make ML models trained on it
    transferable to real-world creator data.
"""

import uuid
import logging
from datetime import datetime, timedelta
from pathlib import Path
import numpy as np
import pandas as pd
from tqdm import tqdm

from backend.config import settings

logger = logging.getLogger(__name__)


class SyntheticDataGenerator:
    """Generates 18,000 highly realistic social media posts with business-grounded engagement patterns."""

    TOPICS = [
        "Mental Health",
        "Career",
        "Relationships",
        "Fitness",
        "Productivity",
        "Finance",
        "Education",
        "Technology",
    ]

    # Engagement multipliers by topic (Mental Health & Relationships are highly shareable/relatable)
    TOPIC_ENGAGEMENT_MULTIPLIERS = {
        "Mental Health": 1.45,
        "Relationships": 1.38,
        "Finance": 1.25,
        "Career": 1.20,
        "Productivity": 1.15,
        "Fitness": 1.10,
        "Education": 1.05,
        "Technology": 0.95,
    }

    # Engagement multipliers by posting hour (peak times represent commute, lunch, and evening relaxation)
    HOUR_ENGAGEMENT_MULTIPLIERS = {
        0: 0.60,
        1: 0.55,
        2: 0.50,
        3: 0.45,
        4: 0.48,
        5: 0.55,
        6: 0.70,
        7: 0.90,
        8: 1.10,
        9: 1.00,
        10: 1.00,
        11: 1.00,
        12: 1.20,
        13: 1.00,
        14: 0.95,
        15: 0.90,
        16: 0.92,
        17: 1.05,
        18: 1.25,
        19: 1.35,
        20: 1.30,
        21: 1.15,
        22: 1.05,
        23: 0.90,
    }

    # Realistic topic hashtags for content indexing
    TOPIC_HASHTAGS = {
        "Mental Health": [
            "mentalhealth",
            "selfcare",
            "mindfulness",
            "anxiety",
            "healing",
            "wellness",
            "mentalhealthmatters",
        ],
        "Career": [
            "career",
            "careertips",
            "jobsearch",
            "linkedin",
            "productivity",
            "hustle",
            "success",
            "worklife",
        ],
        "Relationships": [
            "relationships",
            "dating",
            "love",
            "couplegoals",
            "boundaries",
            "communication",
            "growth",
        ],
        "Fitness": [
            "fitness",
            "gym",
            "workout",
            "fitnessmotivation",
            "health",
            "nutrition",
            "bodybuilding",
        ],
        "Productivity": [
            "productivity",
            "timemanagement",
            "habits",
            "morningroutine",
            "focus",
            "goalsetting",
            "discipline",
        ],
        "Finance": [
            "finance",
            "investing",
            "personalfinance",
            "stocks",
            "financialfreedom",
            "budgeting",
            "wealth",
        ],
        "Education": [
            "education",
            "learning",
            "studywithme",
            "knowledge",
            "student",
            "studytips",
            "academics",
        ],
        "Technology": [
            "technology",
            "tech",
            "AI",
            "coding",
            "programming",
            "startup",
            "innovation",
            "machinelearning",
        ],
    }

    # Templates to generate realistic captions per topic
    CAPTION_TEMPLATES = {
        "Mental Health": [
            "Your daily reminder that it is okay to not be okay. Let's talk about boundaries.",
            "Normalize taking mental health days. Here is how I manage overwhelm.",
            "Protecting your peace is not selfish, it is necessary. Here are 3 habits that helped me.",
            "Struggling with anxiety? You are not alone. Let's normalize these conversations.",
            "How to practice active mindfulness when your mind is racing.",
        ],
        "Career": [
            "3 interview mistakes that are costing you the job (and how to fix them).",
            "How I negotiated my salary up by 25% using this simple scripts.",
            "The truth about corporate life that nobody tells you. Watch to the end.",
            "Your resume is probably failing the ATS screening. Here is the ultimate fix.",
            "Why changing jobs every 2 years is the best career accelerator.",
        ],
        "Relationships": [
            "Are you in a relationship or just comfortable? Here are 4 green flags to look for.",
            "How to set boundaries with people you love without causing a huge argument.",
            "The secret to healthy communication that changed my relationship completely.",
            "Why chemistry is overrated and compatibility is what actually matters long term.",
            "Are you people-pleasing in your friendships? Read this twice.",
        ],
        "Fitness": [
            "Stop doing hours of cardio. Do this 30-minute strength routine instead.",
            "What I eat in a day to build lean muscle and maintain energy (high protein).",
            "This is your sign to start lifting weights. Don't be intimidated by the gym.",
            "How to stay consistent with your workouts even when motivation is zero.",
            "3 nutrition myths that are keeping you from losing body fat.",
        ],
        "Productivity": [
            "How to plan your week in 15 minutes to save 10+ hours of wasted time.",
            "My 5 AM morning routine that doubled my output as a creator.",
            "Ditch your to-do list. Try time-blocking instead (step-by-step guide).",
            "How to beat procrastination using the 5-second rule.",
            "3 books that will completely rewire how you think about focus and discipline.",
        ],
        "Finance": [
            "How to invest your first $1,000 (even if you know nothing about the stock market).",
            "5 things I stopped buying to save $500 every single month.",
            "The difference between assets and liabilities explained in 60 seconds.",
            "Why keeping all your savings in a traditional bank is costing you money.",
            "How to build a passive income stream using index funds (compound interest).",
        ],
        "Education": [
            "How to study for exams in half the time using active recall.",
            "3 free websites that will teach you skills worth six figures.",
            "The Feynman Technique: How to learn any complex topic in 10 minutes.",
            "Why memorizing is the worst way to learn. Do this instead.",
            "My favorite note-taking method for retaining 90% of what I read.",
        ],
        "Technology": [
            "AI is not going to take your job, but someone using AI will. Here is why.",
            "3 coding projects that will get you hired as a software engineer in 2026.",
            "The tech stack I would choose if I had to rebuild my startup from scratch today.",
            "How large language models actually work (no complex math, just intuition).",
            "Is Python still worth learning? Here is my honest advice.",
        ],
    }

    def __init__(self, seed: int = 42) -> None:
        self.seed = seed
        np.random.seed(seed)

        # Ensure synthetic output path exists
        self.output_dir = settings.app.data_dir / "synthetic"
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def generate_posts(self, count_per_platform: int = 6000) -> pd.DataFrame:
        """Generates the full corpus of synthetic posts.

        Args:
            count_per_platform: Number of posts to generate per platform.

        Returns:
            pd.DataFrame: Completed, normalized posts DataFrame.
        """
        logger.info(
            f"Generating synthetic posts corpus ({count_per_platform * 3} total records)..."
        )

        all_posts = []
        platforms = [
            ("youtube", ["video", "short"], [0.6, 0.4]),
            ("instagram", ["reel", "image", "carousel"], [0.5, 0.3, 0.2]),
            ("tiktok", ["video"], [1.0]),
        ]

        for platform, formats, format_weights in platforms:
            logger.info(f"Generating data for platform: {platform}...")

            # Pre-generate values in bulk for speed
            topics = np.random.choice(self.TOPICS, size=count_per_platform)
            content_types = np.random.choice(
                formats, size=count_per_platform, p=format_weights
            )

            # Days ago: exponential-like distribution focusing heavily on recent months
            # Max 730 days (2 years)
            days_ago = np.random.exponential(scale=180, size=count_per_platform)
            days_ago = np.clip(days_ago, 0, 730).astype(int)

            posting_hours = np.random.choice(
                list(self.HOUR_ENGAGEMENT_MULTIPLIERS.keys()), size=count_per_platform
            )

            # 3% viral post indicators
            is_viral = np.random.binomial(n=1, p=0.03, size=count_per_platform)

            for idx in tqdm(range(count_per_platform)):
                topic = topics[idx]
                content_type = content_types[idx]
                d_ago = int(days_ago[idx])
                hour = int(posting_hours[idx])
                viral = bool(is_viral[idx])

                # Base views using lognormal distribution
                if platform == "youtube":
                    mean_val = 10.2 if content_type == "short" else 9.0
                    sigma_val = 1.6 if content_type == "short" else 1.8
                elif platform == "instagram":
                    mean_val = 9.4 if content_type == "reel" else 8.2
                    sigma_val = 1.4 if content_type == "reel" else 1.1
                else:  # tiktok
                    mean_val = 10.6
                    sigma_val = 1.9

                views = int(np.random.lognormal(mean=mean_val, sigma=sigma_val))

                # Apply topic multipliers
                views = int(views * self.TOPIC_ENGAGEMENT_MULTIPLIERS[topic])

                # Apply posting time multipliers
                views = int(views * self.HOUR_ENGAGEMENT_MULTIPLIERS[hour])

                # Apply temporal trend (growth over time)
                # Older posts (large days_ago) get up to 40% fewer views, recent ones get a slight bump
                time_multiplier = 1.0 - (d_ago / 730.0) * 0.4
                views = int(views * time_multiplier)

                # Apply virality effect (massive views boost)
                if viral:
                    views = int(views * np.random.uniform(15.0, 60.0))

                views = max(10, views)  # Minimum 10 views

                # Generate engagements relative to views, adding noise
                if platform == "youtube":
                    # YouTube engagement
                    like_ratio = np.random.uniform(0.015, 0.06)
                    comment_ratio = np.random.uniform(0.003, 0.015)
                    share_ratio = np.random.uniform(0.001, 0.008)
                    save_ratio = 0.0

                    if viral:
                        like_ratio *= np.random.uniform(1.2, 1.8)
                        comment_ratio *= np.random.uniform(1.5, 2.5)

                    likes = int(views * like_ratio)
                    comments = int(views * comment_ratio)
                    shares = int(views * share_ratio)
                    saves = 0

                    # Watch time and retention
                    if content_type == "short":
                        retention = np.random.uniform(0.60, 0.95)
                        watch_time = float(np.random.uniform(0.15, 0.60) * retention)
                    else:
                        retention = np.random.uniform(0.30, 0.60)
                        watch_time = float(np.random.uniform(4.0, 15.0) * retention)

                    followers = int(views * np.random.uniform(0.0005, 0.004))

                elif platform == "instagram":
                    # Instagram engagement (heavy on saves/shares)
                    like_ratio = np.random.uniform(0.02, 0.08)
                    comment_ratio = np.random.uniform(0.002, 0.01)

                    if content_type == "reel":
                        share_ratio = np.random.uniform(0.01, 0.06)
                        save_ratio = np.random.uniform(0.02, 0.09)
                        retention = np.random.uniform(0.40, 0.85)
                        watch_time = float(np.random.uniform(0.1, 0.4) * retention)
                    elif content_type == "carousel":
                        share_ratio = np.random.uniform(0.002, 0.02)
                        save_ratio = np.random.uniform(0.04, 0.13)  # Highest saves
                        retention = 0.0
                        watch_time = 0.0
                    else:  # image
                        share_ratio = np.random.uniform(0.001, 0.015)
                        save_ratio = np.random.uniform(0.005, 0.04)
                        retention = 0.0
                        watch_time = 0.0

                    if viral:
                        share_ratio *= np.random.uniform(1.5, 3.0)
                        save_ratio *= np.random.uniform(1.3, 2.2)

                    likes = int(views * like_ratio)
                    comments = int(views * comment_ratio)
                    shares = int(views * share_ratio)
                    saves = int(views * save_ratio)
                    followers = int(views * np.random.uniform(0.0002, 0.003))

                else:  # tiktok
                    # TikTok engagement (high likes & shares, high retention)
                    like_ratio = np.random.uniform(0.04, 0.12)
                    comment_ratio = np.random.uniform(0.003, 0.015)
                    share_ratio = np.random.uniform(0.01, 0.07)  # Extremely shared
                    save_ratio = np.random.uniform(0.02, 0.09)

                    retention = np.random.uniform(0.65, 0.98)
                    watch_time = float(np.random.uniform(0.12, 0.50) * retention)

                    if viral:
                        share_ratio *= np.random.uniform(1.8, 3.5)
                        like_ratio *= np.random.uniform(1.2, 1.6)

                    likes = int(views * like_ratio)
                    comments = int(views * comment_ratio)
                    shares = int(views * share_ratio)
                    saves = int(views * save_ratio)
                    followers = int(views * np.random.uniform(0.0008, 0.005))

                # Safeguard minimums
                likes = max(0, likes)
                comments = max(0, comments)
                shares = max(0, shares)
                saves = max(0, saves)
                followers = max(0, followers)

                # Date calculations
                posted_at = datetime.utcnow() - timedelta(
                    days=d_ago,
                    hours=np.random.randint(0, 24),
                    minutes=np.random.randint(0, 60),
                )
                posted_hour = posted_at.hour
                posted_day = posted_at.strftime("%A")

                # Generate matching text
                post_id = f"{platform[:2].upper()}_{uuid.uuid4().hex[:12]}"
                caption_template = np.random.choice(self.CAPTION_TEMPLATES[topic])
                title = f"{caption_template} ({idx})"
                url = f"https://{platform}.com/posts/{post_id[3:]}"

                # Hashtag string
                selected_tags = np.random.choice(
                    self.TOPIC_HASHTAGS[topic],
                    size=np.random.randint(2, 5),
                    replace=False,
                )
                hashtags_str = ",".join([f"#{t}" for t in selected_tags])

                all_posts.append(
                    {
                        "post_id": post_id,
                        "platform": platform,
                        "topic": topic,
                        "content_type": content_type,
                        "posted_at": posted_at,
                        "title": title,
                        "url": url,
                        "hashtags": hashtags_str,
                        "caption_length": len(title),
                        "posting_hour": posted_hour,
                        "posting_day_of_week": posted_day,
                        "views": views,
                        "likes": likes,
                        "comments": comments,
                        "shares": shares,
                        "saves": saves,
                        "watch_time_minutes": round(watch_time, 2),
                        "retention_rate": round(retention, 4),
                        "followers_gained": followers,
                        "engagement_rate": 0.0,  # Computed in downstream
                        "viral_score": 0.0,  # Computed in downstream
                        "snapshot_date": datetime.utcnow().date(),
                    }
                )

        df = pd.DataFrame(all_posts)
        return df

    def save(self, df: pd.DataFrame) -> tuple[Path, Path]:
        """Save post DataFrame as CSV and high-performance Parquet.

        Args:
            df: Generated posts DataFrame.

        Returns:
            tuple[Path, Path]: Saved paths (csv_path, parquet_path).
        """
        csv_path = self.output_dir / "posts.csv"
        parquet_path = self.output_dir / "posts.parquet"

        df.to_csv(csv_path, index=False)
        df.to_parquet(parquet_path, index=False, engine="pyarrow")

        logger.info(f"Saved synthetic posts corpus to {csv_path} and {parquet_path}")
        return csv_path, parquet_path

    def print_summary(self, df: pd.DataFrame) -> None:
        """Print clean aggregate statistics summarizing the generated corpus."""
        print("\n" + "=" * 60)
        print("SYNTHETIC POST CORPUS SUMMARY STATS:")
        print(f"Total Posts Generated: {len(df)}")
        print(f"File Size: {df.memory_usage(deep=True).sum() / (1024*1024):.2f} MB")
        print("\nBreakdown by Platform:")
        print(df["platform"].value_counts())
        print("\nBreakdown by Topic:")
        print(df["topic"].value_counts())
        print("\nAggregated Metrics by Platform (Medians):")
        print(
            df.groupby("platform")[["views", "likes", "comments", "shares", "saves"]]
            .median()
            .round()
        )
        print("=" * 60)
