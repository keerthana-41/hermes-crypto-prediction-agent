"""In-memory storage for predictions, decisions, and feedback records."""
import asyncio
from typing import Any, Dict, List, Optional
from datetime import datetime
from collections import defaultdict
from loguru import logger
from app.schemas.prediction import (
    TradingDecision,
    FeedbackRecord,
    FeedbackMetrics,
    Direction,
)
from app.schemas.market import CryptoAsset, Timeframe


class MemoryStore:
    """Thread-safe in-memory store for all prediction data."""
    
    def __init__(self):
        self._decisions: Dict[str, TradingDecision] = {}
        self._feedback: Dict[str, FeedbackRecord] = {}
        self._lock = asyncio.Lock()
        self._prompt_adjustments: Dict[str, str] = {}
        logger.info("MemoryStore initialized")
    
    # --- Decision Storage ---
    
    async def store_decision(self, decision: TradingDecision) -> None:
        """Store a trading decision."""
        async with self._lock:
            self._decisions[decision.id] = decision
            logger.debug(f"Stored decision: {decision.id}")
    
    async def get_decision(self, decision_id: str) -> Optional[TradingDecision]:
        """Retrieve a decision by ID."""
        async with self._lock:
            return self._decisions.get(decision_id)
    
    async def get_all_decisions(
        self,
        asset: Optional[CryptoAsset] = None,
        limit: int = 100,
    ) -> List[TradingDecision]:
        """Get all decisions, optionally filtered by asset."""
        async with self._lock:
            decisions = list(self._decisions.values())
            if asset:
                decisions = [d for d in decisions if d.asset == asset]
            decisions.sort(key=lambda d: d.created_at, reverse=True)
            return decisions[:limit]
    
    async def get_recent_decisions(
        self, count: int = 10
    ) -> List[TradingDecision]:
        """Get the most recent decisions."""
        return await self.get_all_decisions(limit=count)
    
    # --- Feedback Storage ---
    
    async def store_feedback(self, record: FeedbackRecord) -> None:
        """Store a feedback record."""
        async with self._lock:
            self._feedback[record.decision_id] = record
            logger.debug(f"Stored feedback for decision: {record.decision_id}")
    
    async def get_feedback(self, decision_id: str) -> Optional[FeedbackRecord]:
        """Get feedback for a specific decision."""
        async with self._lock:
            return self._feedback.get(decision_id)
    
    async def get_all_feedback(
        self, limit: int = 100
    ) -> List[FeedbackRecord]:
        """Get all feedback records."""
        async with self._lock:
            records = list(self._feedback.values())
            records.sort(key=lambda r: r.created_at, reverse=True)
            return records[:limit]
    
    async def get_unresolved_feedback(self) -> List[FeedbackRecord]:
        """Get feedback records that haven't been resolved yet."""
        async with self._lock:
            return [
                r for r in self._feedback.values()
                if r.actual_direction is None
            ]
    
    # --- Metrics Calculation ---
    
    async def compute_metrics(self) -> FeedbackMetrics:
        """Compute aggregated feedback metrics."""
        async with self._lock:
            records = list(self._feedback.values())
        
        total = len(records)
        resolved = [r for r in records if r.was_correct is not None]
        correct = [r for r in resolved if r.was_correct]
        
        # Per-asset and per-timeframe breakdown
        by_asset: Dict[str, Dict[str, Any]] = defaultdict(lambda: {
            "total": 0, "correct": 0, "accuracy": 0.0
        })
        by_timeframe: Dict[str, Dict[str, Any]] = defaultdict(lambda: {
            "total": 0, "correct": 0, "accuracy": 0.0
        })
        
        returns: List[float] = []
        
        for r in resolved:
            asset_key = r.asset.value
            tf_key = r.timeframe.value
            
            by_asset[asset_key]["total"] += 1
            by_timeframe[tf_key]["total"] += 1
            
            if r.was_correct:
                by_asset[asset_key]["correct"] += 1
                by_timeframe[tf_key]["correct"] += 1
            
            if r.actual_return is not None:
                returns.append(r.actual_return)
        
        # Calculate accuracy per group
        for group in [by_asset, by_timeframe]:
            for key in group:
                t = group[key]["total"]
                c = group[key]["correct"]
                group[key]["accuracy"] = round(c / t, 4) if t > 0 else 0.0
        
        # Calculate main metrics
        n_resolved = len(resolved)
        n_correct = len(correct)
        
        # Precision: correct UP predictions / total UP predictions
        up_predicted = [r for r in resolved if r.predicted_direction == Direction.UP]
        up_correct = [r for r in up_predicted if r.was_correct]
        precision = len(up_correct) / len(up_predicted) if up_predicted else 0.0
        
        # Recall: correct UP predictions / actual UP outcomes
        actual_up = [r for r in resolved if r.actual_direction == Direction.UP]
        recall_correct = [
            r for r in actual_up
            if r.predicted_direction == Direction.UP and r.was_correct
        ]
        recall = len(recall_correct) / len(actual_up) if actual_up else 0.0
        
        avg_return = sum(returns) / len(returns) if returns else 0.0
        
        return FeedbackMetrics(
            total_predictions=total,
            resolved_predictions=n_resolved,
            correct_predictions=n_correct,
            accuracy=round(n_correct / n_resolved, 4) if n_resolved > 0 else 0.0,
            precision=round(precision, 4),
            recall=round(recall, 4),
            win_rate=round(n_correct / n_resolved, 4) if n_resolved > 0 else 0.0,
            average_return=round(avg_return, 6),
            expected_value=round(avg_return * (n_correct / n_resolved), 6) if n_resolved > 0 else 0.0,
            by_asset=dict(by_asset),
            by_timeframe=dict(by_timeframe),
        )
    
    # --- Prompt Adjustments ---
    
    async def store_prompt_adjustment(self, agent_name: str, adjustment: str) -> None:
        """Store a prompt adjustment for dynamic improvement."""
        async with self._lock:
            self._prompt_adjustments[agent_name] = adjustment
    
    async def get_prompt_adjustment(self, agent_name: str) -> Optional[str]:
        """Get the latest prompt adjustment for an agent."""
        async with self._lock:
            return self._prompt_adjustments.get(agent_name)
    
    # --- Utility ---
    
    async def get_historical_accuracy(
        self, asset: CryptoAsset, timeframe: Timeframe
    ) -> float:
        """Get historical accuracy for a specific asset/timeframe combo."""
        async with self._lock:
            relevant = [
                r for r in self._feedback.values()
                if r.asset == asset
                and r.timeframe == timeframe
                and r.was_correct is not None
            ]
        
        if not relevant:
            return 0.5  # Default when no history
        
        correct = sum(1 for r in relevant if r.was_correct)
        return correct / len(relevant)


_store_instance: Optional[MemoryStore] = None

def get_memory_store() -> MemoryStore:
    global _store_instance
    if _store_instance is None:
        _store_instance = MemoryStore()
    return _store_instance
