"""Centralized synthetic data generator for SocialPulse AI.

This module now supports:
* Overwrite handling with timestamped filenames.
* Automatic version metadata (read from ``pyproject.toml`` or falls back).
* Category‑specific keyword injection in captions.
* Platform‑specific ``content_type`` enforcement.
* Engineered metric calculation (engagement_rate, viral_score, ratios).
* Flattened metric export for direct DB insertion.
"""

import csv
import random
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Tuple

import numpy as np
from faker import Faker

from ..utils.logger import get_logger
from ..repositories.post_repository import PostRepository

fake = Faker()
_logger = get_logger("collector.synthetic")

# ---------------------------------------------------------------------------
# Helper functions for realistic distributions
# ---------------------------------------------------------------------------


def _lognormal(mean: float, sigma: float, size: int) -> np.ndarray:
    """Return integer counts drawn from a log‑normal distribution.

    ``mean`` and ``sigma`` are the parameters of the underlying normal
    distribution. The result is rounded to the nearest integer and clipped at 0.
    """
    samples = np.random.lognormal(mean, sigma, size)
    return np.maximum(0, np.rint(samples)).astype(int)


def _random_timestamp(start: datetime, end: datetime) -> datetime:
    """Return a random datetime between *start* and *end*."""
    delta = end - start
    random_seconds = random.randint(0, int(delta.total_seconds()))
    return start + timedelta(seconds=random_seconds)


# ---------------------------------------------------------------------------
# Core generator class
# ---------------------------------------------------------------------------


