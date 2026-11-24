import os
import json
import logging

import redis


logger = logging.getLogger(__name__)


redis_client = redis.Redis(
    host=os.getenv("REDIS_HOST", "redis"),
    port=int(os.getenv("REDIS_PORT", "6379")),
    decode_responses=True,
    socket_connect_timeout=2,
    socket_timeout=2
)


CACHE_TTL = max(
    int(os.getenv("FETCH_INTERVAL", "60")) * 3,
    60
)


def get_cached_price(symbol):

    try:
        key = f"stock:{symbol}:latest"

        data = redis_client.get(key)

        if data:
            return json.loads(data)

        return None

    except (redis.RedisError, ValueError):

        logger.warning(
            "Redis cache read failed for %s",
            symbol
        )

        return None


def cache_price(symbol, data):

    try:
        key = f"stock:{symbol}:latest"

        redis_client.set(
            key,
            json.dumps(data),
            ex=CACHE_TTL
        )

    except redis.RedisError:

        logger.warning(
            "Redis cache write failed for %s",
            symbol
        )