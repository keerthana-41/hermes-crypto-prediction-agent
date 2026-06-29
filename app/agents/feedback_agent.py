"""Feedback Agent for monitoring predictions and optimizing agent prompts."""
import json
from typing import Dict, Any, List, Optional
from datetime import datetime
from loguru import logger
from app.agents.base import BaseHermesAgent
from app.schemas.prediction import TradingDecision, FeedbackRecord, Direction
from app.schemas.market import CryptoAsset, Timeframe
from app.schemas.candle import CandleData

class FeedbackAgent(BaseHermesAgent):
    """
    Feedback Agent responsible for resolving past predictions, computing performance
    metrics (Accuracy, Win Rate, Win/Loss Ratio), and dynamically adjusting agent prompts.
    """
    
    def __init__(self):
        super().__init__(
            name="FeedbackAgent",
            role="System Evaluation & Prompt Tuning",
            system_prompt=(
                "You are an expert system optimization agent. Your objective is "
                "to evaluate historical prediction outcomes, isolate failure modes, "
                "and generate optimized prompts for collaborating agents to prevent "
                "repeated mistakes and adapt to changing market structures."
            )
        )
        
    async def create_feedback_record(self, decision: TradingDecision) -> None:
        """Create a placeholder feedback record for a newly executed decision."""
        record = FeedbackRecord(
            decision_id=decision.id,
            asset=decision.asset,
            timeframe=decision.timeframe,
            predicted_direction=decision.direction,
            predicted_probability=decision.prediction.probability,
        )
        await self.store.store_feedback(record)
        logger.info(f"FeedbackAgent: Created feedback record for {decision.id}")
        
    async def resolve_predictions(self, current_candles: Dict[str, CandleData]) -> int:
        """
        Compare predicted directions to actual price actions using current candle close data.
        Returns the number of resolved predictions.
        """
        unresolved = await self.store.get_unresolved_feedback()
        if not unresolved:
            return 0
            
        resolved_count = 0
        logger.info(f"FeedbackAgent: Attempting to resolve {len(unresolved)} predictions...")
        
        for r in unresolved:
            # Retrieve the original decision to get prediction time
            decision = await self.store.get_decision(r.decision_id)
            if not decision:
                continue
                
            # Fetch relevant candles
            asset_key = f"{r.asset.value}_{r.timeframe.value}"
            if asset_key not in current_candles:
                continue
                
            candles = current_candles[asset_key].candles
            if not candles:
                continue
                
            # Filter candles after prediction time
            pred_time = decision.created_at
            post_candles = [c for c in candles if c.timestamp > pred_time]
            
            if not post_candles:
                # No data yet to resolve
                continue
                
            # Resolve using the latest close price compared to prediction start price
            # Find the starting price from the prediction metadata or candles
            start_price = decision.prediction.metadata.get("start_price")
            if not start_price:
                # Try to use close price of candle closest to prediction time
                start_price = decision.prediction.future_return_estimate # placeholder fallback
                # Better fallback:
                prior_candles = [c for c in candles if c.timestamp <= pred_time]
                if prior_candles:
                    start_price = prior_candles[-1].close
                else:
                    start_price = candles[0].close
                    
            end_price = post_candles[-1].close
            
            # Direction calculation
            actual_dir = Direction.UP if end_price > start_price else Direction.DOWN
            actual_return = (end_price - start_price) / start_price if start_price > 0 else 0.0
            
            was_correct = (r.predicted_direction == actual_dir)
            
            # Update record
            r.actual_direction = actual_dir
            r.actual_return = actual_return
            r.was_correct = was_correct
            r.resolved_at = datetime.utcnow()
            
            await self.store.store_feedback(r)
            resolved_count += 1
            logger.info(
                f"FeedbackAgent: Resolved prediction {r.decision_id}. "
                f"Start={start_price:.2f}, End={end_price:.2f}. "
                f"Predicted={r.predicted_direction.value}, Actual={actual_dir.value}. "
                f"Correct={was_correct}"
            )
            
        if resolved_count > 0:
            # Trigger self-improving prompt optimization loop
            await self._run_prompt_optimization()
            
        return resolved_count
        
    async def _run_prompt_optimization(self) -> None:
        """Analyze historical accuracy and optimize prompts for Decision and Prediction agents."""
        metrics = await self.store.compute_metrics()
        
        # Only run optimization if we have some data
        if metrics.resolved_predictions < 3:
            return
            
        logger.info(
            f"FeedbackAgent: Running system prompt optimization. Current Win Rate: {metrics.win_rate:.2%}"
        )
        
        # Compile recent feedback history
        feedback_list = await self.store.get_all_feedback(limit=20)
        history_summary = []
        for f in feedback_list:
            if f.was_correct is not None:
                history_summary.append({
                    "asset": f.asset.value,
                    "timeframe": f.timeframe.value,
                    "predicted_direction": f.predicted_direction.value,
                    "was_correct": f.was_correct,
                    "return": f.actual_return
                })
                
        user_prompt = (
            f"Current System Metrics:\n"
            f"- Total Resolved: {metrics.resolved_predictions}\n"
            f"- Accuracy/Win Rate: {metrics.accuracy:.2%}\n"
            f"- Average Return: {metrics.average_return:.4%}\n\n"
            f"Recent Performance Logs:\n"
            f"{json.dumps(history_summary, indent=2)}\n\n"
            "Analyze these results. Identify if specific assets or timeframes are underperforming. "
            "Suggest prompt modifications for 'DecisionAgent' and 'PredictionAgent' to improve "
            "consistencies. Output JSON with:\n"
            "1. 'DecisionAgent_adjusted_prompt': adjusted system prompt for DecisionAgent\n"
            "2. 'PredictionAgent_adjusted_prompt': adjusted system prompt for PredictionAgent\n"
            "3. 'reasoning': notes explaining your improvements"
        )
        
        schema = (
            "{\n"
            "  \"DecisionAgent_adjusted_prompt\": \"New system prompt text...\",\n"
            "  \"PredictionAgent_adjusted_prompt\": \"New system prompt text...\",\n"
            "  \"reasoning\": \"Notes on how to avoid high-volatility false breaks.\"\n"
            "}"
        )
        
        try:
            adjustments = await self.execute_task(user_prompt, schema_description=schema)
            
            # Store modifications in MemoryStore
            if "DecisionAgent_adjusted_prompt" in adjustments:
                await self.store.store_prompt_adjustment(
                    "DecisionAgent", adjustments["DecisionAgent_adjusted_prompt"]
                )
            if "PredictionAgent_adjusted_prompt" in adjustments:
                await self.store.store_prompt_adjustment(
                    "PredictionAgent", adjustments["PredictionAgent_adjusted_prompt"]
                )
                
            logger.info("FeedbackAgent: System prompts successfully optimized and stored.")
            
        except Exception as e:
            logger.error(f"FeedbackAgent: Failed to optimize prompts: {e}")


_feedback_agent: Optional[FeedbackAgent] = None

def get_feedback_agent() -> FeedbackAgent:
    global _feedback_agent
    if _feedback_agent is None:
        _feedback_agent = FeedbackAgent()
    return _feedback_agent
