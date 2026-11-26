from sqlalchemy import text

from app.database import engine


def test_database_connection():

    with engine.connect() as connection:

        result = connection.execute(
            text("SELECT 1")
        ).scalar()

        assert result == 1


def test_required_tables():

    with engine.connect() as connection:

        result = connection.execute(text("""
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = 'public'
        """))

        tables = {
            row[0] for row in result
        }

        assert "stocks" in tables
        assert "stock_prices" in tables


def test_seeded_stocks():

    with engine.connect() as connection:

        count = connection.execute(
            text("SELECT COUNT(*) FROM stocks")
        ).scalar()

        assert count >= 5


def test_valid_stock_prices():

    with engine.connect() as connection:

        count = connection.execute(text("""
            SELECT COUNT(*)
            FROM stock_prices
            WHERE price <= 0
        """)).scalar()

        assert count == 0


def test_valid_data_sources():

    with engine.connect() as connection:

        count = connection.execute(text("""
            SELECT COUNT(*)
            FROM stock_prices
            WHERE source NOT IN ('mock', 'yfinance')
               OR source IS NULL
        """)).scalar()

        assert count == 0