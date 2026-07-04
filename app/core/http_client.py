import httpx
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception
from aiolimiter import AsyncLimiter
from loguru import logger
from app.config.settings import get_settings
from typing import Any, Dict, Optional

def _is_transient_error(exception: Exception) -> bool:
    if isinstance(exception, httpx.HTTPStatusError):
        # Only retry on 429 (Too Many Requests) or 5xx (Server Errors)
        return exception.response.status_code == 429 or exception.response.status_code >= 500
    return isinstance(exception, (httpx.ConnectError, httpx.ReadTimeout, httpx.ConnectTimeout, httpx.WriteTimeout))

class HTTPClient:
    """Shared async HTTP client with retry logic and rate limiting."""
    
    _client: Optional[httpx.AsyncClient] = None
    _limiter: Optional[AsyncLimiter] = None
    
    def __init__(self):
        settings = get_settings()
        self._limiter = AsyncLimiter(
            max_rate=settings.rate_limit_calls,
            time_period=settings.rate_limit_period
        )
    
    async def get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                timeout=httpx.Timeout(30.0, connect=10.0),
                limits=httpx.Limits(max_keepalive_connections=20, max_connections=100),
                follow_redirects=True,
            )
        return self._client
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception(_is_transient_error),
        before_sleep=lambda retry_state: logger.warning(f"Retrying request, attempt {retry_state.attempt_number}")
    )
    async def get(self, url: str, headers: Optional[Dict[str, str]] = None, params: Optional[Dict[str, Any]] = None) -> Any:
        async with self._limiter:
            client = await self.get_client()
            logger.debug(f"GET {url}")
            response = await client.get(url, headers=headers, params=params)
            response.raise_for_status()
            return response.json()
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception(_is_transient_error),
        before_sleep=lambda retry_state: logger.warning(f"Retrying request, attempt {retry_state.attempt_number}")
    )
    async def post(self, url: str, headers: Optional[Dict[str, str]] = None, json: Optional[Dict[str, Any]] = None) -> Any:
        async with self._limiter:
            client = await self.get_client()
            logger.debug(f"POST {url}")
            response = await client.post(url, headers=headers, json=json)
            response.raise_for_status()
            return response.json()
    
    async def close(self) -> None:
        if self._client and not self._client.is_closed:
            await self._client.aclose()
            logger.info("HTTP client closed")


_http_client: Optional[HTTPClient] = None

def get_http_client() -> HTTPClient:
    global _http_client
    if _http_client is None:
        _http_client = HTTPClient()
    return _http_client
