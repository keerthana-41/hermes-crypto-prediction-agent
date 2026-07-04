from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum
from app.schemas.market import CryptoAsset, Timeframe


class Direction(str, Enum):
    UP = "UP"
    DOWN = "DOWN"


class Signal(str, Enum):
    BUY = "BUY"
    SELL = "SELL"
    SKIP = "SKIP"


class PredictionResult(BaseModel):
    """Result from the prediction agent."""
    asset: CryptoAsset
    timeframe: Timeframe
    direction: Direction
    probability: float = Field(..., ge=0.0, le=1.0)
    confidence: float = Field(..., ge=0.0, le=1.0)
    future_return_estimate: float = Field(default=0.0, description="Estimated future return percentage")
    model_name: str = Field(default="kronos")
    predicted_at: datetime = Field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class RiskAssessment(BaseModel):
    """Risk management output."""
    kelly_percent: float = Field(..., description="Kelly criterion percentage")
    recommended_position_size: float = Field(..., description="Recommended position size in dollars")
    expected_value: float = Field(..., description="Expected value of the trade")
    risk_score: float = Field(..., ge=0.0, le=1.0, description="Risk score 0-1")
    max_loss: float = Field(default=0.0)
    bankroll: float = Field(default=0.0)
    clamped: bool = Field(default=False, description="Whether Kelly was clamped")


class TradingDecision(BaseModel):
    """Final trading decision."""
    id: str = Field(..., description="Unique decision ID")
    asset: CryptoAsset
    timeframe: Timeframe
    signal: Signal
    direction: Direction
    prediction: PredictionResult
    risk: RiskAssessment
    market_probability: Optional[float] = None
    polymarket_probability: Optional[float] = None
    kalshi_probability: Optional[float] = None
    ensemble_confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    reasoning: str = Field(default="")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class FeedbackRecord(BaseModel):
    """Feedback record for a past prediction."""
    decision_id: str
    asset: CryptoAsset
    timeframe: Timeframe
    predicted_direction: Direction
    predicted_probability: float
    actual_direction: Optional[Direction] = None
    actual_return: Optional[float] = None
    was_correct: Optional[bool] = None
    resolved_at: Optional[datetime] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


class FeedbackMetrics(BaseModel):
    """Aggregated feedback metrics."""
    total_predictions: int = 0
    resolved_predictions: int = 0
    correct_predictions: int = 0
    accuracy: float = 0.0
    precision: float = 0.0
    recall: float = 0.0
    win_rate: float = 0.0
    average_return: float = 0.0
    expected_value: float = 0.0
    by_asset: Dict[str, Dict[str, Any]] = Field(default_factory=dict)
    by_timeframe: Dict[str, Dict[str, Any]] = Field(default_factory=dict)
