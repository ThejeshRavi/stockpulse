import os
import json

import redis


DATA_MODE = os.getenv("DATA_MODE", "mock").lower()

FETCH_INTERVAL = int(
    os.getenv("FETCH_INTERVAL", "60")
)

redis_client = redis.Redis(
    host=os.getenv("REDIS_HOST", "redis"),
    port=int(os.getenv("REDIS_PORT", "6379")),
    decode_responses=True,
    socket_connect_timeout=2,
    socket_timeout=2
)

CACHE_TTL = (
    259200
    if DATA_MODE == "yfinance"
    else max(FETCH_INTERVAL * 3, 60)
)


def get_cached_price(symbol):

    try:
        key = f"stock:{DATA_MODE}:{symbol}:latest"

        cached = redis_client.get(key)

        if cached:
            return json.loads(cached)

        return None

    except (redis.RedisError, ValueError):
        return None


def cache_price(symbol, stock_data):

    try:
        key = f"stock:{DATA_MODE}:{symbol}:latest"

        redis_client.set(
            key,
            json.dumps(stock_data),
            ex=CACHE_TTL
        )

    except redis.RedisError:
        pass