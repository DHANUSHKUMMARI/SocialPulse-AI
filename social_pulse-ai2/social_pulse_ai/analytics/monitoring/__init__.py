# analytics/monitoring/__init__.py
"""Monitoring stub package."""


class MonitoringService:
    """Simple in‑memory monitoring placeholder."""

    def __init__(self) -> None:
        self.counters = {}

    def inc(self, metric: str, amount: int = 1) -> None:
        self.counters[metric] = self.counters.get(metric, 0) + amount

    def get(self, metric: str) -> int:
        return self.counters.get(metric, 0)
