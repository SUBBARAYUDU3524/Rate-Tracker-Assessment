"use client";

import { useEffect, useMemo, useState } from "react";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis
} from "recharts";
import { fetchHistory, fetchLatestRates, HistoryRate, LatestRate } from "../lib/api";

type SortKey = "rate_value" | "last_updated";

export default function RateDashboard() {
  const [rates, setRates] = useState<LatestRate[]>([]);
  const [history, setHistory] = useState<HistoryRate[]>([]);
  const [sortKey, setSortKey] = useState<SortKey>("rate_value");
  const [selectedProvider, setSelectedProvider] = useState("");
  const [selectedType, setSelectedType] = useState("");
  const [loading, setLoading] = useState(true);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [error, setError] = useState("");
  const [historyError, setHistoryError] = useState("");
  const [lastRefresh, setLastRefresh] = useState<Date | null>(null);

  const providerOptions = useMemo(() => {
    return [...new Set(rates.map((rate) => rate.provider))].sort();
  }, [rates]);

  const typeOptions = useMemo(() => {
    return [
      ...new Set(
        rates
          .filter((rate) => rate.provider === selectedProvider)
          .map((rate) => rate.rate_type)
      )
    ].sort();
  }, [rates, selectedProvider]);

  const selectedRate = useMemo(() => {
    return rates.find((rate) => rate.provider === selectedProvider && rate.rate_type === selectedType);
  }, [rates, selectedProvider, selectedType]);

  async function loadLatest() {
    setLoading(true);
    setError("");
    try {
      const data = await fetchLatestRates();
      setRates(data.results);
      setLastRefresh(new Date());
      if (!selectedProvider && data.results[0]) {
        setSelectedProvider(data.results[0].provider);
        setSelectedType(data.results[0].rate_type);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load latest rates.");
    } finally {
      setLoading(false);
    }
  }

  async function loadHistory(provider: string, rateType: string) {
    if (!provider || !rateType) return;
    setHistoryLoading(true);
    setHistoryError("");
    try {
      const data = await fetchHistory(provider, rateType, selectedRate?.effective_date);
      setHistory(data.results.slice().reverse());
    } catch (err) {
      setHistoryError(err instanceof Error ? err.message : "Could not load history.");
    } finally {
      setHistoryLoading(false);
    }
  }

  useEffect(() => {
    loadLatest();
    const timer = window.setInterval(loadLatest, 60000);
    return () => window.clearInterval(timer);
  }, []);

  useEffect(() => {
    loadHistory(selectedProvider, selectedType);
  }, [selectedProvider, selectedType, selectedRate?.effective_date]);

  useEffect(() => {
    if (!selectedProvider || typeOptions.length === 0) return;
    if (!typeOptions.includes(selectedType)) {
      setSelectedType(typeOptions[0]);
    }
  }, [selectedProvider, selectedType, typeOptions]);

  const sortedRates = useMemo(() => {
    return rates.slice().sort((a, b) => {
      if (sortKey === "rate_value") {
        return Number(b.rate_value) - Number(a.rate_value);
      }
      return new Date(b.last_updated).getTime() - new Date(a.last_updated).getTime();
    });
  }, [rates, sortKey]);

  const chartData = history.map((item) => ({
    date: item.effective_date,
    rate: Number(item.rate_value)
  }));

  return (
    <main className="shell">
      <header className="topbar">
        <div>
          <h1>Rate Tracker</h1>
          <p>Latest provider rates and 30-day history from the live API.</p>
        </div>
        <div className="refreshBox">
          <span>Auto-refresh</span>
          <strong>60s</strong>
          <small>{lastRefresh ? `Updated ${lastRefresh.toLocaleTimeString()}` : "Waiting for data"}</small>
        </div>
      </header>

      <section className="controls">
        <label>
          Provider
          <select value={selectedProvider} onChange={(event) => setSelectedProvider(event.target.value)}>
            {providerOptions.map((provider) => (
              <option key={provider} value={provider}>
                {provider}
              </option>
            ))}
          </select>
        </label>
        <label>
          Type
          <select value={selectedType} onChange={(event) => setSelectedType(event.target.value)}>
            {typeOptions.map((type) => (
              <option key={type} value={type}>
                {type}
              </option>
            ))}
          </select>
        </label>
        <label>
          Sort table by
          <select value={sortKey} onChange={(event) => setSortKey(event.target.value as SortKey)}>
            <option value="rate_value">Rate value</option>
            <option value="last_updated">Last updated</option>
          </select>
        </label>
      </section>

      <section className="grid">
        <div className="panel tablePanel">
          <div className="panelHeader">
            <h2>Latest Rates</h2>
            <span>{rates.length} providers</span>
          </div>
          {loading && <div className="state">Loading latest rates...</div>}
          {error && <div className="state error">API error: {error}</div>}
          {!loading && !error && rates.length === 0 && <div className="state">No rates have been ingested yet.</div>}
          {!loading && !error && rates.length > 0 && (
            <div className="tableWrap">
              <table>
                <thead>
                  <tr>
                    <th>Provider</th>
                    <th>Type</th>
                    <th>Rate</th>
                    <th>Updated</th>
                  </tr>
                </thead>
                <tbody>
                  {sortedRates.map((rate) => (
                    <tr
                      key={rate.id}
                      onClick={() => {
                        setSelectedProvider(rate.provider);
                        setSelectedType(rate.rate_type);
                      }}
                    >
                      <td>{rate.provider}</td>
                      <td>{rate.rate_type}</td>
                      <td>{Number(rate.rate_value).toFixed(2)}%</td>
                      <td>{new Date(rate.last_updated).toLocaleDateString()}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        <div className="panel chartPanel">
          <div className="panelHeader">
            <h2>30-Day History</h2>
            <span>{selectedProvider || "Provider"} - {selectedType || "Type"}</span>
          </div>
          {historyLoading && <div className="state">Loading history...</div>}
          {historyError && <div className="state error">History error: {historyError}</div>}
          {!historyLoading && !historyError && chartData.length === 0 && (
            <div className="state">No records found for this provider and type in its latest 30-day data window.</div>
          )}
          {!historyLoading && !historyError && chartData.length > 0 && (
            <div className="chart">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={chartData} margin={{ top: 12, right: 18, left: 0, bottom: 8 }}>
                  <CartesianGrid stroke="#e2e8f0" strokeDasharray="3 3" />
                  <XAxis dataKey="date" tick={{ fontSize: 12 }} minTickGap={24} />
                  <YAxis tick={{ fontSize: 12 }} domain={["dataMin", "dataMax"]} width={42} />
                  <Tooltip />
                  <Line
                    type="monotone"
                    dataKey="rate"
                    stroke="#2563eb"
                    strokeWidth={2}
                    dot={{ r: 3 }}
                    activeDot={{ r: 5 }}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>
      </section>
    </main>
  );
}
