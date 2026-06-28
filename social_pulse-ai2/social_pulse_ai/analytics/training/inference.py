# analytics/training/inference.py
"""Inference stub – runs predictions using a loaded model.

The function simply forwards the call to the model's ``predict`` method if it
exists, otherwise returns a static placeholder.
"""


def predict(model, features: dict) -> dict:
    """Return a dummy prediction result.

    If the ``model`` provides a ``predict`` callable, delegate to it; otherwise
    return a fixed structure that matches the expected API schema.
    """
    if hasattr(model, "predict") and callable(model["predict"]):
        return model["predict"](features)
    # Fallback placeholder
    return {"prediction": 0.0, "confidence": 0.0}
