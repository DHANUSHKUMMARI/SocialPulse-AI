from dataclasses import dataclass, field
import time


@dataclass
class MetricsCollector:
    start_time: float = field(default_factory=time.time)
    total_predictions: int = 0
    batch_predictions: int = 0
    model_name: str = ""
    model_version: str = ""
    model_loaded: bool = False
    environment: str = ""
    api_version: str = ""

    def uptime_seconds(self) -> int:
        return int(time.time() - self.start_time)

    def to_dict(self) -> dict:
        return {
            "uptime_seconds": self.uptime_seconds(),
            "total_predictions": self.total_predictions,
            "batch_predictions": self.batch_predictions,
            "model_loaded": self.model_loaded,
            "model_name": self.model_name,
            "model_version": self.model_version,
            "environment": self.environment,
            "api_version": self.api_version,
        }


# Global singleton instance
metrics = MetricsCollector()
