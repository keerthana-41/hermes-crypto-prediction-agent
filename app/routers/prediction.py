"""FastAPI router for prediction endpoints."""
from fastapi import APIRouter, HTTPException, Depends
from typing import Dict, Any, Optional
import time
from loguru import logger
from datetime import datetime

from app.schemas.api import (
    PredictRequest,
    PredictResponse,
    MarketsResponse,
    HistoryResponse,
    FeedbackResponse,
)
from app.schemas.market import CryptoAsset, Timeframe
from app.services.scaling_orchestrator import get_scaling_orchestrator, ScalingOrchestrator
from app.storage.memory_store import get_memory_store, MemoryStore
from app.agents.search_agent import get_search_agent, SearchAgent

router = APIRouter()

@router.post("/predict", response_model=PredictResponse)
async def predict(
    request: PredictRequest,
    orchestrator: ScalingOrchestrator = Depends(get_scaling_orchestrator),
) -> PredictResponse:
    """Run prediction cascade and get recommendation for the specified asset and timeframe."""
    start_time = time.time()
    try:
        logger.info(f"API: Received predict request for {request.asset.value} {request.timeframe.value}")
        
        result = await orchestrator.execute_cascade_prediction(
            asset=request.asset,
            target_timeframe=request.timeframe,
        )
        
        processing_time = (time.time() - start_time) * 1000
        
        return PredictResponse(
            success=True,
            decision=result["decision"],
            scaling_results=result["scaling_results"] if request.include_scaling else None,
            arbitrage_detected=result["arbitrage_detected"],
            arbitrage_details=result["arbitrage_details"],
            processing_time_ms=round(processing_time, 2),
        )
    except Exception as e:
        logger.exception("Error during prediction endpoint execution")
        processing_time = (time.time() - start_time) * 1000
        return PredictResponse(
            success=False,
            processing_time_ms=round(processing_time, 2),
            errors=[str(e)],
        )

@router.post("/predict/btc", response_model=PredictResponse)
async def predict_btc(
    timeframe: Timeframe = Timeframe.FIVE_MIN,
    orchestrator: ScalingOrchestrator = Depends(get_scaling_orchestrator),
) -> PredictResponse:
    """Convenience endpoint to predict Bitcoin."""
    request = PredictRequest(asset=CryptoAsset.BTC, timeframe=timeframe, include_scaling=True)
    return await predict(request, orchestrator)

@router.post("/predict/eth", response_model=PredictResponse)
async def predict_eth(
    timeframe: Timeframe = Timeframe.FIVE_MIN,
    orchestrator: ScalingOrchestrator = Depends(get_scaling_orchestrator),
) -> PredictResponse:
    """Convenience endpoint to predict Ethereum."""
    request = PredictRequest(asset=CryptoAsset.ETH, timeframe=timeframe, include_scaling=True)
    return await predict(request, orchestrator)

@router.get("/markets", response_model=MarketsResponse)
async def get_markets(
    asset: CryptoAsset = CryptoAsset.BTC,
    search_agent: SearchAgent = Depends(get_search_agent),
) -> MarketsResponse:
    """Get active prediction markets for an asset."""
    try:
        result = await search_agent.get_active_markets(asset)
        raw_markets = result.get("raw_markets", [])
        
        polymarket = [m for m in raw_markets if m.get("source") == "polymarket"]
        kalshi = [m for m in raw_markets if m.get("source") == "kalshi"]
        
        return MarketsResponse(
            polymarket=polymarket,
            kalshi=kalshi,
            total_markets=len(raw_markets),
        )
    except Exception as e:
        logger.exception("Error fetching markets")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/history", response_model=HistoryResponse)
async def get_history(
    asset: Optional[CryptoAsset] = None,
    limit: int = 100,
    store: MemoryStore = Depends(get_memory_store),
) -> HistoryResponse:
    """Get prediction/decision history."""
    try:
        decisions = await store.get_all_decisions(asset=asset, limit=limit)
        return HistoryResponse(
            decisions=decisions,
            total=len(decisions),
        )
    except Exception as e:
        logger.exception("Error fetching history")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/feedback", response_model=FeedbackResponse)
async def get_feedback(
    store: MemoryStore = Depends(get_memory_store),
) -> FeedbackResponse:
    """Get aggregated metrics and recent feedback logs."""
    try:
        metrics = await store.compute_metrics()
        recent_records = await store.get_all_feedback(limit=20)
        return FeedbackResponse(
            metrics=metrics,
            recent_records=recent_records,
        )
    except Exception as e:
        logger.exception("Error fetching feedback")
        raise HTTPException(status_code=500, detail=str(e))
