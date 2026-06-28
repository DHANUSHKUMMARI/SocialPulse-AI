"""Post repository implementation using SQLAlchemy."""

from typing import List, Optional

from ..database.connection import SessionLocal
from ..database.models import Post
from .base import AbstractRepository


class PostRepository(AbstractRepository[Post]):
    def __init__(self):
        self.db = SessionLocal()

    def add_many(self, items: List[Post]) -> None:
        """Bulk insert a list of Post ORM objects."""
        try:
            self.db.bulk_save_objects(items)
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        finally:
            self.db.close()

    def get_by_id(self, id: int) -> Optional[Post]:
        """Retrieve a Post by its surrogate primary key."""
        try:
            return self.db.query(Post).filter(Post.id == id).first()
        finally:
            self.db.close()

    def get_by_platform_post_id(self, platform_post_id: str) -> Optional[Post]:
        """Retrieve a Post using business identifier."""
        try:
            return (
                self.db.query(Post)
                .filter(Post.platform_post_id == platform_post_id)
                .first()
            )
        finally:
            self.db.close()

    def list_by_platform(self, platform: str) -> List[Post]:
        """Return all posts for a given platform."""
        try:
            return self.db.query(Post).filter(Post.platform == platform).all()
        finally:
            self.db.close()

    def list_by_date_range(self, start_date, end_date) -> List[Post]:
        """Return posts within date range."""
        try:
            return (
                self.db.query(Post)
                .filter(Post.posted_at >= start_date, Post.posted_at <= end_date)
                .all()
            )
        finally:
            self.db.close()

    def delete_dataset(self) -> None:
        """Delete all rows from posts table."""
        try:
            self.db.query(Post).delete()
            self.db.commit()
        finally:
            self.db.close()

    def get_dataset_version(self) -> str:
        """Return a dataset version string based on timestamp."""
        from datetime import datetime

        return datetime.utcnow().strftime("%Y%m%d_%H%M%S")
