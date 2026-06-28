# analytics/training/trainer.py
"""Trainer stub – orchestrates model training (placeholder)."""


class Trainer:
    """A no‑op trainer used for testing pipeline integration.

    The real implementation would load data, invoke a model, and persist artifacts.
    For now it simply logs that it was called.
    """

    def train(self, data_path: str) -> None:
        # Placeholder implementation – in real code this would start a training job.
        print(f"[Trainer] Received training request for data at {data_path}")
