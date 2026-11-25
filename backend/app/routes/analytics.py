import os
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query
)

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Stock, StockPrice
from app.analytics import calculate_analytics


router = APIRouter(
    prefix="/api/stocks",
    tags=["Analytics"]
)


def fetch_records(symbol, db, limit):

    statement = (
        select(StockPrice)
        .where(
            StockPrice.symbol == symbol,
            StockPrice.source == os.getenv("DATA_MODE", "mock").lower()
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

    return list(reversed(records))


def get_symbol_analytics(symbol, db, limit):

    symbol = symbol.upper()

    stock = db.get(Stock, symbol)

    if stock is None:
        raise HTTPException(
            status_code=404,
            detail=f"Stock {symbol} not found"
        )

    records = fetch_records(
        symbol,
        db,
        limit
    )

    result = calculate_analytics(records)

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Historical data unavailable"
        )

    return {
        "symbol": symbol,
        "company_name": stock.company_name,
        "source": os.getenv("DATA_MODE", "mock").lower(),
        **result
    }


@router.get("/market-summary")
def get_market_summary(
    limit: int = Query(
        default=100,
        ge=2,
        le=1000
    ),
    db: Session = Depends(get_db)
):

    stocks = db.execute(
        select(Stock).order_by(Stock.symbol)
    ).scalars().all()

    results = []

    for stock in stocks:

        records = fetch_records(
            stock.symbol,
            db,
            limit
        )

        analytics = calculate_analytics(
            records
        )

        if analytics is None:
            continue

        results.append({
            "symbol": stock.symbol,
            "company_name": stock.company_name,
            "observations": analytics[
                "observations"
            ],
            **analytics["summary"]
        })

    results.sort(
        key=lambda item: item[
            "percentage_change"
        ],
        reverse=True
    )

    gainers = [
        item for item in results
        if item["percentage_change"] > 0
    ]

    losers = [
        item for item in results
        if item["percentage_change"] < 0
    ]

    return {
        "source": os.getenv("DATA_MODE", "mock").lower(),
        "total_stocks": len(results),
        "gainers": len(gainers),
        "losers": len(losers),
        "unchanged": (
            len(results)
            - len(gainers)
            - len(losers)
        ),
        "top_gainer": (
            gainers[0] if gainers else None
        ),
        "top_loser": (
            losers[-1] if losers else None
        ),
        "stocks": results
    }


@router.get("/{symbol}/analytics")
def stock_analytics(
    symbol: str,
    limit: int = Query(
        default=100,
        ge=2,
        le=1000
    ),
    db: Session = Depends(get_db)
):

    result = get_symbol_analytics(
        symbol,
        db,
        limit
    )

    result.pop("indicators")

    return result


@router.get("/{symbol}/indicators")
def stock_indicators(
    symbol: str,
    limit: int = Query(
        default=100,
        ge=2,
        le=1000
    ),
    db: Session = Depends(get_db)
):

    result = get_symbol_analytics(
        symbol,
        db,
        limit
    )

    return {
        "symbol": result["symbol"],
        "source": result["source"],
        "observations": result["observations"],
        "latest_indicators": result[
            "latest_indicators"
        ],
        "data": result["indicators"]
    }