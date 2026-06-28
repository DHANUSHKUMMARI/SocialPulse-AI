# analytics/explainability/__init__.py
"""Explainability stub package."""


class ExplainabilityService:
    """Simple stub that returns a placeholder explanation."""

    def explain(self, input_data: dict) -> dict:
        # In a real implementation this would compute feature contributions.
        return {"explanation": "stub", "details": input_data}
