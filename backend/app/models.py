from sqlalchemy import (
    Column,
    String,
    BigInteger,
    Numeric,
    DateTime,
    ForeignKey
)

from app.database import Base


class Stock(Base):

    __tablename__ = "stocks"

    symbol = Column(
        String(10),
        primary_key=True
    )

    company_name = Column(
        String(150),
        nullable=False
    )

    exchange = Column(String(50))

    created_at = Column(
        DateTime(timezone=True)
    )


class StockPrice(Base):

    __tablename__ = "stock_prices"

    id = Column(
        BigInteger,
        primary_key=True
    )

    symbol = Column(
        String(10),
        ForeignKey("stocks.symbol"),
        nullable=False
    )

    price = Column(
        Numeric(12, 4),
        nullable=False
    )

    volume = Column(BigInteger)

    recorded_at = Column(
        DateTime(timezone=True),
        nullable=False
    )

    source = Column(String(30))