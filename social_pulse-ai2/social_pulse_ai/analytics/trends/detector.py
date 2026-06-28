import math
from typing import List, Dict, Any


class TrendDetector:
    """Simple trend detection utilities.

    The workflow follows the approved design:
        1. Frequency count of observed values (rounded to 2 decimals).
        2. Moving average calculation over a sliding window.
        3. Z‑score based anomaly detection.
    """

    def __init__(self, window: int = 5, z_threshold: float = 2.0):
        self.window = max(1, window)
        self.z_threshold = z_threshold

    # ---------------------------------------------------------------------
    # Step 1 – Frequency count
    # ---------------------------------------------------------------------
    def frequency_counts(self, values: List[float]) -> Dict[float, int]:
        """Return a dict mapping each rounded value to its occurrence count.

        Args:
            values: List of numeric observations.
        """
        freq: Dict[float, int] = {}
        for v in values:
            key = round(v, 2)
            freq[key] = freq.get(key, 0) + 1
        return freq

    # ---------------------------------------------------------------------
    # Step 2 – Moving average
    # ---------------------------------------------------------------------
    def moving_average(self, values: List[float]) -> List[float]:
        """Compute a simple moving average over the configured window.

        The result list has the same length as ``values``; for the first
        ``window-1`` elements the average is calculated over the available
        prefix.
        """
        if not values:
            return []
        ma: List[float] = []
        cumsum = 0.0
        for i, v in enumerate(values, 1):
            cumsum += v
            if i < self.window:
                ma.append(cumsum / i)
            else:
                # Subtract the element that falls out of the window
                cumsum -= values[i - self.window - 1]
                ma.append(cumsum / self.window)
        return ma

    # ---------------------------------------------------------------------
    # Step 3 – Z‑score anomaly detection
    # ---------------------------------------------------------------------
    def detect_anomalies(self, values: List[float]) -> List[Dict[str, Any]]:
        """Identify points whose absolute z‑score exceeds ``z_threshold``.

        Returns a list of dictionaries with the original index, value and
        computed z‑score.
        """
        if not values:
            return []
        mean = sum(values) / len(values)
        variance = sum((x - mean) ** 2 for x in values) / len(values)
        std = math.sqrt(variance) if variance > 0 else 0.0
        anomalies: List[Dict[str, Any]] = []
        if std == 0:
            return anomalies
        for idx, val in enumerate(values):
            z = (val - mean) / std
            if abs(z) >= self.z_threshold:
                anomalies.append({"index": idx, "value": val, "z_score": z})
        return anomalies

    # ---------------------------------------------------------------------
    # Additional helper methods (approved extensions)
    # ---------------------------------------------------------------------
    def top_trending(self, values: List[float], k: int = 10) -> List[float]:
        """Return the top ``k`` values by frequency.

        The method computes ``frequency_counts`` and returns the ``k`` most
        common rounded values ordered from most to least frequent.
        """
        freq = self.frequency_counts(values)
        # Sort by count descending, then by value descending for stability
        sorted_items = sorted(freq.items(), key=lambda item: (-item[1], -item[0]))
        return [item[0] for item in sorted_items[:k]]

    def growth_rate(self, previous: List[float], current: List[float]) -> float:
        """Calculate the relative growth rate between two periods.

        ``growth_rate = (avg_current - avg_previous) / avg_previous``.
        Returns ``0.0`` if ``previous`` is empty or its average is zero.
        """
        if not previous:
            return 0.0
        avg_prev = sum(previous) / len(previous)
        if avg_prev == 0:
            return 0.0
        avg_curr = sum(current) / len(current) if current else 0.0
        return (avg_curr - avg_prev) / avg_prev

    def engagement_change(
        self, old: Dict[str, Any], new: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Compute the delta for common engagement metrics.

        Expected keys: ``likes``, ``comments``, ``shares``. Missing keys are
        treated as ``0``.
        Returns a dict with the change for each metric.
        """
        metrics = ["likes", "comments", "shares"]
        change = {}
        for m in metrics:
            old_val = old.get(m, 0)
            new_val = new.get(m, 0)
            if isinstance(old_val, (int, float)) and isinstance(new_val, (int, float)):
                change[m] = new_val - old_val
            else:
                # Non‑numeric values are ignored; set change to None
                change[m] = None
        return change

    # ---------------------------------------------------------------------
    # Public entry point
    # ---------------------------------------------------------------------
    def detect(self, values: List[float]) -> Dict[str, Any]:
        """Run the full trend detection pipeline on ``values``.

        Returns a dictionary containing ``frequency``, ``moving_average`` and
        ``anomalies`` keys.
        """
        return {
            "frequency": self.frequency_counts(values),
            "moving_average": self.moving_average(values),
            "anomalies": self.detect_anomalies(values),
        }
