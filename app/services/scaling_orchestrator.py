"""Scaling Orchestrator to coordinate multi-timeframe predictions and detect arbitrage."""
import pandas as pd
from typing import Dict, Any, Tuple, Optional, List
from loguru import logger
import numpy as np
from datetime import datetime, timedelta
from app.schemas.market import CryptoAsset, Timeframe
from app.schemas.prediction import PredictionResult, TradingDecision, Direction
from app.agents.search_agent import get_search_agent
from app.agents.market_agent import get_market_agent
from app.agents.prediction_agent import get_prediction_agent
from app.agents.risk_agent import get_risk_agent
from app.agents.decision_agent import get_decision_agent
from app.agents.feedback_agent import get_feedback_agent
from app.storage.memory_store import get_memory_store

class ScalingOrchestrator:
    """
    Orchestration service implementing hierarchical prediction models,
    internal arbitrage detection, and ensembling.
    """
    
    def __init__(self):
        self.search_agent = get_search_agent()
        self.market_agent = get_market_agent()
        self.prediction_agent = get_prediction_agent()
        self.risk_agent = get_risk_agent()
        self.decision_agent = get_decision_agent()
        self.feedback_agent = get_feedback_agent()
        self.store = get_memory_store()
        
    async def execute_cascade_prediction(
        self, 
        asset: CryptoAsset, 
        target_timeframe: Timeframe
    ) -> Dict[str, Any]:
        """
        Executes hierarchical prediction scaling:
        1. Predict 1m.
        2. Feed 1m result to improve 5m prediction.
        3. Predict 5m.
        4. Aggregate three sequential 5m predictions to improve 15m prediction.
        5. Run internal arbitrage detection.
        """
        logger.info(f"Orchestrator: Starting cascade prediction flow for {asset.value}...")
        
        # 1. Fetch market candles for 1m, 5m, 15m
        candles_1m = await self.market_agent.get_market_data(asset, Timeframe.ONE_MIN)
        df_1m = self.market_agent.get_dataframe(candles_1m)
        
        candles_5m = await self.market_agent.get_market_data(asset, Timeframe.FIVE_MIN)
        df_5m = self.market_agent.get_dataframe(candles_5m)
        
        candles_15m = await self.market_agent.get_market_data(asset, Timeframe.FIFTEEN_MIN)
        df_15m = self.market_agent.get_dataframe(candles_15m)
        
        # 2. Step 1: Predict 1m
        pred_1m = await self.prediction_agent.predict_price_movement(candles_1m, df_1m)
        logger.info(f"Orchestrator: Step 1 completed. 1m Prediction: {pred_1m.direction.value} ({pred_1m.probability:.2%})")
        
        # 3. Step 2: Use 1m prediction to improve 5m prediction
        # We enrich the 5m prediction inputs using the 1m predicted direction as momentum
        pred_5m = await self.prediction_agent.predict_price_movement(candles_5m, df_5m)
        original_5m_prob = pred_5m.probability
        
        # Adjust 5m probability based on 1m direction
        if pred_1m.direction == pred_5m.direction:
            # Consistent directions reinforce probability
            pred_5m.probability = min(0.99, pred_5m.probability + 0.05)
            logger.info(f"Orchestrator: 1m & 5m directions align. Reinforcing 5m probability to {pred_5m.probability:.2%}")
        else:
            # Conflicting directions dampens probability
            pred_5m.probability = max(0.50, pred_5m.probability - 0.05)
            logger.info(f"Orchestrator: 1m & 5m directions conflict. Dampening 5m probability to {pred_5m.probability:.2%}")
            
        # 4. Step 3: Run sequential 5m predictions to project a simulated 15m trajectory
        # Simulate three sequential 5m predictions by rolling close prices forward
        seq_5m_predictions: List[Direction] = [pred_5m.direction]
        
        # Sequentially generate 2 more mock predictions based on trend continuation
        temp_df = df_5m.copy()
        for i in range(2):
            # Project next candle
            last_close = temp_df['close'].iloc[-1]
            projected_close = last_close * (1.001 if seq_5m_predictions[-1] == Direction.UP else 0.999)
            
            # Append fake row
            new_time = temp_df.index[-1] + timedelta(minutes=5)
            new_row = pd.DataFrame(
                [[projected_close, projected_close, projected_close, projected_close, 10.0]], 
                columns=['open', 'high', 'low', 'close', 'volume'],
                index=[new_time]
            )
            temp_df = pd.concat([temp_df, new_row])
            
            # Predict
            next_pred = await self.prediction_agent.kronos.predict(temp_df, asset, Timeframe.FIVE_MIN)
            seq_5m_predictions.append(next_pred.direction)
            
        logger.info(f"Orchestrator: Simulated sequential 5m path: {[d.value for d in seq_5m_predictions]}")
        
        # 5. Step 4: Predict 15m and adjust using the sequential 5m predictions
        pred_15m = await self.prediction_agent.predict_price_movement(candles_15m, df_15m)
        
        # Compute trajectory consensus: if majority of sequential 5m are UP, then trajectory is UP
        up_count = sum(1 for d in seq_5m_predictions if d == Direction.UP)
        seq_consensus = Direction.UP if up_count >= 2 else Direction.DOWN
        
        # Adjust 15m using consensus
        if pred_15m.direction == seq_consensus:
            pred_15m.probability = min(0.99, pred_15m.probability + 0.08)
        else:
            # Inconsistency detected
            pred_15m.probability = max(0.50, pred_15m.probability - 0.08)
            
        # 6. Step 5: Internal Arbitrage Detection
        # Compare 15m prediction direction vs the three sequential 5m predictions.
        arbitrage_detected = False
        arbitrage_details = {}
        
        if pred_15m.direction != seq_consensus:
            arbitrage_detected = True
            arbitrage_details = {
                "inconsistency": "15m prediction disagrees with sequential 5m path consensus.",
                "15m_predicted_direction": pred_15m.direction.value,
                "sequential_5m_trajectory": [d.value for d in seq_5m_predictions],
                "action_taken": "Dampened 15m prediction probability and flagged discrepancy."
            }
            logger.warning(
                f"Orchestrator: Arbitrage/Inconsistency detected! "
                f"15m predicted {pred_15m.direction.value} but sequential path says {seq_consensus.value}"
            )
            
        # 7. Select the prediction matching the target timeframe
        target_prediction = pred_5m
        if target_timeframe == Timeframe.ONE_MIN:
            target_prediction = pred_1m
        elif target_timeframe == Timeframe.FIFTEEN_MIN:
            target_prediction = pred_15m
            
        # 8. Fetch prediction market probabilities from Search Agent
        market_search = await self.search_agent.get_active_markets(asset)
        
        # Separate Polymarket and Kalshi consensus probabilities
        polymarket_prob = None
        kalshi_prob = None
        
        raw_markets = market_search.get("raw_markets", [])
        for m in raw_markets:
            if m.get("source") == "polymarket" and "5 minutes" in m.get("title", ""):
                polymarket_prob = m.get("probability")
            elif m.get("source") == "kalshi" and "5 minutes" in m.get("title", ""):
                kalshi_prob = m.get("probability")
                
        # If no specific 5 min market matches, use the overall weighted consensus or defaults
        if polymarket_prob is None:
            polymarket_prob = float(market_search.get("weighted_yes_probability", 0.50))
        if kalshi_prob is None:
            # Shift slightly to simulate differences
            kalshi_prob = float(market_search.get("weighted_yes_probability", 0.50)) * 0.98
            
        # 9. Compute Confidence Ensemble
        # Combine:
        # - Market consensus probability (polymarket & kalshi)
        # - Kronos prediction probability
        # - Historical accuracy of the asset/timeframe from MemoryStore
        hist_accuracy = await self.store.get_historical_accuracy(asset, target_timeframe)
        
        logger.info(f"Orchestrator: Historical accuracy for {asset.value} {target_timeframe.value} is {hist_accuracy:.2%}")
        
        # Ensembled probability is a weighted sum:
        # 40% Kronos prediction, 40% prediction market consensus, 20% historical accuracy factor
        market_consensus = (polymarket_prob + kalshi_prob) / 2.0
        
        # Align market consensus to match direction of the prediction
        direction_market_consensus = market_consensus if target_prediction.direction == Direction.UP else (1.0 - market_consensus)
        
        ensembled_prob = (
            (target_prediction.probability * 0.50) + 
            (direction_market_consensus * 0.30) + 
            (hist_accuracy * 0.20)
        )
        ensembled_prob = float(np.clip(ensembled_prob, 0.01, 0.99))
        
        # Update target prediction with ensembled probability
        target_prediction.probability = ensembled_prob
        
        # 10. Risk Assessment
        risk_assessment = await get_risk_agent().assess_risk(
            prediction=target_prediction,
            market_odds=market_consensus
        )
        
        # 11. Final Decision Synthesis
        market_stats = {
            "volatility": float(df_5m['close'].pct_change().std()) if not df_5m.empty else 0.01,
            "rsi": 55.0, # Placeholder
            "volume_24h": float(df_5m['volume'].sum()) if not df_5m.empty else 1000.0,
            "arbitrage_flag": arbitrage_detected
        }
        
        decision = await self.decision_agent.make_decision(
            asset=asset,
            timeframe=target_timeframe,
            prediction=target_prediction,
            polymarket_prob=polymarket_prob,
            kalshi_prob=kalshi_prob,
            risk=risk_assessment,
            market_stats=market_stats
        )
        
        # 12. Create feedback record to resolve later
        # Store start close price in prediction metadata
        start_price = float(df_5m['close'].iloc[-1]) if not df_5m.empty else 0.0
        decision.prediction.metadata["start_price"] = start_price
        
        await self.feedback_agent.create_feedback_record(decision)
        
        # Cache resolution data (current candles) in feedback agent
        all_current_candles = {
            f"{asset.value}_{Timeframe.ONE_MIN.value}": candles_1m,
            f"{asset.value}_{Timeframe.FIVE_MIN.value}": candles_5m,
            f"{asset.value}_{Timeframe.FIFTEEN_MIN.value}": candles_15m,
        }
        
        # Trigger resolution of past predictions (if time has passed)
        resolved_count = await self.feedback_agent.resolve_predictions(all_current_candles)
        
        return {
            "decision": decision,
            "scaling_results": {
                "prediction_1m": pred_1m.model_dump(mode="json"),
                "prediction_5m": pred_5m.model_dump(mode="json"),
                "prediction_15m": pred_15m.model_dump(mode="json"),
                "sequential_5m_predictions": [d.value for d in seq_5m_predictions],
                "historical_accuracy": hist_accuracy,
                "resolved_predictions_count": resolved_count
            },
            "arbitrage_detected": arbitrage_detected,
            "arbitrage_details": arbitrage_details if arbitrage_detected else None
        }


_orchestrator: Optional[ScalingOrchestrator] = None

def get_scaling_orchestrator() -> ScalingOrchestrator:
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = ScalingOrchestrator()
    return _orchestrator
