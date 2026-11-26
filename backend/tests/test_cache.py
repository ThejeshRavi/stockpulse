import json
from uuid import uuid4

from app.cache import redis_client


def test_redis_connection():

    assert redis_client.ping() is True


def test_redis_cache_operations():

    key = f"stockpulse:test:{uuid4().hex}"

    payload = {
        "symbol": "AAPL",
        "price": 250.50,
        "source": "mock"
    }

    try:

        redis_client.set(
            key,
            json.dumps(payload),
            ex=30
        )

        cached = redis_client.get(key)

        assert cached is not None

        result = json.loads(cached)

        assert result == payload

        assert redis_client.ttl(key) > 0

    finally:

        redis_client.delete(key)


def test_redis_pubsub():

    channel = f"stockpulse:test:{uuid4().hex}"

    with redis_client.pubsub() as pubsub:

        pubsub.subscribe(channel)

        confirmation = pubsub.get_message(
            timeout=5
        )

        assert confirmation is not None
        assert confirmation["type"] == "subscribe"

        redis_client.publish(
            channel,
            "test_message"
        )

        message = pubsub.get_message(
            timeout=5
        )

        assert message is not None
        assert message["type"] == "message"
        assert message["data"] == "test_message"