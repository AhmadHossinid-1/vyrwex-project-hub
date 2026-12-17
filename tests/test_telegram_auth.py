from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_telegram_auth_direct():
    payload = {
        "telegram_id": 123456789,
        "username": "test_trader_bot",
        "first_name": "تست تریدر"
    }
    response = client.post("/api/auth/telegram", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["telegram_id"] == 123456789
    assert data["demo_balance"] == 10000.0

def test_telegram_auth_with_init_data():
    init_data_str = "query_id=AAHdF6IQAAAAAN0XohD9&user=%7B%22id%22%3A777888999%2C%22first_name%22%3A%22Ali%22%2C%22username%22%3A%22ali_trader%22%7D&auth_date=1620000000&hash=mockhash"
    payload = {"init_data": init_data_str}
    response = client.post("/api/auth/telegram", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["telegram_id"] == 777888999
    assert data["first_name"] == "Ali"
