import pandas as pd
import numpy as np


def safe_number(value, decimals=4):

    if value is None or not np.isfinite(value):
        return None

    return round(float(value), decimals)


def calculate_rsi(prices, period=14):

    result = pd.Series(
        np.nan,
        index=prices.index,
        dtype=float
    )

    if len(prices) <= period:
        return result

    delta = prices.diff()

    gains = delta.clip(lower=0)
    losses = -delta.clip(upper=0)

    avg_gain = gains.iloc[1:period + 1].mean()
    avg_loss = losses.iloc[1:period + 1].mean()

    for i in range(period, len(prices)):

        if i > period:
            avg_gain = (
                avg_gain * (period - 1) + gains.iloc[i]
            ) / period

            avg_loss = (
                avg_loss * (period - 1) + losses.iloc[i]
            ) / period

        if avg_gain == 0 and avg_loss == 0:
            result.iloc[i] = 50

        elif avg_loss == 0:
            result.iloc[i] = 100

        else:
            rs = avg_gain / avg_loss

            result.iloc[i] = 100 - (
                100 / (1 + rs)
            )

    return result


def calculate_analytics(records):

    if not records:
        return None

    df = pd.DataFrame([
        {
            "price": float(record.price),
            "volume": record.volume,
            "recorded_at": record.recorded_at
        }
        for record in records
    ])

    df = df.sort_values(
        "recorded_at",
        kind="stable"
    ).reset_index(drop=True)

    prices = df["price"]

    # Price movement
    first_price = prices.iloc[0]
    latest_price = prices.iloc[-1]

    price_change = latest_price - first_price

    percentage_change = (
        price_change / first_price
    ) * 100

    # Simple Moving Averages
    df["sma_5"] = prices.rolling(
        window=5
    ).mean()

    df["sma_20"] = prices.rolling(
        window=20
    ).mean()

    # Exponential Moving Averages
    df["ema_12"] = prices.ewm(
        span=12,
        adjust=False,
        min_periods=12
    ).mean()

    df["ema_26"] = prices.ewm(
        span=26,
        adjust=False,
        min_periods=26
    ).mean()

    # Relative Strength Index
    df["rsi"] = calculate_rsi(
        prices,
        period=14
    )

    # MACD
    df["macd"] = (
        df["ema_12"] - df["ema_26"]
    )

    df["macd_signal"] = df["macd"].ewm(
        span=9,
        adjust=False,
        min_periods=9
    ).mean()

    df["macd_histogram"] = (
        df["macd"] - df["macd_signal"]
    )

    # Volatility
    df["returns"] = prices.pct_change()

    volatility = (
        df["returns"].std() * 100
    )

    latest = df.iloc[-1]

    # Time-series indicators for future charts
    indicators = []

    for _, row in df.iterrows():

        indicators.append({
            "recorded_at": row[
                "recorded_at"
            ].isoformat(),

            "price": safe_number(row["price"]),
            "sma_5": safe_number(row["sma_5"]),
            "sma_20": safe_number(row["sma_20"]),
            "ema_12": safe_number(row["ema_12"]),
            "ema_26": safe_number(row["ema_26"]),
            "rsi": safe_number(row["rsi"]),
            "macd": safe_number(row["macd"]),
            "macd_signal": safe_number(
                row["macd_signal"]
            ),
            "macd_histogram": safe_number(
                row["macd_histogram"]
            )
        })

    return {
        "observations": len(df),

        "period_start": df.iloc[0][
            "recorded_at"
        ].isoformat(),

        "period_end": latest[
            "recorded_at"
        ].isoformat(),

        "summary": {
            "latest_price": safe_number(
                latest_price
            ),
            "opening_price": safe_number(
                first_price
            ),
            "highest_price": safe_number(
                prices.max()
            ),
            "lowest_price": safe_number(
                prices.min()
            ),
            "price_change": safe_number(
                price_change
            ),
            "percentage_change": safe_number(
                percentage_change
            ),
            "average_price": safe_number(
                prices.mean()
            ),
            "volatility_percent": safe_number(
                volatility
            ),
            "average_volume": safe_number(
                df["volume"].mean()
            ),
            "total_volume": (
                int(df["volume"].sum())
                if df["volume"].notna().any()
                else None
            )
        },

        "latest_indicators": {
            "sma_5": safe_number(
                latest["sma_5"]
            ),
            "sma_20": safe_number(
                latest["sma_20"]
            ),
            "ema_12": safe_number(
                latest["ema_12"]
            ),
            "ema_26": safe_number(
                latest["ema_26"]
            ),
            "rsi": safe_number(
                latest["rsi"]
            ),
            "macd": safe_number(
                latest["macd"]
            ),
            "macd_signal": safe_number(
                latest["macd_signal"]
            ),
            "macd_histogram": safe_number(
                latest["macd_histogram"]
            )
        },

        "indicators": indicators
    }