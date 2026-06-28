"""exceptions for the feature store module"""


class FeatureStoreError(Exception):
    """Base class for all feature store related exceptions."""

    pass


class ValidationError(FeatureStoreError):
    """Raised when a feature fails validation checks."""

    pass


class TransformationError(FeatureStoreError):
    """Raised when a feature cannot be transformed as expected."""

    pass


class StorageError(FeatureStoreError):
    """Raised for errors interacting with the underlying storage backend."""

    pass
