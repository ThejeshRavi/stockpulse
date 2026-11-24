CREATE TABLE IF NOT EXISTS stocks (
    symbol VARCHAR(10) PRIMARY KEY,
    company_name VARCHAR(150) NOT NULL,
    exchange VARCHAR(50),
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS stock_prices (
    id BIGSERIAL PRIMARY KEY,
    symbol VARCHAR(10) NOT NULL
        REFERENCES stocks(symbol),
    price NUMERIC(12, 4) NOT NULL CHECK (price > 0),
    volume BIGINT CHECK (volume >= 0),
    recorded_at TIMESTAMPTZ NOT NULL,
    source VARCHAR(30) NOT NULL DEFAULT 'mock',

    UNIQUE (symbol, recorded_at, source)
);

CREATE INDEX IF NOT EXISTS idx_stock_prices_symbol_time
ON stock_prices (symbol, recorded_at DESC);

INSERT INTO stocks (symbol, company_name, exchange)
VALUES
    ('AAPL', 'Apple Inc.', 'NASDAQ'),
    ('MSFT', 'Microsoft Corporation', 'NASDAQ'),
    ('NVDA', 'NVIDIA Corporation', 'NASDAQ'),
    ('TSLA', 'Tesla Inc.', 'NASDAQ'),
    ('GOOGL', 'Alphabet Inc.', 'NASDAQ')
ON CONFLICT (symbol) DO NOTHING;