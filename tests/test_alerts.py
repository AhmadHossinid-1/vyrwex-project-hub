from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_create_and_list_alerts():
    # Create an alert
    alert_payload = {
        "symbol": "BTCUSDT",
        "target_price": 100000.0,
        "condition": "ABOVE"
    }
    create_res = client.post("/api/alerts", json=alert_payload)
    assert create_res.status_code == 200
    created = create_res.json()
    assert created["symbol"] == "BTCUSDT"
    assert created["condition"] == "ABOVE"
    assert created["target_price"] == 100000.0
    alert_id = created["id"]

    # List alerts
    list_res = client.get("/api/alerts")
    assert list_res.status_code == 200
    alerts = list_res.json()
    assert any(a["id"] == alert_id for a in alerts)

    # Delete alert
    del_res = client.delete(f"/api/alerts/{alert_id}")
    assert del_res.status_code == 200
    assert del_res.json()["status"] == "success"
