export interface TraderSummary {
  name: string;
  lastname: string;
  model_name: string;
}

export interface MarketStatus {
  source: "massive" | "simulator";
  is_market_open: boolean;
}

export interface Holding {
  symbol: string;
  quantity: number;
  price: number;
  avg_cost: number;
  market_value: number;
  unrealized_pnl: number;
}

export interface Transaction {
  symbol: string;
  quantity: number;
  price: number;
  timestamp: string;
  rationale: string;
}

export interface TimeSeriesPoint {
  datetime: string;
  value: number;
}

export interface TraderDetail extends TraderSummary {
  balance: number;
  strategy: string;
  portfolio_value: number;
  pnl: number;
  holdings: Holding[];
  transactions: Transaction[];
  time_series: TimeSeriesPoint[];
}

export interface LogEntry {
  datetime: string;
  type: string;
  message: string;
  color: string;
}

async function getJSON<T>(path: string): Promise<T> {
  const response = await fetch(path);
  if (!response.ok) {
    throw new Error(`${path} returned ${response.status} ${response.statusText}`);
  }
  return response.json() as Promise<T>;
}

export const api = {
  traders: () => getJSON<TraderSummary[]>("/api/traders"),
  market: () => getJSON<MarketStatus>("/api/market"),
  trader: (name: string) => getJSON<TraderDetail>(`/api/traders/${encodeURIComponent(name)}`),
  logs: (name: string, lastN = 13) =>
    getJSON<LogEntry[]>(`/api/traders/${encodeURIComponent(name)}/logs?last_n=${lastN}`),
};
