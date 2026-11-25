import logging
import math
from datetime import datetime, timezone

import yfinance as yf

logger = logging.getLogger(__name__)


class YahooFinanceProvider:

    def __init__(self, symbols):
        self.symbols = symbols

    def fetch_history(self, symbol):
        """Retrieve recent one-minute market observations."""

        ticker = yf.Ticker(symbol)

        history = ticker.history(
            period="1d",
            interval="1m",
            auto_adjust=False
        )

        observations = []

        for timestamp, row in history.iterrows():

            price = float(row["Close"])

            if not math.isfinite(price) or price <= 0:
                continue

            volume = row["Volume"]

            observations.append({
                "symbol": symbol,
                "price": round(price, 4),
                "volume": (
                    int(volume)
                    if math.isfinite(volume)
                    else None
                ),
                "recorded_at": timestamp.isoformat(),
                "source": "yfinance"
            })

        return observations

    def normalize_message(self, message):
        """Convert Yahoo Finance events to StockPulse format."""

        try:
            symbol = message["id"]
            price = float(message["price"])
            timestamp = int(message["time"])

            if symbol not in self.symbols:
                return None

            if not math.isfinite(price) or price <= 0:
                return None

            recorded_at = datetime.fromtimestamp(
                timestamp / 1000,
                tz=timezone.utc
            )

            return {
                "symbol": symbol,
                "price": round(price, 4),
                "volume": None,
                "recorded_at": recorded_at.isoformat(),
                "source": "yfinance"
            }

        except (KeyError, ValueError, TypeError, OverflowError):
            logger.debug("Ignoring invalid market event")
            return None

    def stream(self, callback):
        """Subscribe to Yahoo Finance market events."""

        def handle_message(message):

            stock_data = self.normalize_message(message)

            if stock_data:
                callback(stock_data)

        with yf.WebSocket(verbose=False) as ws:

            ws.subscribe(self.symbols)

            logger.info(
                "Subscribed to Yahoo Finance: %s",
                self.symbols
            )

            ws.listen(handle_message)


if __name__ == "__main__":

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s"
    )

    provider = YahooFinanceProvider([
        "AAPL",
        "MSFT",
        "NVDA",
        "TSLA",
        "GOOGL"
    ])

    print("Connecting to Yahoo Finance...", flush=True)

    provider.stream(
        lambda data: print(data, flush=True)
    )