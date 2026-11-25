import { useEffect, useState } from "react";
import useWebSocket from "./useWebSocket";

import {
  LineChart,
  Line,
  BarChart,
  Bar,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer
} from "recharts";

import {
  getStocks,
  getLatestPrices,
  getMarketSummary,
  getStockAnalytics,
  getStockIndicators
} from "./api";


const REFRESH_INTERVAL = 30000;


function formatNumber(value, decimals = 2) {

  if (value === null || value === undefined) {
    return "N/A";
  }

  return Number(value).toLocaleString(
    "en-US",
    {
      minimumFractionDigits: decimals,
      maximumFractionDigits: decimals
    }
  );
}


function formatPrice(value) {

  if (value === null || value === undefined) {
    return "N/A";
  }

  return `$${formatNumber(value)}`;
}


function formatPercent(value) {

  if (value === null || value === undefined) {
    return "N/A";
  }

  return `${value > 0 ? "+" : ""}${formatNumber(value)}%`;
}


function formatTime(value) {

  return new Date(value).toLocaleTimeString(
    [],
    {
      hour: "2-digit",
      minute: "2-digit"
    }
  );
}


function changeClass(value) {

  if (value > 0) return "positive";

  if (value < 0) return "negative";

  return "muted";
}


function MetricCard({ label, value }) {

  return (
    <div className="metric-card">
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}


function App() {

  const [stocks, setStocks] = useState([]);
  const [latest, setLatest] = useState([]);
  const [market, setMarket] = useState(null);

  const [symbol, setSymbol] = useState("AAPL");

  const [analytics, setAnalytics] = useState(null);
  const [indicators, setIndicators] = useState([]);

  const [marketError, setMarketError] = useState("");
  const [stockError, setStockError] = useState("");

  const [loading, setLoading] = useState(true);
  const [stockLoading, setStockLoading] = useState(true);

  const [lastUpdated, setLastUpdated] = useState(null);

  const connectionStatus = useWebSocket(
  updatedStock => {

    setLatest(previous => {

      const exists = previous.some(
        stock =>
          stock.symbol === updatedStock.symbol
      );

      if (!exists) {

        return [...previous, updatedStock];
      }

      return previous.map(stock => {

        if (
          stock.symbol !== updatedStock.symbol
        ) {
          return stock;
        }

        if (
          new Date(stock.recorded_at) >
          new Date(updatedStock.recorded_at)
        ) {
          return stock;
        }

        return {
          ...stock,
          ...updatedStock
        };
      });
    });

    setLastUpdated(new Date());
  }
);


  // Load market overview
  useEffect(() => {

    const controller = new AbortController();

    let busy = false;

    async function loadMarket() {

      if (busy) return;

      busy = true;

      try {

        const [stockData, priceData, marketData] =
          await Promise.all([
            getStocks(controller.signal),
            getLatestPrices(controller.signal),
            getMarketSummary(controller.signal)
          ]);

        if (controller.signal.aborted) return;

        setStocks(stockData);
        setLatest(previous => {

            const merged = new Map(
              previous.map(stock => [
                stock.symbol,
                stock
              ])
            );

            priceData.forEach(stock => {

              const existing = merged.get(stock.symbol);

              if (
                !existing ||
                new Date(stock.recorded_at) >=
                new Date(existing.recorded_at)
              ) {

                merged.set(stock.symbol, stock);
              }
            });

            return Array.from(merged.values());
          });
          
        setMarket(marketData);

        setLastUpdated(new Date());

        setMarketError("");

      } catch (error) {

        if (!controller.signal.aborted) {
          setMarketError(error.message);
        }

      } finally {

        busy = false;

        if (!controller.signal.aborted) {
          setLoading(false);
        }
      }
    }

    loadMarket();

    const timer = setInterval(
      loadMarket,
      REFRESH_INTERVAL
    );

    return () => {
      controller.abort();
      clearInterval(timer);
    };

  }, []);


  // Load selected stock analytics
  useEffect(() => {

    const controller = new AbortController();

    let busy = false;

    setStockLoading(true);
    setAnalytics(null);
    setIndicators([]);
    setStockError("");

    async function loadStock() {

      if (busy) return;

      busy = true;

      try {

        const [analyticsData, indicatorData] =
          await Promise.all([
            getStockAnalytics(
              symbol,
              controller.signal
            ),
            getStockIndicators(
              symbol,
              controller.signal
            )
          ]);

        if (controller.signal.aborted) return;

        setAnalytics(analyticsData);
        setIndicators(indicatorData.data);

        setStockError("");

      } catch (error) {

        if (!controller.signal.aborted) {
          setStockError(error.message);
        }

      } finally {

        busy = false;

        if (!controller.signal.aborted) {
          setStockLoading(false);
        }
      }
    }

    loadStock();

    const timer = setInterval(
      loadStock,
      REFRESH_INTERVAL
    );

    return () => {
      controller.abort();
      clearInterval(timer);
    };

  }, [symbol]);


  const summary = analytics?.summary;

  const selectedLivePrice = latest.find(
    stock => stock.symbol === symbol
);

  const technical = analytics?.latest_indicators;

  const chartData = indicators.map(item => ({
    ...item,
    time: formatTime(item.recorded_at)
  }));

  const marketData = market?.stocks || [];


  return (

    <div className="dashboard">

      <header className="header">

        <div>
          <h1>StockPulse</h1>
          <p>Stock Market Analytics Platform</p>
        </div>

        <div className="header-status">
          <span className="status-badge">
            {latest[0]?.source === "yfinance" ? "Yahoo Finance Market Data" : latest[0]?.source === "mock" ? "Simulated Market Data" : "Waiting for Market Data"}
          </span>

          <span
            className={`connection-status ${connectionStatus}`}
          >
            <span className="connection-dot" />

            {
              connectionStatus === "connected"
                ? "Live Connection"
                : connectionStatus === "connecting"
                  ? "Connecting..."
                  : "Disconnected"
            }
          </span>

          <small>
            Updated: {
              lastUpdated
                ? lastUpdated.toLocaleTimeString()
                : "Waiting..."
            }
          </small>
        </div>

      </header>


      {marketError && (
        <div className="error">
          Market data unavailable: {marketError}
        </div>
      )}


      <section>

        <h2>Market Overview</h2>

        <div className="metrics-grid">

          <MetricCard
            label="Tracked Stocks"
            value={market?.total_stocks ?? "—"}
          />

          <MetricCard
            label="Gainers"
            value={market?.gainers ?? "—"}
          />

          <MetricCard
            label="Losers"
            value={market?.losers ?? "—"}
          />

          <MetricCard
            label="Top Gainer"
            value={market?.top_gainer?.symbol ?? "—"}
          />

        </div>

      </section>


      <section>

        <h2>Stock Watchlist</h2>

        {loading && <p>Loading stock prices...</p>}

        <div className="stock-grid">

          {latest.map(stock => {

            const stats = marketData.find(
              item => item.symbol === stock.symbol
            );

            const change = stats?.percentage_change;

            return (

              <button
                key={stock.symbol}
                onClick={() => setSymbol(stock.symbol)}
                className={
                  `stock-card ${
                    symbol === stock.symbol
                      ? "selected"
                      : ""
                  }`
                }
              >

                <strong>{stock.symbol}</strong>

                <span className="stock-price">
                  {formatPrice(stock.price)}
                </span>

                <span className={changeClass(change)}>
                  {formatPercent(change)}
                </span>

              </button>
            );
          })}

        </div>

      </section>


      <section className="panel">

        <div className="panel-header">

          <div>

            <h2>
              {analytics?.company_name || symbol}
            </h2>

            <div className="large-price">
              {
                formatPrice(
                  selectedLivePrice?.price || summary?.latest_price)
              }
            </div>

            <span className={
              changeClass(summary?.percentage_change)
            }>
              {formatPercent(summary?.percentage_change)}
            </span>

          </div>

          <select
            value={symbol}
            onChange={event =>
              setSymbol(event.target.value)
            }
          >

            {stocks.length === 0 && (
              <option value={symbol}>
                {symbol}
              </option>
            )}

            {stocks.map(stock => (
              <option
                key={stock.symbol}
                value={stock.symbol}
              >
                {stock.symbol}
              </option>
            ))}

          </select>

        </div>


        {stockError && (
          <div className="error">
            Stock data unavailable: {stockError}
          </div>
        )}


        {stockLoading ? (

          <p>Loading analytics...</p>

        ) : chartData.length > 0 ? (

          <ResponsiveContainer
            width="100%"
            height={350}
          >

            <LineChart data={chartData}>

              <CartesianGrid
                strokeDasharray="3 3"
                stroke="#25334a"
              />

              <XAxis
                dataKey="time"
                stroke="#94a3b8"
                minTickGap={35}
              />

              <YAxis
                stroke="#94a3b8"
                domain={["auto", "auto"]}
                tickFormatter={value =>
                  `$${Number(value).toFixed(2)}`
                }
              />

              <Tooltip
                contentStyle={{
                  background: "#1e293b",
                  border: "1px solid #334155",
                  color: "#ffffff"
                }}
                formatter={value => formatPrice(value)}
              />

              <Legend />

              <Line
                type="monotone"
                dataKey="price"
                name="Stock Price"
                stroke="#38bdf8"
                strokeWidth={2}
                dot={false}
                isAnimationActive={false}
              />

              <Line
                type="monotone"
                dataKey="sma_5"
                name="SMA 5"
                stroke="#fbbf24"
                dot={false}
                isAnimationActive={false}
              />

              <Line
                type="monotone"
                dataKey="sma_20"
                name="SMA 20"
                stroke="#a78bfa"
                dot={false}
                isAnimationActive={false}
              />

            </LineChart>

          </ResponsiveContainer>

        ) : (

          <p>No historical observations available.</p>

        )}

      </section>


      <section>

        <h2>Price Statistics</h2>

        <div className="metrics-grid">

          <MetricCard
            label="Opening Price"
            value={formatPrice(summary?.opening_price)}
          />

          <MetricCard
            label="Highest Price"
            value={formatPrice(summary?.highest_price)}
          />

          <MetricCard
            label="Lowest Price"
            value={formatPrice(summary?.lowest_price)}
          />

          <MetricCard
            label="Average Price"
            value={formatPrice(summary?.average_price)}
          />

          <MetricCard
            label="Volatility"
            value={formatPercent(summary?.volatility_percent)}
          />

          <MetricCard
            label="Total Volume"
            value={formatNumber(summary?.total_volume, 0)}
          />

        </div>

      </section>


      <section>

        <h2>Technical Indicators</h2>

        <div className="metrics-grid">

          <MetricCard
            label="SMA 5"
            value={formatPrice(technical?.sma_5)}
          />

          <MetricCard
            label="SMA 20"
            value={formatPrice(technical?.sma_20)}
          />

          <MetricCard
            label="EMA 12"
            value={formatPrice(technical?.ema_12)}
          />

          <MetricCard
            label="EMA 26"
            value={formatPrice(technical?.ema_26)}
          />

          <MetricCard
            label="RSI"
            value={formatNumber(technical?.rsi)}
          />

          <MetricCard
            label="MACD"
            value={formatNumber(technical?.macd)}
          />

          <MetricCard
            label="MACD Signal"
            value={formatNumber(technical?.macd_signal)}
          />

          <MetricCard
            label="MACD Histogram"
            value={formatNumber(technical?.macd_histogram)}
          />

        </div>

      </section>


      <section className="panel">

        <h2>Market Performance</h2>

        <ResponsiveContainer
          width="100%"
          height={280}
        >

          <BarChart data={marketData}>

            <CartesianGrid
              strokeDasharray="3 3"
              stroke="#25334a"
            />

            <XAxis
              dataKey="symbol"
              stroke="#94a3b8"
            />

            <YAxis
              stroke="#94a3b8"
              tickFormatter={value => `${value}%`}
            />

            <Tooltip
              contentStyle={{
                background: "#1e293b",
                border: "1px solid #334155"
              }}
              formatter={value => formatPercent(value)}
            />

            <Bar
              dataKey="percentage_change"
              name="Price Change"
              radius={[4, 4, 0, 0]}
            >

              {marketData.map(item => (

                <Cell
                  key={item.symbol}
                  fill={
                    item.percentage_change >= 0
                      ? "#22c55e"
                      : "#ef4444"
                  }
                />

              ))}

            </Bar>

          </BarChart>

        </ResponsiveContainer>

      </section>


      <footer>
        StockPulse | {latest[0]?.source === "yfinance" ? "Yahoo Finance analytics" : latest[0]?.source === "mock" ? "Simulated market analytics" : "Market analytics"} |
        WebSocket price updates |
        Analytics refresh every 30 seconds

      </footer>

    </div>
  );
}

export default App;
