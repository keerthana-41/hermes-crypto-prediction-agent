"""Main FastAPI Application Entry Point."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from loguru import logger

from app.core.logging import setup_logging
from app.core.http_client import get_http_client
from app.config.settings import get_settings
from app.routers.prediction import router as prediction_router
from app.routers.health import router as health_router
from app.agents.prediction_agent import get_prediction_agent

# Initialize logging before FastAPI
setup_logging()

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Context manager for FastAPI startup and shutdown lifecycle events."""
    logger.info("Starting up Crypto Prediction Agents backend...")
    
    # 1. Warm up prediction model weights
    pred_agent = get_prediction_agent()
    await pred_agent.initialize()
    
    logger.info("Startup complete. Ready to receive requests.")
    yield
    
    logger.info("Shutting down application...")
    # 2. Clean up HTTP connections
    client = get_http_client()
    await client.close()
    logger.info("Shutdown complete.")

app = FastAPI(
    title="Crypto Prediction Agents API",
    description="Backend AI multi-agent prediction system using Hermes & Kronos",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS middleware config for frontend dashboard connectivity
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(health_router, tags=["System Health"])
app.include_router(prediction_router, tags=["Trading Engine"])

@app.get("/")
async def root():
    """Root route redirecting to documentation/health."""
    return {
        "message": "Welcome to Crypto Prediction Agents API",
        "health": "/health",
        "docs": "/docs"
    }
