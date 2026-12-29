import json
from typing import Any, Optional
import redis

from app.config import settings


class RedisStore:
    def __init__(self) -> None:
        self._memory_fallback: dict[str, str] = {}
        try:
            self._client: Optional[redis.Redis] = redis.from_url(
                settings.REDIS_URL, decode_responses=True, socket_connect_timeout=2
            )
            self._client.ping()
            self.connected = True
        except Exception:
            self._client = None
            self.connected = False

    def set_json(self, key: str, value: Any, ttl: int = 86400) -> None:
        payload = json.dumps(value, default=str)
        if self._client and self.connected:
            try:
                self._client.setex(key, ttl, payload)
                return
            except Exception:
                pass
        self._memory_fallback[key] = payload

    def get_json(self, key: str) -> Optional[Any]:
        raw: Optional[str] = None
        if self._client and self.connected:
            try:
                raw = self._client.get(key)
            except Exception:
                raw = self._memory_fallback.get(key)
        else:
            raw = self._memory_fallback.get(key)

        if not raw:
            return None
        return json.loads(raw)

    def delete(self, key: str) -> None:
        if self._client and self.connected:
            try:
                self._client.delete(key)
            except Exception:
                pass
        self._memory_fallback.pop(key, None)


redis_store = RedisStore()
