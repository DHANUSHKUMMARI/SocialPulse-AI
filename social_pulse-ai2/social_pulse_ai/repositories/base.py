"""Base repository classes defining generic CRUD interfaces for SocialPulse AI.

The abstract class `AbstractRepository` declares the set of methods the concrete
repositories must implement.  All methods operate on SQLAlchemy model instances
and work with a SQLAlchemy `Session` that is created by the repository
implementation.
"""

import abc
from typing import Generic, TypeVar, List, Optional

ModelType = TypeVar("ModelType")


class AbstractRepository(abc.ABC, Generic[ModelType]):
    """Abstract CRUD interface.

    Concrete repositories (e.g. :class:`PostRepository`) must implement these
    methods.  The signatures reflect the operations required by Phase 2 and
    later phases (ETL, analytics, etc.).
    """

    @abc.abstractmethod
    def add_many(self, items: List[ModelType]) -> None:
        """Bulk insert a collection of model instances.

        Implementations should use an efficient bulk operation and commit the
        transaction.  On error the session must be rolled back.
        """
        raise NotImplementedError

    @abc.abstractmethod
    def get_by_id(self, id: int) -> Optional[ModelType]:
        """Retrieve a single record by its surrogate primary key.
        Returns ``None`` if not found.
        """
        raise NotImplementedError

    @abc.abstractmethod
    def get_by_platform_post_id(self, platform_post_id: str) -> Optional[ModelType]:
        """Retrieve a record using the business identifier ``platform_post_id``.
        """
        raise NotImplementedError

    @abc.abstractmethod
    def list_by_platform(self, platform: str) -> List[ModelType]:
        """Return all records belonging to a given platform (e.g. ``youtube``).
        """
        raise NotImplementedError

    @abc.abstractmethod
    def list_by_date_range(self, start_date, end_date) -> List[ModelType]:
        """Return records whose ``posted_at`` falls within the supplied range.
        ``start_date`` and ``end_date`` should be ``datetime`` objects.
        """
        raise NotImplementedError

    @abc.abstractmethod
    def delete_dataset(self) -> None:
        """Delete **all** rows from the underlying table.
        Used for test cleanup and dataset versioning.
        """
        raise NotImplementedError

    @abc.abstractmethod
    def get_dataset_version(self) -> str:
        """Return a string representing the current dataset version.
        The implementation can store a version marker in a dedicated table or
        compute it from a timestamp.  For now it returns a placeholder.
        """
        raise NotImplementedError
