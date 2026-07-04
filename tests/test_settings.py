import os
from app.config.settings import get_settings

def test_settings_load():
    """Verify settings defaults are populated correctly."""
    settings = get_settings()
    assert settings.log_level in ["INFO", "DEBUG", "WARNING", "ERROR"]
    assert settings.max_risk_percent > 0
    assert settings.bankroll > 0
    assert "1m" in settings.timeframes_list
    assert "5m" in settings.timeframes_list
    assert "15m" in settings.timeframes_list
