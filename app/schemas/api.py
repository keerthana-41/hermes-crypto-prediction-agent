from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from app.schemas.market import CryptoAsset, Timeframe
from app.schemas.prediction import TradingDecision, FeedbackMetrics, FeedbackRecord


class PredictRequest(BaseModel):
    """Request body for prediction endpoint."""
    asset: CryptoAsset = Field(default=CryptoAsset.BTC)
    timeframe: Timeframe = Field(default=Timeframe.FIVE_MIN)
    include_scaling: bool = Field(default=True, description="Include multi-timeframe scaling")


class PredictResponse(BaseModel):
    """Response from prediction endpoint."""
    success: bool = True
    decision: Optional[TradingDecision] = None
    scaling_results: Optional[Dict[str, Any]] = None
    arbitrage_detected: bool = False
    arbitrage_details: Optional[Dict[str, Any]] = None
    processing_time_ms: float = 0.0
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    errors: List[str] = Field(default_factory=list)


class MarketsResponse(BaseModel):
    """Response from markets endpoint."""
    polymarket: List[Dict[str, Any]] = Field(default_factory=list)
    kalshi: List[Dict[str, Any]] = Field(default_factory=list)
    total_markets: int = 0
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class HistoryResponse(BaseModel):
    """Response from history endpoint."""
    decisions: List[TradingDecision] = Field(default_factory=list)
    total: int = 0
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class FeedbackResponse(BaseModel):
    """Response from feedback endpoint."""
    metrics: FeedbackMetrics
    recent_records: List[FeedbackRecord] = Field(default_factory=list)
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class HealthResponse(BaseModel):
    """Health check response."""
    status: str = "healthy"
    version: str = "1.0.0"
    uptime_seconds: float = 0.0
    agents_status: Dict[str, str] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=datetime.utcnow)
