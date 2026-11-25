
import os
import time
import random
import json
import logging

from datetime import datetime, timezone

import psycopg2
import redis


# Logging configuration
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger(__name__)


# Environment configuration
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "db"),
    "port": int(os.getenv("DB_PORT", "5432")),
    "database": os.getenv("POSTGRES_DB", "stockdb"),
    "user": os.getenv("POSTGRES_USER", "stockuser"),
    "password": os.environ["POSTGRES_PASSWORD"],
    "connect_timeout": 5
}

REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))

FETCH_INTERVAL = int(os.getenv("FETCH_INTERVAL", "60"))

DATA_MODE = os.getenv("DATA_MODE", "mock")

STOCK_SYMBOLS = [
    symbol.strip().upper()
    for symbol in os.getenv(
        "STOCK_SYMBOLS",
        "AAPL,MSFT,NVDA,TSLA,GOOGL"
    ).split(",")
    if symbol.strip()
]


# Simulated starting prices
BASE_PRICES = {
    "AAPL": 235.00,
    "MSFT": 425.00,
    "NVDA": 145.00,
    "TSLA": 320.00,
    "GOOGL": 175.00
}

current_prices = BASE_PRICES.copy()


def get_db_connection():
    return psycopg2.connect(**DB_CONFIG)


redis_client = redis.Redis(
    host=REDIS_HOST,
    port=REDIS_PORT,
    decode_responses=True,
    socket_connect_timeout=5,
    socket_timeout=5
)


def load_previous_prices():
    """Restore the latest simulated prices from PostgreSQL."""

    connection = get_db_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT DISTINCT ON (symbol)
                    symbol, price
                FROM stock_prices
                WHERE source = 'mock'
                ORDER BY symbol, recorded_at DESC
            """)

            for symbol, price in cursor.fetchall():
                current_prices[symbol] = float(price)

    finally:
        connection.close()


def generate_stock_data(symbol):
    """Generate a simulated stock price observation."""

    previous_price = current_prices[symbol]

    percentage_change = random.uniform(-0.005, 0.005)

    new_price = round(
        max(previous_price * (1 + percentage_change), 0.01),
        4
    )

    current_prices[symbol] = new_price

    return {
        "symbol": symbol,
        "price": new_price,
        "volume": random.randint(1000, 100000),
        "recorded_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "source": "mock"
    }


def save_to_postgres(stock_data):
    """Store historical stock observations."""

    connection = get_db_connection()

    try:
        with connection:
            with connection.cursor() as cursor:
                cursor.execute("""
                    INSERT INTO stock_prices (
                        symbol,
                        price,
                        volume,
                        recorded_at,
                        source
                    )
                    VALUES (%s, %s, %s, %s, %s)
                    ON CONFLICT (
                        symbol,
                        recorded_at,
                        source
                    ) DO NOTHING
                """, (
                    stock_data["symbol"],
                    stock_data["price"],
                    stock_data["volume"],
                    stock_data["recorded_at"],
                    stock_data["source"]
                ))

    finally:
        connection.close()


def save_to_redis(stock_data):
    """Cache the latest stock observation."""

    symbol = stock_data["symbol"]

    key = f"stock:{symbol}:latest"

    redis_client.set(
        key,
        json.dumps(stock_data),
        ex=max(FETCH_INTERVAL * 3, 60)
    )


def ingest_stock_data():
    """Execute one ingestion cycle."""

    for symbol in STOCK_SYMBOLS:

        try:
            stock_data = generate_stock_data(symbol)

            save_to_postgres(stock_data)

            save_to_redis(stock_data)

            logger.info(
                "%s | Price: %.4f | Volume: %s | Source: %s",
                symbol,
                stock_data["price"],
                stock_data["volume"],
                stock_data["source"]
            )

        except Exception:
            logger.exception(
                "Failed to process stock %s",
                symbol
            )


def main():

    if DATA_MODE != "mock":
        raise ValueError(
            "Only mock data mode is currently supported."
        )

    if FETCH_INTERVAL <= 0:
        raise ValueError(
            "FETCH_INTERVAL must be greater than zero."
        )

    unsupported = set(STOCK_SYMBOLS) - set(BASE_PRICES)

    if unsupported:
        raise ValueError(
            f"Unsupported stock symbols: {unsupported}"
        )

    logger.info("StockPulse ingestion worker started")
    logger.info("Data mode: %s", DATA_MODE)
    logger.info("Stocks: %s", STOCK_SYMBOLS)
    logger.info("Interval: %s seconds", FETCH_INTERVAL)

    # Retry initial connections if services are unavailable.
    while True:
        try:
            load_previous_prices()
            redis_client.ping()
            break

        except Exception:
            logger.exception("Waiting for database and Redis")
            time.sleep(5)

    while True:

        logger.info("Starting ingestion cycle")

        ingest_stock_data()


        logger.info(
            "Cycle completed. Waiting %s seconds.",
            FETCH_INTERVAL
        )

        time.sleep(FETCH_INTERVAL)


if __name__ == "__main__":
    main()
