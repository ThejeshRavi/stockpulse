import os
import json
import asyncio
import logging

import redis.asyncio as redis

from fastapi import (
    APIRouter,
    WebSocket,
    WebSocketDisconnect
)


logger = logging.getLogger(__name__)

router = APIRouter()

CHANNEL = "stock_updates"


@router.websocket("/ws/stocks")
async def stock_websocket(websocket: WebSocket):

    await websocket.accept()

    client = redis.Redis(
        host=os.getenv("REDIS_HOST", "redis"),
        port=int(os.getenv("REDIS_PORT", "6379")),
        decode_responses=True,
        socket_connect_timeout=5
    )

    pubsub = client.pubsub()

    logger.info("WebSocket client connected")

    async def send_updates():

        await pubsub.subscribe(CHANNEL)

        await websocket.send_json({
            "type": "connected",
            "message": "Subscribed to stock updates"
        })

        async for message in pubsub.listen():

            if message["type"] != "message":
                continue

            try:
                payload = json.loads(message["data"])

            except (ValueError, TypeError):
                continue

            if payload.get("source") != os.getenv(
                "DATA_MODE", "mock"
            ).lower():
                continue

            await websocket.send_json({
                "type": "stock_update",
                "data": payload
            })

    async def receive_messages():

        while True:

            message = await websocket.receive_text()

            if message == "ping":
                await websocket.send_json({
                    "type": "pong"
                })

    tasks = [
        asyncio.create_task(send_updates()),
        asyncio.create_task(receive_messages())
    ]

    try:

        done, pending = await asyncio.wait(
            tasks,
            return_when=asyncio.FIRST_COMPLETED
        )

        for task in done:
            task.result()

    except WebSocketDisconnect:

        logger.info("WebSocket client disconnected")

    except Exception:

        logger.exception("WebSocket connection error")

        try:
            await websocket.close(code=1011)
        except Exception:
            pass

    finally:

        for task in tasks:
            task.cancel()

        await asyncio.gather(
            *tasks,
            return_exceptions=True
        )

        await pubsub.aclose()
        await client.aclose()

        logger.info("WebSocket resources released")