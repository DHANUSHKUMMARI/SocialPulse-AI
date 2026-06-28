from social_pulse_ai.analytics.models.loader import ModelLoader


def test_model_loader_loads_model_and_metadata():
    loader = ModelLoader()
    model = loader.load_model()
    metadata = loader.get_metadata()
    assert model is not None, "Model should be loaded"
    assert isinstance(metadata, dict), "Metadata should be a dict"
    for key in ["model_name", "model_version", "framework", "training_timestamp"]:
        assert key in metadata, f"Metadata missing {key}"
