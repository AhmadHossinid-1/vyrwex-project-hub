from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "online"

def test_list_tickers():
    response = client.get("/api/markets/tickers")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 4
    symbols = [item["symbol"] for item in data]
    assert "BTCUSDT" in symbols
    assert "ETHUSDT" in symbols
    assert "TONUSDT" in symbols

def test_read_single_ticker():
    response = client.get("/api/markets/ticker/BTCUSDT")
    assert response.status_code == 200
    data = response.json()
    assert data["symbol"] == "BTCUSDT"
    assert data["price"] > 0
    assert len(data["sparkline"]) > 0

def test_technical_signals():
    response = client.get("/api/markets/signals/BTCUSDT")
    assert response.status_code == 200
    data = response.json()
    assert "rsi" in data
    assert "macd_signal" in data
    assert data["overall_signal"] in ["STRONG_BUY", "BUY", "NEUTRAL", "SELL", "STRONG_SELL"]
    assert data["support"] < data["resistance"]
