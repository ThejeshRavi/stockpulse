import os
import time
import random
import json
import logging

from datetime import datetime, timezone

import psycopg2
import redis

from yahoo_provider import YahooFinanceProvider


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

DATA_MODE = os.getenv("DATA_MODE", "mock").lower()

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

latest_event_times = {}
latest_minute_times = {}


# Database connection
def get_db_connection():
    return psycopg2.connect(**DB_CONFIG)


# Redis connection
redis_client = redis.Redis(
    host=REDIS_HOST,
    port=REDIS_PORT,
    decode_responses=True,
    socket_connect_timeout=5,
    socket_timeout=5
)


def load_previous_prices():
    """Restore previously generated mock prices."""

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
    """Generate simulated stock data."""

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
        "recorded_at": datetime.now(timezone.utc).isoformat(),
        "source": "mock"
    }


def save_to_postgres(stock_data):
    """Insert or update a historical stock observation."""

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
                    )

                    DO UPDATE SET
                        price = EXCLUDED.price,
                        volume = COALESCE(
                            EXCLUDED.volume,
                            stock_prices.volume
                        )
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
    """Cache and publish stock price events."""

    symbol = stock_data["symbol"]
    source = stock_data["source"]

    key = f"stock:{source}:{symbol}:latest"

    payload = json.dumps(stock_data)

    ttl = (
        259200
        if source == "yfinance"
        else max(FETCH_INTERVAL * 3, 60)
    )

    redis_client.set(
        key,
        payload,
        ex=ttl
    )

    subscribers = redis_client.publish(
        "stock_updates",
        payload
    )

    logger.info(
        "%s | Price: %.4f | Source: %s | Subscribers: %s",
        symbol,
        stock_data["price"],
        source,
        subscribers
    )


def ingest_stock_data():
    """Execute one simulated ingestion cycle."""

    for symbol in STOCK_SYMBOLS:

        try:
            stock_data = generate_stock_data(symbol)

            save_to_postgres(stock_data)
            save_to_redis(stock_data)

        except Exception:
            logger.exception(
                "Failed to process stock %s",
                symbol
            )


def run_mock_mode():
    """Continuously generate simulated market data."""

    load_previous_prices()

    while True:

        logger.info("Starting mock ingestion cycle")

        ingest_stock_data()

        logger.info(
            "Cycle completed. Waiting %s seconds.",
            FETCH_INTERVAL
        )

        time.sleep(FETCH_INTERVAL)


def backfill_history(provider):
    """Load recent historical data from Yahoo Finance."""

    for symbol in STOCK_SYMBOLS:

        try:
            observations = provider.fetch_history(symbol)

            observations.sort(
                key=lambda item: datetime.fromisoformat(
                    item["recorded_at"]
                )
            )

            for observation in observations:
                save_to_postgres(observation)

            if observations:
                latest = observations[-1]

                save_to_redis(latest)

                latest_event_times[symbol] = (
                    datetime.fromisoformat(
                        latest["recorded_at"]
                    )
                )

            logger.info(
                "%s | Historical observations loaded: %s",
                symbol,
                len(observations)
            )

        except Exception:
            logger.exception(
                "Historical data retrieval failed for %s",
                symbol
            )


def handle_live_event(stock_data):
    """Process an incoming Yahoo Finance price event."""

    try:
        symbol = stock_data["symbol"]

        event_time = datetime.fromisoformat(
            stock_data["recorded_at"]
        )

        previous_time = latest_event_times.get(symbol)

        # Ignore older events
        if previous_time and event_time < previous_time:
            return

        # Publish live price immediately
        save_to_redis(stock_data)

        latest_event_times[symbol] = event_time

        # Normalize the timestamp to a one-minute bucket
        minute = event_time.replace(
            second=0,
            microsecond=0
        )

        # Persist the first observation in each new minute
        if latest_minute_times.get(symbol) != minute:

            historical_data = stock_data.copy()

            historical_data["recorded_at"] = (
                minute.isoformat()
            )

            save_to_postgres(historical_data)

            latest_minute_times[symbol] = minute

    except Exception:
        logger.exception(
            "Failed to process live market event"
        )


def run_yfinance_mode():
    """Stream actual market prices from Yahoo Finance."""

    provider = YahooFinanceProvider(STOCK_SYMBOLS)

    retry_delay = 5

    while True:

        try:
            logger.info("Loading Yahoo Finance history")

            backfill_history(provider)

            logger.info(
                "Connecting to Yahoo Finance WebSocket"
            )

            provider.stream(handle_live_event)

            logger.warning(
                "Yahoo Finance WebSocket disconnected"
            )

        except Exception:
            logger.exception(
                "Yahoo Finance streaming error"
            )

        logger.info(
            "Reconnecting in %s seconds",
            retry_delay
        )

        time.sleep(retry_delay)

        retry_delay = min(retry_delay * 2, 60)


def main():

    if DATA_MODE not in {"mock", "yfinance"}:
        raise ValueError(
            "DATA_MODE must be mock or yfinance"
        )

    if FETCH_INTERVAL <= 0:
        raise ValueError(
            "FETCH_INTERVAL must be greater than zero"
        )

    unsupported = set(STOCK_SYMBOLS) - set(BASE_PRICES)

    if unsupported:
        raise ValueError(
            f"Unsupported stock symbols: {unsupported}"
        )

    logger.info("StockPulse ingestion worker started")
    logger.info("Data mode: %s", DATA_MODE)
    logger.info("Stocks: %s", STOCK_SYMBOLS)

    # Wait for PostgreSQL and Redis
    while True:

        try:
            connection = get_db_connection()
            connection.close()

            redis_client.ping()

            logger.info(
                "PostgreSQL and Redis connections established"
            )

            break

        except Exception:
            logger.exception(
                "Waiting for database and Redis"
            )

            time.sleep(5)

    if DATA_MODE == "mock":
        run_mock_mode()

    elif DATA_MODE == "yfinance":
        run_yfinance_mode()


if __name__ == "__main__":
    main()