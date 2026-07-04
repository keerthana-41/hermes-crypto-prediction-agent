"""Decision Agent for synthesizing predictions and generating final trading signals."""
import json
import uuid
from typing import Dict, Any, Optional, List
from loguru import logger
from app.agents.base import BaseHermesAgent
from app.schemas.market import CryptoAsset, Timeframe
from app.schemas.prediction import TradingDecision, PredictionResult, RiskAssessment, Signal, Direction

class DecisionAgent(BaseHermesAgent):
    """
    Decision Agent responsible for merging prediction data, prediction market prices,
    risk management metrics, and generating the final execution signal.
    """
    
    def __init__(self):
        super().__init__(
            name="DecisionAgent",
            role="Signal Synthesis & Decision",
            system_prompt=(
                "You are an elite crypto portfolio manager. Your job is to analyze "
                "predictions from the Kronos model, odds from Polymarket and Kalshi, "
                "and risk parameters. Synthesize these inputs and decide whether to BUY, "
                "SELL, or SKIP. Provide detailed structural reasoning explaining "
                "how the inputs align or conflict."
            )
        )
        
    async def make_decision(
        self,
        asset: CryptoAsset,
        timeframe: Timeframe,
        prediction: PredictionResult,
        polymarket_prob: Optional[float],
        kalshi_prob: Optional[float],
        risk: RiskAssessment,
        market_stats: Dict[str, Any]
    ) -> TradingDecision:
        """Synthesize all inputs into a final TradingDecision using LLM orchestration."""
        logger.info(f"DecisionAgent: Making trading decision for {asset.value} {timeframe.value}...")
        
        # Calculate ensemble consensus
        probs = [prediction.probability]
        if polymarket_prob is not None:
            probs.append(polymarket_prob)
        if kalshi_prob is not None:
            probs.append(kalshi_prob)
            
        ensemble_confidence = float(prediction.confidence)
        
        # Average probability
        avg_prob = sum(probs) / len(probs)
        
        # Assemble payload for LLM analysis
        decision_payload = {
            "asset": asset.value,
            "timeframe": timeframe.value,
            "kronos_prediction": {
                "direction": prediction.direction.value,
                "probability": prediction.probability,
                "confidence": prediction.confidence,
                "future_return_estimate": prediction.future_return_estimate
            },
            "market_probabilities": {
                "polymarket": polymarket_prob,
                "kalshi": kalshi_prob,
                "average_consensus": avg_prob
            },
            "risk_assessment": {
                "recommended_position_size": risk.recommended_position_size,
                "expected_value": risk.expected_value,
                "risk_score": risk.risk_score,
                "clamped": risk.clamped
            },
            "market_stats": market_stats
        }
        
        user_prompt = (
            f"Here is the synthesized market data:\n"
            f"{json.dumps(decision_payload, indent=2)}\n\n"
            "Analyze the discrepancies, expected value, and trend indicators. "
            "Output JSON with:\n"
            "1. 'signal': 'BUY', 'SELL', or 'SKIP'\n"
            "2. 'direction': 'UP' or 'DOWN'\n"
            "3. 'ensemble_confidence': consolidated confidence score (0 to 1)\n"
            "4. 'reasoning': a clear paragraph explanation of the decision"
        )
        
        schema = (
            "{\n"
            "  \"signal\": \"BUY\",\n"
            "  \"direction\": \"UP\",\n"
            "  \"ensemble_confidence\": 0.78,\n"
            "  \"reasoning\": \"Detailed rationale here...\"\n"
            "}"
        )
        
        decision_id = f"dec-{uuid.uuid4().hex[:12]}"
        
        try:
            llm_decision = await self.execute_task(user_prompt, schema_description=schema)
            
            # Map LLM outputs to Pydantic schemas
            signal_val = Signal(llm_decision.get("signal", "SKIP"))
            direction_val = Direction(llm_decision.get("direction", prediction.direction.value))
            ensemble_conf_val = float(llm_decision.get("ensemble_confidence", ensemble_confidence))
            reasoning_val = llm_decision.get("reasoning", "LLM reasoning failed. Defaulting to SKIP.")
            
            decision = TradingDecision(
                id=decision_id,
                asset=asset,
                timeframe=timeframe,
                signal=signal_val,
                direction=direction_val,
                prediction=prediction,
                risk=risk,
                market_probability=avg_prob,
                polymarket_probability=polymarket_prob,
                kalshi_probability=kalshi_prob,
                ensemble_confidence=ensemble_conf_val,
                reasoning=reasoning_val
            )
            
        except Exception as e:
            logger.error(f"DecisionAgent error: {e}. Defaulting to SKIP.")
            decision = TradingDecision(
                id=decision_id,
                asset=asset,
                timeframe=timeframe,
                signal=Signal.SKIP,
                direction=prediction.direction,
                prediction=prediction,
                risk=risk,
                market_probability=avg_prob,
                polymarket_probability=polymarket_prob,
                kalshi_probability=kalshi_prob,
                ensemble_confidence=0.5,
                reasoning=f"Error occurred in DecisionAgent: {str(e)}. Signal defaulted to SKIP."
            )
            
        # Store the decision in MemoryStore for feedback agent
        await self.store.store_decision(decision)
        logger.info(f"DecisionAgent: Completed. Signal={decision.signal.value}, ID={decision.id}")
        return decision


_decision_agent: Optional[DecisionAgent] = None

def get_decision_agent() -> DecisionAgent:
    global _decision_agent
    if _decision_agent is None:
        _decision_agent = DecisionAgent()
    return _decision_agent
