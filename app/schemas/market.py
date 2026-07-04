from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from enum import Enum


class MarketSource(str, Enum):
    POLYMARKET = "polymarket"
    KALSHI = "kalshi"


class CryptoAsset(str, Enum):
    BTC = "BTC"
    ETH = "ETH"


class Timeframe(str, Enum):
    ONE_MIN = "1m"
    FIVE_MIN = "5m"
    FIFTEEN_MIN = "15m"


class PredictionMarket(BaseModel):
    """Represents a single prediction market."""
    market_id: str = Field(..., description="Unique market identifier")
    source: MarketSource = Field(..., description="Market source platform")
    asset: CryptoAsset = Field(..., description="Cryptocurrency asset")
    title: str = Field(..., description="Market title/question")
    probability: float = Field(..., ge=0.0, le=1.0, description="Current probability")
    yes_price: float = Field(..., ge=0.0, le=1.0, description="Yes token price")
    no_price: float = Field(..., ge=0.0, le=1.0, description="No token price")
    expiration: Optional[datetime] = Field(None, description="Market expiration time")
    liquidity: float = Field(default=0.0, ge=0.0, description="Available liquidity")
    confidence: float = Field(default=0.5, ge=0.0, le=1.0, description="Market confidence")
    volume: float = Field(default=0.0, ge=0.0, description="Trading volume")
    last_updated: datetime = Field(default_factory=datetime.utcnow)


class MarketSearchResult(BaseModel):
    """Result from searching prediction markets."""
    markets: List[PredictionMarket] = Field(default_factory=list)
    source: MarketSource
    query_time: datetime = Field(default_factory=datetime.utcnow)
    total_found: int = 0
    errors: List[str] = Field(default_factory=list)
