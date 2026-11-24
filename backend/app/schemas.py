from datetime import datetime

from pydantic import BaseModel, ConfigDict


class StockResponse(BaseModel):

    model_config = ConfigDict(
        from_attributes=True
    )

    symbol: str
    company_name: str
    exchange: str | None = None


class StockPriceResponse(BaseModel):

    model_config = ConfigDict(
        from_attributes=True
    )

    symbol: str
    price: float
    volume: int | None = None
    recorded_at: datetime
    source: str


class StockHistoryResponse(BaseModel):

    symbol: str
    count: int
    data: list[StockPriceResponse]