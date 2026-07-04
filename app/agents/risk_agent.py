"""Risk Management Agent for position sizing and expected value calculation."""
from typing import Dict, Any, Optional
from loguru import logger
from app.agents.base import BaseHermesAgent
from app.schemas.prediction import RiskAssessment, PredictionResult

class RiskManagementAgent(BaseHermesAgent):
    """
    Risk Management Agent responsible for running Kelly Criterion,
    calculating trade expected value, assessing risk score,
    and clamping trade sizes to safe exposure limits.
    """
    
    def __init__(self):
        super().__init__(
            name="RiskManagementAgent",
            role="Risk Mitigation & Sizing",
            system_prompt=(
                "You are a conservative risk manager. Your objective is to apply "
                "the Kelly Criterion to compute optimal position sizes for prediction "
                "markets. You must check bankroll constraints, compute expected value, "
                "assign a risk score, and clamp sizes strictly to prevent ruin."
            )
        )
        
    async def assess_risk(
        self,
        prediction: PredictionResult,
        market_odds: float,  # Implied odds (e.g. Yes price 0.55)
    ) -> RiskAssessment:
        """
        Calculate sizing using Kelly Criterion: f* = (p * b - q) / b
        where:
        - p = probability of winning (prediction.probability)
        - b = net odds (1.0 / yes_price) - 1.0
        - q = probability of losing (1.0 - p)
        """
        logger.info(
            f"RiskManagementAgent: Assessing risk for {prediction.asset.value} "
            f"with probability {prediction.probability:.2%} and market price {market_odds:.2f}..."
        )
        
        bankroll = self.settings.bankroll
        max_exposure_pct = self.settings.max_risk_percent / 100.0  # e.g. 10% = 0.10
        
        # Calculate odds
        # If market Yes token is priced at 0.55, the payout on Yes resolving True is $1.00.
        # This implies standard decimal odds of 1.0 / 0.55 = 1.818.
        # Net decimal odds (b) is 1.818 - 1 = 0.818.
        yes_price = market_odds
        if yes_price <= 0.0 or yes_price >= 1.0:
            yes_price = 0.50 # Fallback
            
        b = (1.0 / yes_price) - 1.0
        p = prediction.probability
        q = 1.0 - p
        
        # Kelly % = (p * b - q) / b
        if b > 0:
            kelly_percent = (p * b - q) / b
        else:
            kelly_percent = 0.0
            
        # Expected Value = (p * profit) - (q * loss)
        # For $1 bet, profit is b, loss is 1.0
        expected_value = (p * b) - q
        
        # Clamping and sizing
        clamped = False
        final_kelly = max(0.0, kelly_percent)
        
        # Half-Kelly adjustment for safety
        final_kelly = final_kelly * 0.5
        
        if final_kelly > max_exposure_pct:
            final_kelly = max_exposure_pct
            clamped = True
            logger.info(f"RiskManagementAgent: Clamping position size to max exposure {max_exposure_pct:.2%}")
            
        recommended_size = final_kelly * bankroll
        
        # Calculate risk score 0 to 1
        # Risk is higher if prediction probability differs wildly from market probability,
        # or if volatility/estimated returns are highly unstable.
        odds_discrepancy = abs(p - yes_price)
        risk_score = min(1.0, max(0.0, 0.3 + (odds_discrepancy * 1.5)))
        
        # Max loss is the entire position size in binary options
        max_loss = recommended_size
        
        assessment = RiskAssessment(
            kelly_percent=round(kelly_percent, 4),
            recommended_position_size=round(recommended_size, 2),
            expected_value=round(expected_value, 4),
            risk_score=round(risk_score, 2),
            max_loss=round(max_loss, 2),
            bankroll=bankroll,
            clamped=clamped,
        )
        
        logger.info(
            f"RiskManagementAgent: Sizing determined. Position Size: ${assessment.recommended_position_size:.2f} "
            f"({final_kelly:.2%}), EV: {assessment.expected_value:.4f}, Clamped: {clamped}"
        )
        return assessment


_risk_agent: Optional[RiskManagementAgent] = None

def get_risk_agent() -> RiskManagementAgent:
    global _risk_agent
    if _risk_agent is None:
        _risk_agent = RiskManagementAgent()
    return _risk_agent
