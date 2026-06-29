import asyncio
import time
from typing import Any, Dict, Optional, Callable
from loguru import logger
from app.config.settings import get_settings

class AsyncCache:
    """Simple async in-memory cache with TTL support."""
    
    def __init__(self, default_ttl: Optional[int] = None):
        self._cache: Dict[str, Dict[str, Any]] = {}
        self._lock = asyncio.Lock()
        self._default_ttl = default_ttl or get_settings().cache_ttl
    
    async def get(self, key: str) -> Optional[Any]:
        async with self._lock:
            if key in self._cache:
                entry = self._cache[key]
                if entry['expires_at'] > time.time():
                    logger.debug(f"Cache hit: {key}")
                    return entry['value']
                else:
                    del self._cache[key]
                    logger.debug(f"Cache expired: {key}")
            return None
    
    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        async with self._lock:
            self._cache[key] = {
                'value': value,
                'expires_at': time.time() + (ttl or self._default_ttl)
            }
            logger.debug(f"Cache set: {key}, TTL: {ttl or self._default_ttl}s")
    
    async def delete(self, key: str) -> None:
        async with self._lock:
            self._cache.pop(key, None)
    
    async def clear(self) -> None:
        async with self._lock:
            self._cache.clear()
            logger.info("Cache cleared")
    
    async def get_or_set(self, key: str, factory: Callable, ttl: Optional[int] = None) -> Any:
        value = await self.get(key)
        if value is not None:
            return value
        value = await factory()
        await self.set(key, value, ttl)
        return value


_cache_instance: Optional[AsyncCache] = None

def get_cache() -> AsyncCache:
    global _cache_instance
    if _cache_instance is None:
        _cache_instance = AsyncCache()
    return _cache_instance
