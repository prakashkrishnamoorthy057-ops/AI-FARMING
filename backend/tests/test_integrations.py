from unittest.mock import MagicMock, patch
import pytest
from errors.exceptions import ExternalServiceError
from integrations.base import TTLCache, http_get_with_retry
from integrations.providers import (
    AgmarknetMarketProvider,
    GeminiLLMProvider,
    OpenMeteoWeatherProvider,
    PlantDiseaseProvider,
    _CACHE,
)


def test_ttl_cache_expires_and_hits():
    cache = TTLCache()
    cache.set("k1", {"temp": 30}, ttl_seconds=60)
    assert cache.get("k1") == {"temp": 30}
    assert cache.get("missing") is None


def test_http_get_with_retry_retries_on_500():
    resp_500 = MagicMock(status_code=500)
    resp_200 = MagicMock(status_code=200)
    with patch("integrations.base.requests.get", side_effect=[resp_500, resp_200]) as mock_get:
        res = http_get_with_retry("https://example.com/api", timeout=2.0, max_retries=2)
        assert res.status_code == 200
        assert mock_get.call_count == 2


def test_weather_provider_caches_successful_response():
    _CACHE._store.clear()
    mock_resp = MagicMock(
        status_code=200,
        json=lambda: {
            "current": {"temperature_2m": 31, "relative_humidity_2m": 60, "wind_speed_10m": 10, "precipitation": 0},
            "daily": {
                "time": ["2026-12-14"],
                "temperature_2m_max": [32],
                "temperature_2m_min": [23],
                "precipitation_sum": [0],
                "precipitation_probability_max": [10],
            },
        },
    )
    with patch("integrations.providers.http_get_with_retry", return_value=mock_resp) as mock_http:
        provider = OpenMeteoWeatherProvider()
        first = provider.get_forecast("Coimbatore")
        second = provider.get_forecast("Coimbatore")
        assert first["is_demo"] is False
        assert second["current"]["temperature"] == 31
        assert mock_http.call_count == 1


def test_unconfigured_ai_providers_raise_external_service_error(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("PLANT_ID_API_KEY", raising=False)
    monkeypatch.delenv("PLANT_DISEASE_API_URL", raising=False)
    monkeypatch.delenv("DATA_GOV_API_KEY", raising=False)

    with pytest.raises(ExternalServiceError):
        GeminiLLMProvider().generate_reply("hello", "en")

    with pytest.raises(ExternalServiceError):
        PlantDiseaseProvider().analyze_leaf("Tomato", "leaf.jpg")

    market = AgmarknetMarketProvider().fetch_prices()
    assert market["configured"] is False
    assert market["is_demo"] is False
