from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health_endpoint():
    """Verify health check endpoint returns 200 and healthy status."""
    response = client.get("/health")
    assert response.status_code == 200
    json_data = response.json()
    assert json_data["status"] == "healthy"
    assert "agents_status" in json_data
    assert "uptime_seconds" in json_data

def test_root_endpoint():
    """Verify root endpoint is reachable."""
    response = client.get("/")
    assert response.status_code == 200
    assert "health" in response.json()

def test_predict_endpoint_btc():
    """Verify post prediction endpoint executes successfully."""
    response = client.post("/predict", json={
        "asset": "BTC",
        "timeframe": "5m",
        "include_scaling": True
    })
    assert response.status_code == 200
    json_data = response.json()
    assert json_data["success"] is True
    assert "decision" in json_data
    assert json_data["decision"]["asset"] == "BTC"
    assert "scaling_results" in json_data

def test_markets_endpoint():
    """Verify markets discovery endpoint."""
    response = client.get("/markets?asset=BTC")
    assert response.status_code == 200
    json_data = response.json()
    assert "polymarket" in json_data
    assert "kalshi" in json_data
    assert "total_markets" in json_data

def test_history_endpoint():
    """Verify history endpoint returns a list of decisions."""
    response = client.get("/history")
    assert response.status_code == 200
    json_data = response.json()
    assert "decisions" in json_data
    assert "total" in json_data
