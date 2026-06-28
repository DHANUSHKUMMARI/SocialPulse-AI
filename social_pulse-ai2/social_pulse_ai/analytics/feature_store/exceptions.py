"""Custom exceptions for the Feature Store."""


class FeatureStoreError(Exception):
    """Base exception for all feature‑store related errors."""

    pass


class ValidationError(FeatureStoreError):
    """Raised when a feature dictionary fails validation.

    Args:
        message: Human‑readable description of why validation failed.
    """

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message
