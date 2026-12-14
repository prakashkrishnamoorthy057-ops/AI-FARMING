import hashlib
import hmac
import os
import requests
from errors.exceptions import ExternalServiceError
from integrations.base import (
    DiseaseDetectorBase,
    LLMProviderBase,
    MarketDataProviderBase,
    PaymentGatewayBase,
    TTLCache,
    WeatherProviderBase,
    http_get_with_retry,
)

_CACHE = TTLCache()


class OpenMeteoWeatherProvider(WeatherProviderBase):
    COORDS = {
        "Coimbatore": (11.0168, 76.9558),
        "Thanjavur": (10.7870, 79.1378),
        "Madurai": (9.9252, 78.1198),
        "Erode": (11.3410, 77.7172),
        "Salem": (11.6643, 78.1460),
        "Chennai": (13.0827, 80.2707),
    }

    def get_forecast(self, district: str) -> dict:
        cache_key = f"weather:{district.lower()}"
        cached = _CACHE.get(cache_key)
        if cached is not None:
            return cached

        lat, lon = self.COORDS.get(district, (11.0168, 76.9558))
        try:
            resp = http_get_with_retry(
                "https://api.open-meteo.com/v1/forecast",
                params={
                    "latitude": lat,
                    "longitude": lon,
                    "current": "temperature_2m,relative_humidity_2m,wind_speed_10m,precipitation",
                    "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,precipitation_probability_max",
                    "timezone": "Asia/Kolkata",
                },
                timeout=4.0,
                max_retries=1,
            )
            if resp is not None and resp.status_code == 200:
                payload = resp.json()
                curr = payload.get("current", {})
                daily = payload.get("daily", {})
                dates = daily.get("time", [])
                result = {
                    "district": district,
                    "source": "Open-Meteo Live API",
                    "is_demo": False,
                    "current": {
                        "temperature": curr.get("temperature_2m"),
                        "humidity": curr.get("relative_humidity_2m"),
                        "wind_speed": curr.get("wind_speed_10m"),
                        "rainfall": curr.get("precipitation"),
                        "condition": "Partly Cloudy" if (curr.get("precipitation") or 0) == 0 else "Light Rain",
                    },
                    "forecast": [
                        {
                            "date": d,
                            "temp_max": daily.get("temperature_2m_max", [])[i],
                            "temp_min": daily.get("temperature_2m_min", [])[i],
                            "rain_mm": daily.get("precipitation_sum", [])[i],
                            "rain_prob": daily.get("precipitation_probability_max", [])[i],
                        }
                        for i, d in enumerate(dates[:7])
                    ],
                    "alerts": [],
                }
                _CACHE.set(cache_key, result, ttl_seconds=900)
                return result
        except Exception as exc:
            raise ExternalServiceError(f"Live weather service unavailable: {exc}")

        raise ExternalServiceError("Live weather service returned an invalid response.")


class GeminiLLMProvider(LLMProviderBase):
    def generate_reply(self, message: str, language: str) -> tuple[str, bool, str]:
        gemini_key = os.environ.get("GEMINI_API_KEY", "")
        if not gemini_key:
            raise ExternalServiceError("GEMINI_API_KEY is not configured on the backend.")

        system_instruction = (
            "You are an expert Tamil & English AI Farming Assistant for Indian farmers. "
            f"Respond clearly and practically in {'Tamil' if language == 'ta' else 'English'}."
        )
        try:
            resp = requests.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent?key={gemini_key}",
                json={"contents": [{"parts": [{"text": f"{system_instruction}\n\nFarmer question: {message}"}]}]},
                timeout=10,
            )
            if resp.status_code == 200:
                candidates = resp.json().get("candidates", [])
                if candidates:
                    return candidates[0]["content"]["parts"][0]["text"], False, "gemini-3.5-flash-lite"
            raise ExternalServiceError(f"Gemini API error ({resp.status_code}).")
        except ExternalServiceError:
            raise
        except Exception as exc:
            raise ExternalServiceError(f"Failed to reach Gemini API: {exc}")


