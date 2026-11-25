import os
import logging

from fastapi import FastAPI
from fastapi.responses import JSONResponse

from sqlalchemy import text

from app.database import engine
from app.cache import redis_client

from app.routes.stocks import (
    router as stocks_router
)

from app.routes.analytics import (
    router as analytics_router
)

from app.routes.websocket import (
    router as websocket_router
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)


app = FastAPI(
    title="StockPulse API",
    description=(
        "Stock Market Analytics Platform "
        "- Simulated Data"
    ),
    version="0.2.0"
)


app.include_router(stocks_router)
app.include_router(analytics_router)
app.include_router(websocket_router)

@app.get("/")
def root():

    return {
        "application": "StockPulse",
        "version": "0.2.0",
        "status": "running",
        "data_mode": os.getenv("DATA_MODE", "mock").lower()
    }


@app.get("/health")
def health_check():

    database_status = "healthy"
    redis_status = "healthy"

    try:
        with engine.connect() as connection:
            connection.execute(
                text("SELECT 1")
            )

    except Exception:
        database_status = "unhealthy"

    try:
        redis_client.ping()

    except Exception:
        redis_status = "unhealthy"

    if database_status == "unhealthy":
        status = "unhealthy"
        status_code = 503

    elif redis_status == "unhealthy":
        status = "degraded"
        status_code = 200

    else:
        status = "healthy"
        status_code = 200

    return JSONResponse(
        status_code=status_code,
        content={
            "status": status,
            "database": database_status,
            "redis": redis_status
        }
    )