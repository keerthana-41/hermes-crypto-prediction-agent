import pytest
from app.schemas.market import CryptoAsset, Timeframe
from app.schemas.prediction import PredictionResult, Direction
from app.agents.risk_agent import get_risk_agent

@pytest.mark.asyncio
async def test_kelly_calculation():
    """Verify Kelly Criterion sizing, clamping and expected values."""
    risk_agent = get_risk_agent()
    
    # 1. Test standard case: Prob = 60%, yes_price = 0.50 (decimal odds = 2.0, net odds = 1.0)
    # Kelly = (p*b - q)/b = (0.60*1.0 - 0.40)/1.0 = 0.20 (20%)
    # Half-Kelly = 10%
    prediction = PredictionResult(
        asset=CryptoAsset.BTC,
        timeframe=Timeframe.FIVE_MIN,
        direction=Direction.UP,
        probability=0.60,
        confidence=0.80,
    )
    
    assessment = await risk_agent.assess_risk(prediction, market_odds=0.50)
    
    assert assessment.kelly_percent == 0.20
    assert assessment.recommended_position_size == 1000.0  # 10% of $10,000 bankroll
    assert assessment.expected_value == 0.20
    assert assessment.clamped is False
    
    # 2. Test clamping: Prob = 85%, yes_price = 0.40 (net odds = 1.5)
    # Kelly = (0.85*1.5 - 0.15)/1.5 = (1.275 - 0.15)/1.5 = 0.75 (75%)
    # Half-Kelly = 37.5%
    # Clamped to settings max risk (10%)
    prediction_clamp = PredictionResult(
        asset=CryptoAsset.BTC,
        timeframe=Timeframe.FIVE_MIN,
        direction=Direction.UP,
        probability=0.85,
        confidence=0.90,
    )
    
    assessment_clamp = await risk_agent.assess_risk(prediction_clamp, market_odds=0.40)
    assert assessment_clamp.clamped is True
    assert assessment_clamp.recommended_position_size == 1000.0  # 10% of 10k
