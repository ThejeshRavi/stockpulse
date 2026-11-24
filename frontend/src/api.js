const BASE_URL = "/api/stocks";

async function request(path, signal) {

  const response = await fetch(
    `${BASE_URL}${path}`,
    { signal }
  );

  if (!response.ok) {
    throw new Error(
      `API request failed: ${response.status}`
    );
  }

  return response.json();
}

export function getStocks(signal) {
  return request("", signal);
}

export function getLatestPrices(signal) {
  return request("/latest", signal);
}

export function getMarketSummary(signal) {
  return request(
    "/market-summary?limit=100",
    signal
  );
}

export function getStockAnalytics(
  symbol,
  signal
) {
  return request(
    `/${encodeURIComponent(symbol)}/analytics?limit=100`,
    signal
  );
}

export function getStockIndicators(
  symbol,
  signal
) {
  return request(
    `/${encodeURIComponent(symbol)}/indicators?limit=100`,
    signal
  );
}