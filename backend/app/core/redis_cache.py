import os
import json
from typing import Any, Optional
import redis
import logging

logger = logging.getLogger(__name__)


class RedisCache:

    DEFAULT_TTL = 3600

    def __init__(self):
        try:
            self._client = redis.Redis(
                host=os.environ.get("REDIS_HOST", "localhost"),
                port=int(os.environ.get("REDIS_PORT", 6379)),
                password=os.environ.get("REDIS_PASSWORD") or None,
                decode_responses=True,
            )
            self._client.ping()
            self._enabled = True
        except Exception as e:
            logger.warning(f"[RedisCache] Redis không khả dụng, cache bị tắt: {e}")
            self._enabled = False

    def get(self, key: str) -> Optional[Any]:
        if not self._enabled:
            return None
        try:
            raw = self._client.get(key)
            return json.loads(raw) if raw else None
        except Exception as e:
            logger.error(f"[RedisCache] get({key}) failed: {e}")
            return None

    def set(self, key: str, value: Any, ttl: int = DEFAULT_TTL) -> bool:
        if not self._enabled:
            return False
        try:
            self._client.setex(key, ttl, json.dumps(value, default=str))
            return True
        except Exception as e:
            logger.error(f"[RedisCache] set({key}) failed: {e}")
            return False

    def delete(self, key: str) -> bool:
        if not self._enabled:
            return False
        try:
            self._client.delete(key)
            return True
        except Exception as e:
            logger.error(f"[RedisCache] delete({key}) failed: {e}")
            return False
