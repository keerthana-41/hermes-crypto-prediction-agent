from pydantic import BaseModel, Field
from typing import List
from datetime import datetime
from app.schemas.market import CryptoAsset, Timeframe


class OHLCVCandle(BaseModel):
    """Single OHLCV candle."""
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float


class CandleData(BaseModel):
    """Collection of OHLCV candles for an asset."""
    asset: CryptoAsset
    timeframe: Timeframe
    candles: List[OHLCVCandle] = Field(default_factory=list)
    source: str = "binance"
    fetched_at: datetime = Field(default_factory=datetime.utcnow)
    count: int = 0
    
    def model_post_init(self, __context) -> None:
        self.count = len(self.candles)
