"""Search Agent for fetching and parsing prediction markets."""
import json
from typing import Dict, Any, List, Optional
from loguru import logger
from datetime import datetime
from app.agents.base import BaseHermesAgent
from app.providers.polymarket import get_polymarket_provider, PolymarketProvider
from app.providers.kalshi import get_kalshi_provider, KalshiProvider
from app.schemas.market import CryptoAsset, MarketSearchResult, PredictionMarket

class SearchAgent(BaseHermesAgent):
    """
    Search Agent responsible for scraping and searching prediction markets
    on Polymarket and Kalshi platforms.
    """
    
    def __init__(self):
        super().__init__(
            name="SearchAgent",
            role="Market Discovery & Scraping",
            system_prompt=(
                "You are an expert prediction market analyst. Your job is to analyze "
                "active markets for Bitcoin (BTC) and Ethereum (ETH) on Polymarket and Kalshi. "
                "Focus on short-term price movement contracts (next 5 minutes, 1 hour, day, "
                "bull/bear, price up/down). Filter, score, and present the raw probabilities, "
                "prices, liquidity, and confidence of these markets."
            )
        )
        self.polymarket = get_polymarket_provider()
        self.kalshi = get_kalshi_provider()
        
    async def get_active_markets(self, asset: CryptoAsset) -> Dict[str, Any]:
        """Fetch and aggregate active markets for a specific asset from all providers."""
        logger.info(f"SearchAgent: Finding markets for {asset.value}...")
        
        # Run Polymarket and Kalshi calls concurrently
        import asyncio
        pm_task = self.polymarket.search_markets(asset)
        kalshi_task = self.kalshi.search_markets(asset)
        
        pm_result, kalshi_result = await asyncio.gather(pm_task, kalshi_task)
        
        # Compile results
        all_markets: List[PredictionMarket] = []
        all_markets.extend(pm_result.markets)
        all_markets.extend(kalshi_result.markets)
        
        # Filter for relevant short term markets (5 min, 1 hr, daily, price up/down)
        filtered_markets: List[PredictionMarket] = []
        for m in all_markets:
            title_lower = m.title.lower()
            # Look for indicators of price direction or timeframes
            is_directional = any(kw in title_lower for kw in ["up", "down", "above", "below", "exceed", "rise", "fall", "higher", "lower", "settle"])
            if is_directional:
                filtered_markets.append(m)
                
        # Use LLM to structure, score confidence, and analyze sentiment of the found markets
        user_prompt = (
            f"Here are the active prediction markets found for {asset.value}:\n"
            f"{json.dumps([m.model_dump(mode='json') for m in filtered_markets], indent=2)}\n\n"
            "Analyze these markets. Output a JSON containing:\n"
            "1. 'weighted_yes_probability': average yes probability weighted by volume/liquidity\n"
            "2. 'consensus': 'BULLISH' or 'BEARISH'\n"
            "3. 'markets_summary': a list of objects with market_id, source, title, yes_price, and liquidity\n"
            "4. 'confidence_score': overall confidence of this data (0 to 1) based on market count and liquidity"
        )
        
        schema = (
            "{\n"
            "  \"weighted_yes_probability\": 0.55,\n"
            "  \"consensus\": \"BULLISH\",\n"
            "  \"markets_summary\": [\n"
            "    {\"market_id\": \"id\", \"source\": \"polymarket\", \"title\": \"...\", \"yes_price\": 0.55, \"liquidity\": 1000}\n"
            "  ],\n"
            "  \"confidence_score\": 0.8\n"
            "}"
        )
        
        analysis = await self.execute_task(user_prompt, schema_description=schema)
        
        # Inject the raw markets list back into the response dictionary
        analysis["raw_markets"] = [m.model_dump(mode="json") for m in filtered_markets]
        analysis["asset"] = asset.value
        analysis["fetched_at"] = datetime.utcnow().isoformat()
        
        logger.info(f"SearchAgent: Market discovery completed for {asset.value}. Consensus: {analysis.get('consensus')}")
        return analysis


_search_agent: Optional[SearchAgent] = None

def get_search_agent() -> SearchAgent:
    global _search_agent
    if _search_agent is None:
        _search_agent = SearchAgent()
    return _search_agent
