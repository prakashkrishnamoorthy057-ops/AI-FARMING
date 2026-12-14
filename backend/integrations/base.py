import time
from abc import ABC, abstractmethod
from threading import Lock
import requests


class TTLCache:
    """Thread-safe in-memory TTL cache for local dev (replaced by Redis in multi-worker prod)."""

    def __init__(self):
        self._store: dict[str, tuple[float, object]] = {}
        self._lock = Lock()

    def get(self, key: str):
        with self._lock:
            entry = self._store.get(key)
            if not entry:
                return None
            expires_at, value = entry
            if time.monotonic() > expires_at:
                del self._store[key]
                return None
            return value

    def set(self, key: str, value: object, ttl_seconds: int) -> None:
        with self._lock:
            self._store[key] = (time.monotonic() + ttl_seconds, value)


def http_get_with_retry(url: str, params: dict | None = None, timeout: float = 4.0, max_retries: int = 2):
    """Idempotent GET helper with strict timeout and exponential backoff."""
    last_exc = None
    for attempt in range(max_retries + 1):
        try:
            resp = requests.get(url, params=params, timeout=timeout)
            if resp.status_code < 500:
                return resp
        except requests.RequestException as exc:
            last_exc = exc
        if attempt < max_retries:
            time.sleep(0.2 * (2 ** attempt))
    if last_exc:
        raise last_exc
    return None


class WeatherProviderBase(ABC):
    @abstractmethod
    def get_forecast(self, district: str) -> dict:
        ...


class LLMProviderBase(ABC):
    @abstractmethod
    def generate_reply(self, message: str, language: str) -> tuple[str, bool, str]:
        ...


class DiseaseDetectorBase(ABC):
    @abstractmethod
    def analyze_leaf(self, crop_name: str, image_name: str) -> dict:
        ...


class MarketDataProviderBase(ABC):
    @abstractmethod
    def fetch_prices(self, crop_q: str = "", district_q: str = "") -> dict:
        ...


class PaymentGatewayBase(ABC):
    @abstractmethod
    def verify_webhook_signature(self, raw_body: bytes, signature: str, secret: str) -> bool:
        ...
