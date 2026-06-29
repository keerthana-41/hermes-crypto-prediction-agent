from pydantic_settings import BaseSettings
from pydantic import Field
from typing import List
import os
from dotenv import load_dotenv

load_dotenv()

class Settings(BaseSettings):
    # API Keys
    openrouter_api_key: str = Field(default='', env='OPENROUTER_API_KEY')
    apify_token: str = Field(default='', env='APIFY_TOKEN')
    polymarket_api: str = Field(default='https://gamma-api.polymarket.com', env='POLYMARKET_API')
    kalshi_api: str = Field(default='https://api.elections.kalshi.com/trade-api/v2', env='KALSHI_API')
    
    # Model
    openrouter_model: str = Field(default='meta-llama/llama-3-8b-instruct:free', env='OPENROUTER_MODEL')
    
    # Logging
    log_level: str = Field(default='INFO', env='LOG_LEVEL')
    
    # Risk
    max_risk_percent: float = Field(default=10.0, env='MAX_RISK_PERCENT')
    bankroll: float = Field(default=10000.0, env='BANKROLL')
    
    # Cache
    cache_ttl: int = Field(default=300, env='CACHE_TTL')
    
    # Rate Limiting  
    rate_limit_calls: int = Field(default=30, env='RATE_LIMIT_CALLS')
    rate_limit_period: int = Field(default=60, env='RATE_LIMIT_PERIOD')
    
    # Timeframes
    prediction_timeframes: str = Field(default='1m,5m,15m', env='PREDICTION_TIMEFRAMES')
    
    # Redis
    redis_url: str = Field(default='redis://localhost:6379', env='REDIS_URL')
    
    @property
    def timeframes_list(self) -> List[str]:
        return [t.strip() for t in self.prediction_timeframes.split(',')]
    
    model_config = {
        'env_file': '.env',
        'env_file_encoding': 'utf-8',
        'extra': 'ignore',
        'populate_by_name': True
    }

def get_settings() -> Settings:
    return Settings()
