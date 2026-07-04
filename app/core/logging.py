import sys
import os
from loguru import logger
from app.config.settings import get_settings

def setup_logging() -> None:
    settings = get_settings()
    logger.remove()
    
    # Ensure logs dir exists
    os.makedirs("logs", exist_ok=True)
    
    # Console handler
    logger.add(
        sys.stderr,
        level=settings.log_level,
        format="<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
        colorize=True,
        backtrace=True,
        diagnose=True,
    )
    
    # File handler with rotation
    logger.add(
        "logs/crypto_agent.log",
        level="DEBUG",
        format="{time:YYYY-MM-DD HH:mm:ss.SSS} | {level: <8} | {name}:{function}:{line} - {message}",
        rotation="100 MB",
        retention="30 days",
        compression="gz",
        serialize=False,
    )
    
    # JSON structured log for production
    logger.add(
        "logs/crypto_agent_structured.jsonl",
        level="INFO",
        serialize=True,
        rotation="100 MB",
        retention="30 days",
    )
    
    logger.info("Logging initialized", log_level=settings.log_level)
