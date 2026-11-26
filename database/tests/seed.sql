INSERT INTO stock_prices (
    symbol,
    price,
    volume,
    recorded_at,
    source
)
SELECT
    s.symbol,
    ROUND(
        (100 + n * 0.25 + SIN(n::numeric) * 2)::numeric,
        4
    ),
    10000 + n * 100,
    TIMESTAMPTZ '2026-01-05 14:30:00+00'
        + n * INTERVAL '1 minute',
    'mock'
FROM stocks s
CROSS JOIN generate_series(1, 100) AS g(n)
ON CONFLICT (symbol, recorded_at, source)
DO NOTHING;