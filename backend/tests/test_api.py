import os

import pytest
from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)

DATA_MODE = os.getenv("DATA_MODE", "mock").lower()


def test_root_endpoint():

    response = client.get("/")

    assert response.status_code == 200

    data = response.json()

    assert data["application"] == "StockPulse"
    assert data["status"] == "running"
    assert data["data_mode"] == DATA_MODE


def test_health_endpoint():

    response = client.get("/health")

    assert response.status_code == 200

    data = response.json()

    assert data["database"] == "healthy"
    assert data["redis"] == "healthy"


def test_get_stocks():

    response = client.get("/api/stocks")

    assert response.status_code == 200

    stocks = response.json()

    assert isinstance(stocks, list)
    assert len(stocks) >= 5


def test_stock_symbols():

    response = client.get("/api/stocks")

    assert response.status_code == 200

    symbols = {
        stock["symbol"]
        for stock in response.json()
    }

    expected = {
        "AAPL", "MSFT", "NVDA", "TSLA", "GOOGL"
    }

    assert expected.issubset(symbols)


def test_invalid_stock():

    response = client.get(
        "/api/stocks/INVALID/latest"
    )

    assert response.status_code == 404


def test_latest_prices():

    response = client.get("/api/stocks/latest")

    assert response.status_code == 200

    prices = response.json()

    assert isinstance(prices, list)
    assert len(prices) > 0

    for stock in prices:

        assert stock["price"] > 0
        assert stock["source"] == DATA_MODE
        assert "recorded_at" in stock


def test_stock_history():

    response = client.get(
        "/api/stocks/AAPL/history?limit=10"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["symbol"] == "AAPL"
    assert 0 < data["count"] <= 10

    for stock in data["data"]:
        assert stock["source"] == DATA_MODE


@pytest.mark.parametrize("limit", [0, -1, 1001])
def test_invalid_history_limit(limit):

    response = client.get(
        f"/api/stocks/AAPL/history?limit={limit}"
    )

    assert response.status_code == 422