import os

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query
)

from sqlalchemy import select
from sqlalchemy.orm import Session
from pydantic import ValidationError

from app.database import get_db

from app.models import Stock, StockPrice

from app.schemas import (
    StockResponse,
    StockPriceResponse,
    StockHistoryResponse
)

from app.cache import (
    get_cached_price,
    cache_price
)


DATA_MODE = os.getenv("DATA_MODE", "mock").lower()


router = APIRouter(
    prefix="/api/stocks",
    tags=["Stocks"]
)


def validate_symbol(symbol, db):

    symbol = symbol.upper()

    stock = db.get(Stock, symbol)

    if stock is None:
        raise HTTPException(
            status_code=404,
            detail=f"Stock {symbol} not found"
        )

    return symbol


def retrieve_latest_price(symbol, db):

    # Check Redis first
    cached = get_cached_price(symbol)

    if cached:
        try:
            result = StockPriceResponse.model_validate(cached)

            if result.symbol == symbol and result.source == DATA_MODE:
                return result

        except ValidationError:
            pass

    # Cache miss: query PostgreSQL
    statement = (
        select(StockPrice)
        .where(
            StockPrice.symbol == symbol,
            StockPrice.source == DATA_MODE
        )
        .order_by(
            StockPrice.recorded_at.desc(),
            StockPrice.id.desc()
        )
        .limit(1)
    )

    record = db.execute(
        statement
    ).scalars().first()

    if record is None:
        return None

    result = StockPriceResponse.model_validate(
        record
    )

    # Repopulate Redis cache
    cache_price(
        symbol,
        result.model_dump(mode="json")
    )

    return result


@router.get(
    "",
    response_model=list[StockResponse]
)
def get_stocks(
    db: Session = Depends(get_db)
):

    statement = select(Stock).order_by(
        Stock.symbol
    )

    return db.execute(
        statement
    ).scalars().all()


@router.get(
    "/latest",
    response_model=list[StockPriceResponse]
)
def get_all_latest_prices(
    db: Session = Depends(get_db)
):

    symbols = db.execute(
        select(Stock.symbol).order_by(Stock.symbol)
    ).scalars().all()

    results = []

    for symbol in symbols:

        result = retrieve_latest_price(
            symbol,
            db
        )

        if result is not None:
            results.append(result)

    return results


@router.get(
    "/{symbol}/latest",
    response_model=StockPriceResponse
)
def get_latest_price(
    symbol: str,
    db: Session = Depends(get_db)
):

    symbol = validate_symbol(symbol, db)

    result = retrieve_latest_price(
        symbol,
        db
    )

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Price data unavailable"
        )

    return result


@router.get(
    "/{symbol}/history",
    response_model=StockHistoryResponse
)
def get_stock_history(
    symbol: str,
    limit: int = Query(
        default=100,
        ge=1,
        le=1000
    ),
    db: Session = Depends(get_db)
):

    symbol = validate_symbol(symbol, db)

    statement = (
        select(StockPrice)
        .where(
            StockPrice.symbol == symbol,
            StockPrice.source == DATA_MODE
        )
        .order_by(
            StockPrice.recorded_at.desc(),
            StockPrice.id.desc()
        )
        .limit(limit)
    )

    records = db.execute(
        statement
    ).scalars().all()

    records.reverse()

    return StockHistoryResponse(
        symbol=symbol,
        count=len(records),
        data=[
            StockPriceResponse.model_validate(record)
            for record in records
        ]
    )