import pytest
import asyncio
from app.core.cache import get_cache

@pytest.mark.asyncio
async def test_cache_set_get():
    """Verify cache stores and retrieves values, and respects TTL."""
    cache = get_cache()
    await cache.clear()
    
    # Check set and get
    await cache.set("test_key", "test_value", ttl=2)
    val = await cache.get("test_key")
    assert val == "test_value"
    
    # Check expiry
    await asyncio.sleep(2.1)
    val_expired = await cache.get("test_key")
    assert val_expired is None
