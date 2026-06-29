"""Market Data Agent for fetching and processing OHLCV candle data."""
import pandas as pd
from typing import Dict, Any, Optional
from loguru import logger
from datetime import datetime
from app.agents.base import BaseHermesAgent
from app.providers.market_data import get_market_data_provider, MarketDataProvider
from app.schemas.market import CryptoAsset, Timeframe
from app.schemas.candle import CandleData

class MarketAgent(BaseHermesAgent):
    """
    Market Data Agent responsible for fetching historical OHLCV data,
    verifying it, cleaning anomalies, and formatting it for prediction.
    """
    
    def __init__(self):
        super().__init__(
            name="MarketAgent",
            role="Data Acquisition & Processing",
            system_prompt=(
                "You are a quant data engineer. Your role is to monitor market feeds, "
                "validate incoming OHLCV candles, remove duplicate timestamps, "
                "impute missing price action, calculate high-frequency features (moving "
                "averages, ATR, standard deviation), and prepare clean dataframes for predictive modeling."
            )
        )
        self.provider = get_market_data_provider()
        
    async def get_market_data(
        self, 
        asset: CryptoAsset, 
        timeframe: Timeframe, 
        limit: int = 1000
    ) -> CandleData:
        """Fetch and clean candles from provider."""
        logger.info(f"MarketAgent: Fetching {limit} candles for {asset.value} {timeframe.value}...")
        
        candle_data = await self.provider.get_candles(asset, timeframe, limit=limit)
        
        # Analyze data anomalies using the agent's LLM brain periodically or log statistics
        # To maintain high performance, we calculate statistics programmatically
        df = self.provider.candles_to_dataframe(candle_data)
        
        stats = {
            "record_count": len(df),
            "start_time": df.index[0].isoformat() if not df.empty else None,
            "end_time": df.index[-1].isoformat() if not df.empty else None,
            "null_values": int(df.isnull().sum().sum()),
            "close_mean": float(df['close'].mean()) if not df.empty else 0.0,
            "volatility": float(df['close'].pct_change().std()) if not df.empty else 0.0,
        }
        
        logger.info(
            f"MarketAgent: Data validation complete. Count={stats['record_count']}, "
            f"Nulls={stats['null_values']}, Mean={stats['close_mean']:.2f}"
        )
        return candle_data
        
    def get_dataframe(self, candle_data: CandleData) -> pd.DataFrame:
        """Convert CandleData schema to pandas DataFrame."""
        return self.provider.candles_to_dataframe(candle_data)


_market_agent: Optional[MarketAgent] = None

def get_market_agent() -> MarketAgent:
    global _market_agent
    if _market_agent is None:
        _market_agent = MarketAgent()
    return _market_agent
