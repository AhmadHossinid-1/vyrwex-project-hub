from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_get_portfolio():
    response = client.get("/api/trading/portfolio")
    assert response.status_code == 200
    data = response.json()
    assert "demo_balance" in data
    assert "total_equity" in data
    assert "positions" in data
    assert data["demo_balance"] >= 0

def test_order_execution_and_close():
    # Place a BUY order for TONUSDT
    order_payload = {
        "symbol": "TONUSDT",
        "side": "BUY",
        "amount": 10.0,
        "leverage": 5
    }
    response = client.post("/api/trading/order", json=order_payload)
    assert response.status_code == 200
    pos_data = response.json()
    assert pos_data["symbol"] == "TONUSDT"
    assert pos_data["side"] == "BUY"
    pos_id = pos_data["id"]

    # Check portfolio reflects position
    port_res = client.get("/api/trading/portfolio")
    assert port_res.status_code == 200
    assert port_res.json()["open_positions_count"] >= 1

    # Close the position
    close_res = client.post(f"/api/trading/positions/{pos_id}/close")
    assert close_res.status_code == 200
    assert "total_equity" in close_res.json()

def test_order_insufficient_balance():
    # Try placing an order that exceeds demo balance
    huge_order = {
        "symbol": "BTCUSDT",
        "side": "BUY",
        "amount": 1000.0,
        "leverage": 1
    }
    response = client.post("/api/trading/order", json=huge_order)
    assert response.status_code == 400

def test_reset_demo_balance():
    response = client.post("/api/trading/reset-balance")
    assert response.status_code == 200
    assert response.json()["balance"] == 10000.0