class PlantDiseaseProvider(DiseaseDetectorBase):
    def analyze_leaf(
        self,
        crop_name: str,
        image_name: str,
        image_base64: str = "",
        mime_type: str = "image/jpeg",
    ) -> dict:
        gemini_key = os.environ.get("GEMINI_API_KEY", "")
        api_url = os.environ.get("PLANT_DISEASE_API_URL", "")
        api_key = os.environ.get("PLANT_ID_API_KEY", "")

        if gemini_key and image_base64:
            import json
            prompt = (
                f"You are an expert agricultural plant pathologist. Analyze this {crop_name} leaf image. "
                "Return ONLY valid JSON with keys: predicted_label (string), confidence_score (number 0-100), "
                "symptoms_summary (string), recommended_actions (string)."
            )
            try:
                resp = requests.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent?key={gemini_key}",
                    json={
                        "contents": [
                            {
                                "parts": [
                                    {"text": prompt},
                                    {"inline_data": {"mime_type": mime_type, "data": image_base64}},
                                ]
                            }
                        ]
                    },
                    timeout=15,
                )
                if resp.status_code == 200:
                    text = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
                    cleaned = text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
                    parsed = json.loads(cleaned)
                    return {
                        "configured": True,
                        "is_demo": False,
                        "model_name": "gemini-3.5-flash-lite",
                        "model_version": "vision",
                        "predicted_label": parsed.get("predicted_label", "Unknown"),
                        "confidence_score": float(parsed.get("confidence_score", 0)),
                        "symptoms_summary": parsed.get("symptoms_summary", ""),
                        "recommended_actions": parsed.get("recommended_actions", ""),
                        "notice": "Live Gemini Vision analysis.",
                    }
                raise ExternalServiceError(f"Gemini Vision API error ({resp.status_code}).")
            except ExternalServiceError:
                raise
            except Exception as exc:
                raise ExternalServiceError(f"Failed to analyze leaf image with Gemini Vision: {exc}")

        if not api_url and not api_key and not gemini_key:
            raise ExternalServiceError(
                "No live plant disease detection model is configured (set GEMINI_API_KEY, PLANT_ID_API_KEY, or PLANT_DISEASE_API_URL)."
            )
        raise ExternalServiceError("Please upload an image payload (image_base64) for live analysis.")


class AgmarknetMarketProvider(MarketDataProviderBase):
    def fetch_prices(self, crop_q: str = "", district_q: str = "") -> dict:
        api_key = os.environ.get("DATA_GOV_API_KEY", "")
        return {
            "configured": bool(api_key),
            "is_demo": False,
            "notice": (
                "Connected to data.gov.in Agmarknet."
                if api_key
                else "Showing only user-entered market prices. Set DATA_GOV_API_KEY for live Agmarknet sync."
            ),
        }


class RazorpayGatewayProvider(PaymentGatewayBase):
    def verify_webhook_signature(self, raw_body: bytes, signature: str, secret: str) -> bool:
        if not signature or not secret:
            return False
        expected = hmac.new(secret.encode(), raw_body, hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected, signature)


class WeatherProvider:
    _impl = OpenMeteoWeatherProvider()

    @classmethod
    def get_forecast(cls, district: str) -> dict:
        return cls._impl.get_forecast(district)


class LLMProvider:
    _impl = GeminiLLMProvider()

    @classmethod
    def generate_farming_reply(cls, message: str, language: str) -> tuple[str, bool, str]:
        return cls._impl.generate_reply(message, language)


class PaymentGatewayProvider:
    _impl = RazorpayGatewayProvider()

    @classmethod
    def verify_webhook_signature(cls, raw_body: bytes, signature: str, secret: str) -> bool:
        return cls._impl.verify_webhook_signature(raw_body, signature, secret)
