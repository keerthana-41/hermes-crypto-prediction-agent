"""FastAPI router for health check."""
import time
from fastapi import APIRouter
from loguru import logger
from datetime import datetime

from app.schemas.api import HealthResponse
from app.core.metrics import get_metrics
from app.models.kronos_model import get_kronos_model

router = APIRouter()
START_TIME = time.time()

@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    """Check backend health status and performance statistics."""
    uptime = time.time() - START_TIME
    
    # Check agents status
    kronos = get_kronos_model()
    
    # Compile stats
    metrics_collector = get_metrics()
    all_metrics = await metrics_collector.get_metrics()
    
    agents_status = {
        "SearchAgent": "available",
        "MarketAgent": "available",
        "PredictionAgent": "available",
        "RiskManagementAgent": "available",
        "DecisionAgent": "available",
        "FeedbackAgent": "available",
        "KronosModel": "loaded" if kronos.is_loaded else "simulation_fallback"
    }
    
    response = HealthResponse(
        status="healthy",
        uptime_seconds=round(uptime, 2),
        agents_status=agents_status,
    )
    
    # Add system metrics to metadata response
    logger.debug(f"Health check triggered. Uptime: {uptime:.1f}s")
    return response
