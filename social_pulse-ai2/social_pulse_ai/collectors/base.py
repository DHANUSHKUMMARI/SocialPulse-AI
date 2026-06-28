"""Abstract base class for all collectors."""

import abc
from typing import List, Any

from ..services.validation import validate_records
from ..services.export import export_to_csv
from ..repositories.post_repository import PostRepository
from ..utils.logger import get_logger


class AbstractCollector(abc.ABC):
    """Base collector defining the data‑ingestion pipeline.

    Sub‑classes must implement :meth:`collect_raw` to obtain source‑specific data.
    The generic workflow is:
        raw -> validate -> normalize -> feature_engineer -> save -> export
    """

    def __init__(self, repository: PostRepository):
        self.repository = repository
        self.logger = get_logger(f"collector.{self.__class__.__name__.lower()}")

    @abc.abstractmethod
    def collect_raw(self) -> List[Any]:
        """Fetch raw records from the source. Must return a list of dict‑like objects."""
        raise NotImplementedError

    @abc.abstractmethod
    def normalize(self, raw_records: List[Any]) -> List[Any]:
        """Convert raw source records to the unified schema (dicts)."""
        raise NotImplementedError

    def feature_engineer(self, records: List[Any]) -> List[Any]:
        """Add computed fields (engagement_rate, viral_score, …). Default is a no‑op.
        Concrete collectors may override this for source‑specific tweaks.
        """
        # Simple generic calculations – can be overridden
        for rec in records:
            metrics = rec.get("metrics", {})
            likes = metrics.get("likes", 0) or 0
            comments = metrics.get("comments", 0) or 0
            shares = metrics.get("shares", 0) or 0
            views = metrics.get("views", 0) or 1  # avoid division by zero
            rec["engagement_rate"] = (likes + comments + shares) / views
            rec["like_ratio"] = likes / (likes + comments + shares + 1e-9)
            rec["comment_ratio"] = comments / (likes + comments + shares + 1e-9)
            rec["share_ratio"] = shares / (likes + comments + shares + 1e-9)
            # Placeholder formulas for advanced scores
            rec["viral_score"] = rec["engagement_rate"] * 100
            rec["save_ratio"] = metrics.get("saves", 0) / (views + 1e-9)
            rec["follower_conversion_rate"] = metrics.get("new_followers", 0) / (
                views + 1e-9
            )
        return records

    def save(self, records: List[Any]):
        """Persist validated records via the repository.
        The repository expects ORM objects; we map dicts to the SQLAlchemy model.
        """
        from ..database.models import Post

        orm_objects = []
        for rec in records:
            orm_objects.append(Post(**rec))
        self.repository.add_many(orm_objects)
        self.logger.info(f"Saved {len(orm_objects)} records to the database")

    def export(self, records: List[Any]):
        """Export records to the CSV location defined in the service layer."""
        export_to_csv(records)
        self.logger.info(f"Exported {len(records)} records to CSV")

    def run(self):
        """Execute the full pipeline for this collector.
        Returns the list of successfully processed records.
        """
        self.logger.info("Collector started")
        raw = self.collect_raw()
        self.logger.info(f"Collected {len(raw)} raw records")
        valid, rejected, errors = validate_records(raw)
        self.logger.info(f"Validated: {len(valid)} ok, {len(rejected)} rejected")
        if errors:
            for err in errors:
                self.logger.error(err)
        normalized = self.normalize(valid)
        engineered = self.feature_engineer(normalized)
        self.save(engineered)
        self.export(engineered)
        self.logger.info("Collector finished")
        return engineered
