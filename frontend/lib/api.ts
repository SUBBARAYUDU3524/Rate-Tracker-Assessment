export type LatestRate = {
  id: number;
  provider: string;
  rate_type: string;
  rate_value: string;
  effective_date: string;
  last_updated: string;
  source_url: string;
  currency: string;
};

export type HistoryRate = {
  id: number;
  provider: string;
  rate_type: string;
  rate_value: string;
  effective_date: string;
  ingestion_ts: string;
  currency: string;
};

export const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

async function getJson<T>(path: string): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, { cache: "no-store" });
  if (!response.ok) {
    const message = await response.text();
    throw new Error(message || `Request failed with ${response.status}`);
  }
  return response.json() as Promise<T>;
}

export async function fetchLatestRates(rateType?: string) {
  const suffix = rateType ? `?type=${encodeURIComponent(rateType)}` : "";
  return getJson<{ count: number; results: LatestRate[]; cache_ttl_seconds: number }>(`/rates/latest${suffix}`);
}

function dateOnlyFromUtc(date: Date) {
  return date.toISOString().slice(0, 10);
}

function dateFromDateOnly(value: string) {
  const [year, month, day] = value.split("-").map(Number);
  return new Date(Date.UTC(year, month - 1, day));
}

export async function fetchHistory(provider: string, rateType: string, anchorDate?: string) {
  const to = anchorDate ? dateFromDateOnly(anchorDate) : new Date();
  const from = new Date(to.getTime());
  from.setUTCDate(to.getUTCDate() - 30);
  const params = new URLSearchParams({
    provider,
    type: rateType,
    from: dateOnlyFromUtc(from),
    to: dateOnlyFromUtc(to)
  });
  return getJson<{ count: number; results: HistoryRate[] }>(`/rates/history?${params.toString()}`);
}
