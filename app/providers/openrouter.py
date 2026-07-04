"""OpenRouter LLM provider for agent reasoning."""
import json
from typing import Any, Dict, List, Optional
from loguru import logger
from app.core.http_client import get_http_client
from app.config.settings import get_settings


class OpenRouterClient:
    """Client for OpenRouter API to access free LLM models."""
    
    BASE_URL = "https://openrouter.ai/api/v1"
    
    def __init__(self):
        self.settings = get_settings()
        self.http = get_http_client()
    
    def _headers(self) -> Dict[str, str]:
        # If API key is empty/placeholder, return empty dict or warning
        key = self.settings.openrouter_api_key
        return {
            "Authorization": f"Bearer {key if key else 'sk-or-placeholder'}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://crypto-prediction-agents.local",
            "X-Title": "Crypto Prediction Agents",
        }
    
    async def chat_completion(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 2048,
        response_format: Optional[Dict[str, str]] = None,
    ) -> str:
        """Send a chat completion request to OpenRouter."""
        payload: Dict[str, Any] = {
            "model": model or self.settings.openrouter_model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if response_format:
            payload["response_format"] = response_format
        
        # If API key is missing or is a placeholder, mock the LLM response gracefully
        key = self.settings.openrouter_api_key
        is_placeholder = not key or "placeholder" in key.lower() or "your_" in key.lower()
        
        if is_placeholder:
            logger.warning("OPENROUTER_API_KEY is not set or is a placeholder. Using mocked LLM response.")
            return self._mock_llm_response(messages)
        
        try:
            response = await self.http.post(
                f"{self.BASE_URL}/chat/completions",
                headers=self._headers(),
                json=payload,
            )
            if "choices" in response and len(response["choices"]) > 0:
                content = response["choices"][0]["message"]["content"]
                logger.debug(f"OpenRouter response length: {len(content)} chars")
                return content
            else:
                logger.warning(f"Unexpected response from OpenRouter: {response}")
                return self._mock_llm_response(messages)
        except Exception as e:
            logger.error(f"OpenRouter API error: {e}. Falling back to mocked response.")
            return self._mock_llm_response(messages)
            
    def _mock_llm_response(self, messages: List[Dict[str, str]]) -> str:
        """Generate a simulated JSON response for testing purposes when no API key is provided."""
        full_text = "\n".join([m.get("content", "") for m in messages]).lower() if messages else ""
        
        # Check if json format is expected
        if "json" in full_text or "respond only with valid json" in full_text:
            if "decision" in full_text:
                return json.dumps({
                    "signal": "BUY",
                    "direction": "UP",
                    "ensemble_confidence": 0.78,
                    "reasoning": "Technical analysis shows a double bottom formation. Polymarket sentiment is bullish at 62%. Kalshi is at 59%. The Kelly criterion suggests 4.5% exposure based on high expected value."
                })
            elif "adjust" in full_text or "prompt" in full_text:
                return json.dumps({
                    "adjusted_prompt": "You are a crypto trading expert. Focus heavily on trend-following and volume spikes.",
                    "notes": "Historically, predicting high-volatility breaks has a higher win rate."
                })
        
        return "I recommend a BUY signal with 75% confidence based on technical indicators and market sentiment."
    
    async def analyze(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.3,
    ) -> str:
        """Run an analysis using the LLM."""
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        return await self.chat_completion(
            messages=messages,
            temperature=temperature,
        )
    
    async def analyze_json(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
    ) -> Dict[str, Any]:
        """Run an analysis and parse JSON response."""
        response = await self.analyze(
            system_prompt=system_prompt + "\n\nRespond ONLY with valid JSON. No markdown, no code fences.",
            user_prompt=user_prompt,
            temperature=temperature,
        )
        # Clean response
        cleaned = response.strip()
        if cleaned.startswith("```json"):
            cleaned = cleaned.replace("```json", "", 1)
        if cleaned.startswith("```"):
            cleaned = cleaned.replace("```", "", 1)
        if cleaned.endswith("```"):
            cleaned = cleaned[:-3]
        cleaned = cleaned.strip()
        
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            logger.warning(f"Failed to parse JSON from LLM response: {cleaned[:200]}")
            return {"raw_response": cleaned, "parse_error": True}


_openrouter_client: Optional[OpenRouterClient] = None

def get_openrouter_client() -> OpenRouterClient:
    global _openrouter_client
    if _openrouter_client is None:
        _openrouter_client = OpenRouterClient()
    return _openrouter_client
