import pytest
from social_pulse_ai.analytics.recommendation.service import recommend


def test_full_valid_post():
    post = {
        "id": "123",
        "confidence": 0.85,
        "content": "This is a test post about AI.",
        "platform": "tiktok",
    }
    result = recommend(post)
    # Action is capitalised by the service
    assert result["action"] in {"Publish", "Manual_review", "Reject"}
    assert result["platform"] == "TikTok"
    assert isinstance(result["hashtags"], list)
    assert 0.0 <= result["confidence"] <= 1.0
    assert "reason" in result


def test_missing_optional_fields():
    post = {"id": "456"}
    result = recommend(post)
    # Default confidence is 0.5
    assert result["confidence"] == 0.5
    # Platform defaults based on confidence (0.5 → Twitter)
    assert result["platform"] in {"Instagram", "Twitter"}
    assert isinstance(result["hashtags"], list)


def test_hashtag_deduplication():
    post = {"content": "test"}
    result = recommend(post)
    assert len(result["hashtags"]) == len(set(result["hashtags"]))


def test_platform_normalization():
    post = {"platform": "InStAgRaM"}
    result = recommend(post)
    assert result["platform"] == "Instagram"