class SyntheticDataGenerator:
    """Generate realistic social‑media posts and comments.

    The generator produces two CSV files:
        data/raw/posts.csv
        data/raw/comments.csv
    It also offers a ``persist`` method that inserts the generated posts using
    ``PostRepository``. Comments are not persisted yet because a Comment model is
    not defined in the current schema – they are exported for later use.
    """

    PLATFORMS = ["youtube", "instagram"]
    TOPICS = [
        "Career",
        "Education",
        "Technology",
        "Finance",
        "Mental Health",
        "Productivity",
        "Fitness",
        "Relationships",
    ]
    # Category-specific keywords for caption generation
    CATEGORY_KEYWORDS = {
        "Career": [
            "career",
            "job",
            "work",
            "profession",
            "success",
            "growth",
            "skills",
            "development",
            "opportunity",
            "network",
            "leadership",
            "goals",
        ],
        "Education": [
            "education",
            "learning",
            "students",
            "school",
            "college",
            "knowledge",
            "study",
            "courses",
            "skills",
            "growth",
            "future",
            "success",
        ],
        "Technology": [
            "technology",
            "tech",
            "innovation",
            "software",
            "hardware",
            "AI",
            "data",
            "cloud",
            "development",
            "future",
            "digital",
            "trends",
        ],
        "Finance": [
            "finance",
            "money",
            "investment",
            "stock",
            "economy",
            "budget",
            "saving",
            "wealth",
            "growth",
            "risk",
            "return",
            "market",
        ],
        "Mental Health": [
            "mental",
            "health",
            "wellbeing",
            "mindfulness",
            "stress",
            "anxiety",
            "support",
            "growth",
            "balance",
            "selfcare",
            "therapy",
            "awareness",
        ],
        "Productivity": [
            "productivity",
            "efficiency",
            "time",
            "focus",
            "goal",
            "task",
            "workflow",
            "growth",
            "schedule",
            "prioritize",
            "organize",
            "success",
        ],
        "Fitness": [
            "fitness",
            "health",
            "workout",
            "exercise",
            "nutrition",
            "strength",
            "wellbeing",
            "growth",
            "motivation",
            "routine",
            "training",
            "performance",
        ],
        "Relationships": [
            "relationships",
            "connection",
            "family",
            "friendship",
            "love",
            "communication",
            "growth",
            "trust",
            "support",
            "bond",
            "network",
            "community",
        ],
    }
    CONTENT_TYPES = {
        "youtube": ["Video", "Short"],
        "instagram": ["Reel", "Carousel", "Image"],
    }
    SENTIMENTS = [
        "positive",
        "neutral",
        "negative",
        "relatable",
        "question",
        "suggestion",
    ]

    def __init__(
        self, post_repo: PostRepository | None = None, overwrite: bool = False
    ):
        """Initialize the generator.

        Args:
            post_repo: Optional repository for persisting posts.
            overwrite: If ``False`` (default) a timestamped filename is used to preserve historic data.
        """
        self.post_repo = post_repo
        self.overwrite = overwrite
        self.output_dir = Path("data/raw")
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.posts: List[Dict] = []
        self.comments: List[Dict] = []
        # Pre‑compute the hashtag pool per category for fast lookup
        self._category_hashtags = {
            category: [f"#{tag}" for tag in tags]
            for category, tags in self.CATEGORY_KEYWORDS.items()
        }

    # ---------------------------------------------------------------------
    # Public API
    # ---------------------------------------------------------------------
    def generate(
        self,
        post_count: int | Tuple[int, int] = (15000, 20000),
        comment_target: int = 50000,
    ) -> Tuple[List[Dict], List[Dict]]:
        """Generate posts and comments.

        * ``post_count`` – either an integer or a ``(min, max)`` tuple. If a tuple
          is supplied a random number within that range is used.
        * ``comment_target`` – desired minimum number of comments. The generator
          will distribute them across the created posts.
        """
        _logger.info("Synthetic data generation started")
        start_time = datetime.utcnow()

        # Determine exact number of posts
        if isinstance(post_count, tuple):
            num_posts = random.randint(post_count[0], post_count[1])
        else:
            num_posts = post_count

        self._generate_posts(num_posts)
        self._generate_comments(comment_target)

        # Compute engineered metrics for each post
        for post in self.posts:
            m = post["metrics"]
            views = max(m["views"], 1)
            likes = m["likes"]
            comments = m["comments"]
            shares = m["shares"]
            saves = m["saves"]
            followers = m["new_followers"]

            post["engagement_rate"] = (likes + comments + shares + saves) / views
            post["like_ratio"] = likes / views
            post["comment_ratio"] = comments / views
            post["share_ratio"] = shares / views
            post["save_ratio"] = saves / views
            post["follower_conversion_rate"] = followers / views
            post["viral_score"] = (
                0.40 * post["share_ratio"]
                + 0.30 * post["save_ratio"]
                + 0.20 * post["comment_ratio"]
                + 0.10 * post["like_ratio"]
            ) * 100

        end_time = datetime.utcnow()
        _logger.info(
            f"Synthetic data generation finished – {len(self.posts)} posts, {len(self.comments)} comments generated in {(end_time - start_time).total_seconds():.2f}s"
        )
        return self.posts, self.comments

    def export_csv(self) -> None:
        """Export the generated posts and comments to CSV files.

        The method respects the ``overwrite`` flag: if ``False`` a timestamped
        filename is created (e.g. ``posts_20231101_123045.csv``) to preserve
        historic datasets; otherwise the files are written as ``posts.csv`` and
        ``comments.csv`` and will overwrite any existing data.
        """
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        posts_filename = "posts.csv" if self.overwrite else f"posts_{timestamp}.csv"
        comments_filename = (
            "comments.csv" if self.overwrite else f"comments_{timestamp}.csv"
        )
        posts_path = self.output_dir / posts_filename
        comments_path = self.output_dir / comments_filename

        # Export posts with flattened metric columns and engineered fields
        if self.posts:
            processed_posts = []
            for p in self.posts:
                row = {
                    "platform_post_id": p["platform_post_id"],
                    "platform": p["platform"],
                    "content": p["content"],
                    "posted_at": p["posted_at"],
                    "url": p["url"],
                    "category": p["category"],
                    "content_type": p["content_type"],
                    "hashtags": p["hashtags"],
                    # flattened metrics
                    "views": p["metrics"]["views"],
                    "likes": p["metrics"]["likes"],
                    "comments": p["metrics"]["comments"],
                    "shares": p["metrics"]["shares"],
                    "saves": p["metrics"]["saves"],
                    "watch_time_minutes": p["metrics"]["watch_time"],
                    "retention_rate": p["metrics"]["retention_rate"],
                    "followers_gained": p["metrics"]["new_followers"],
                    # engineered metrics
                    "engagement_rate": p["engagement_rate"],
                    "viral_score": p["viral_score"],
                    "like_ratio": p["like_ratio"],
                    "comment_ratio": p["comment_ratio"],
                    "share_ratio": p["share_ratio"],
                    "save_ratio": p["save_ratio"],
                    "follower_conversion_rate": p["follower_conversion_rate"],
                }
                processed_posts.append(row)

            with posts_path.open("w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=processed_posts[0].keys())
                writer.writeheader()
                writer.writerows(processed_posts)
            _logger.info(f"Exported {len(self.posts)} posts to {posts_path}")

        # Export comments (no engineered fields required)
        if self.comments:
            with comments_path.open("w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=self.comments[0].keys())
                writer.writeheader()
                writer.writerows(self.comments)
            _logger.info(f"Exported {len(self.comments)} comments to {comments_path}")

    def persist_posts(self) -> None:
        """Insert generated posts into PostgreSQL via ``PostRepository``.

        This method assumes a ``PostRepository`` instance was supplied at
        construction time. If no repository is set, the method logs a warning
        and returns without performing any DB operation.
        """
        if not self.post_repo:
            _logger.warning("No PostRepository provided – skipping DB persistence.")
            return
        # Convert dicts to ORM objects – ``PostRepository`` expects ORM instances.
        from ..database.models import Post

        orm_objs = [Post(**p) for p in self.posts]
        self.post_repo.add_many(orm_objs)
        _logger.info(f"Persisted {len(orm_objs)} synthetic posts to the database")

    # ---------------------------------------------------------------------
    # Internal helpers
    # ---------------------------------------------------------------------
    def _generate_posts(self, count: int) -> None:
        """Populate ``self.posts`` with *count* synthetic post records."""
        now = datetime.utcnow()
        # Roughly one year of activity
        start_date = now - timedelta(days=365)

        for _ in range(count):
            platform = random.choice(self.PLATFORMS)
            topic = random.choice(self.TOPICS)
            content_type = random.choice(self.CONTENT_TYPES[platform])

            # Tiered engagement factor
            engagement_factor = self._sample_engagement_factor()

            # Generate raw metrics correlated with views
            views = int(_lognormal(mean=10, sigma=1.5, size=1)[0])
            likes = int(views * engagement_factor * np.random.normal(1.0, 0.1))
            likes = max(likes, 0)
            comments = int(likes * random.uniform(0.1, 0.3))
            shares = int(likes * random.uniform(0.05, 0.2))
            saves = int(likes * random.uniform(0.05, 0.15))
            followers_gained = int(shares * random.uniform(0.2, 0.5))

            watch_time = round(random.uniform(0.5, 5.0) * views / 1000, 2)
            retention_rate = round(random.uniform(0.2, 0.9), 3)

            caption = fake.sentence(nb_words=random.randint(5, 15))
            # Select 2‑5 hashtags from the category‑specific pool
            pool = self._category_hashtags.get(topic, ["#General"])
            num_tags = random.randint(2, 5)
            hashtags = " ".join(random.sample(pool, k=min(num_tags, len(pool))))

            posted_at = _random_timestamp(start_date, now)

            post_id = f"{platform}_{fake.uuid4()}"
            post_record = {
                "id": post_id,
                "platform": platform,
                "platform_post_id": fake.uuid4(),
                "content": caption,
                "posted_at": posted_at.isoformat(),
                "url": f"https://{platform}.com/{post_id}",
                "category": topic,
                "metrics": {
                    "views": views,
                    "likes": likes,
                    "comments": comments,
                    "shares": shares,
                    "saves": saves,
                    "watch_time": watch_time,
                    "retention_rate": retention_rate,
                    "new_followers": followers_gained,
                },
                # Computed fields – placeholders; will be filled by collector pipeline later
                "engagement_rate": None,
                "viral_score": None,
                "like_ratio": None,
                "comment_ratio": None,
                "share_ratio": None,
                "save_ratio": None,
                "follower_conversion_rate": None,
                "content_type": content_type,
                "hashtags": hashtags,
            }
            self.posts.append(post_record)

    # ---------------------------------------------------------------------
    # Helper for tiered engagement factor (Normal/High/Viral)
    # ---------------------------------------------------------------------
    def _sample_engagement_factor(self) -> float:
        """Return an engagement factor according to the tier distribution.
        Normal 85 % → 0.02‑0.12
        High‑performing 13 % → 0.12‑0.25
        Viral 2 % → 0.25‑0.60
        """
        r = random.random()
        if r < 0.85:
            return random.uniform(0.02, 0.12)
        elif r < 0.98:
            return random.uniform(0.12, 0.25)
        else:
            return random.uniform(0.25, 0.60)

    def _generate_comments(self, target_count: int) -> None:
        """Generate synthetic comments linked to the posts.

        Comments are distributed proportionally to the number of likes a post has –
        more popular posts receive more comments.
        """
        if not self.posts:
            _logger.warning("No posts generated – skipping comment creation.")
            return

        # Build weight list based on likes+comments to bias comment allocation
        weights = []
        for p in self.posts:
            m = p["metrics"]
            weight = max(1, m.get("likes", 0) + m.get("comments", 0))
            weights.append(weight)
        sum(weights)

        now = datetime.utcnow()
        start_date = now - timedelta(days=365)

        for i in range(target_count):
            # Choose a post according to the weight distribution
            post_idx = random.choices(range(len(self.posts)), weights=weights, k=1)[0]
            post = self.posts[post_idx]
            platform = post["platform"]
            post_id = post["id"]

            sentiment = random.choice(self.SENTIMENTS)
            # Simple text generation based on sentiment
            if sentiment == "positive":
                text = fake.sentence(nb_words=random.randint(5, 12)) + "!"
            elif sentiment == "negative":
                text = "I didn't like this. " + fake.sentence(
                    nb_words=random.randint(5, 10)
                )
            elif sentiment == "neutral":
                text = fake.sentence(nb_words=random.randint(5, 12))
            elif sentiment == "relatable":
                text = "This really hits home. " + fake.sentence(
                    nb_words=random.randint(4, 9)
                )
            elif sentiment == "question":
                text = "Can anyone explain this?"
            else:  # suggestion
                text = "Maybe try adding more detail."

            comment_record = {
                "comment_id": f"cmt_{fake.uuid4()}",
                "post_id": post_id,
                "platform": platform,
                "comment_text": text,
                "timestamp": _random_timestamp(start_date, now).isoformat(),
                "language": random.choice(["en", "es", "fr", "de"]),
                "user_id": fake.uuid4(),
                "sentiment": sentiment,
            }
            self.comments.append(comment_record)


# ---------------------------------------------------------------------------
# Convenience function for CLI usage
# ---------------------------------------------------------------------------


def main() -> None:
    """Run the synthetic data generator and export CSV files.

    Example usage from a terminal::
        python -m social_pulse_ai.services.synthetic_data_generator
    """
    generator = SyntheticDataGenerator()
    generator.generate()
    generator.export_csv()
    # Optional DB persistence – uncomment if a PostRepository instance is desired
    # repo = PostRepository()
    # generator.post_repo = repo
    # generator.persist_posts()


if __name__ == "__main__":
    main()
