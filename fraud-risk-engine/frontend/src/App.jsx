import { useCallback, useEffect, useState } from "react";
import KpiStrip from "./components/KpiStrip.jsx";
import SimulatorForm from "./components/SimulatorForm.jsx";
import TransactionFeed from "./components/TransactionFeed.jsx";
import ShapDrawer from "./components/ShapDrawer.jsx";
import "./App.css";

const API_BASE = "http://127.0.0.1:8000/api";

export default function App() {
  const [stats, setStats] = useState({
    total_transactions: 0,
    approved_count: 0,
    review_count: 0,
    blocked_count: 0,
    blocked_volume: 0,
    avg_latency_ms: 0,
  });
  const [transactions, setTransactions] = useState([]);
  const [filterDecision, setFilterDecision] = useState("ALL");
  const [selectedTx, setSelectedTx] = useState(null);
  const [isHealthy, setIsHealthy] = useState(false);
  const [autoPoll, setAutoPoll] = useState(true);
  const [errorMsg, setErrorMsg] = useState("");

  const fetchDashboardData = useCallback(async () => {
    try {
      const decisionParam = filterDecision !== "ALL" ? `&decision=${filterDecision}` : "";
      const [healthRes, statsRes, txRes] = await Promise.all([
        fetch(`${API_BASE}/health`),
        fetch(`${API_BASE}/stats`),
        fetch(`${API_BASE}/transactions?limit=60${decisionParam}`),
      ]);

      if (!healthRes.ok || !statsRes.ok || !txRes.ok) {
        throw new Error("Backend API returned an error status.");
      }

      const healthData = await healthRes.json();
      const statsData = await statsRes.json();
      const txData = await txRes.json();

      setIsHealthy(Boolean(healthData.model_loaded));
      setStats(statsData);
      setTransactions(txData);
      setErrorMsg("");
    } catch (err) {
      setIsHealthy(false);
      setErrorMsg("Cannot reach FastAPI backend on port 8000.");
    }
  }, [filterDecision]);

  useEffect(() => {
    fetchDashboardData();
  }, [fetchDashboardData]);

  useEffect(() => {
    if (!autoPoll) return undefined;
    const timer = setInterval(fetchDashboardData, 2500);
    return () => clearInterval(timer);
  }, [autoPoll, fetchDashboardData]);

  const handleNewTransaction = async (payload) => {
    const res = await fetch(`${API_BASE}/transactions`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });

    if (!res.ok) {
      const errBody = await res.json().catch(() => ({}));
      throw new Error(errBody.detail || "Transaction rejected by server.");
    }

    const createdTx = await res.json();
    setSelectedTx(createdTx);
    await fetchDashboardData();
    return createdTx;
  };

  const handleClearLedger = async () => {
    await fetch(`${API_BASE}/transactions`, { method: "DELETE" });
    setSelectedTx(null);
    await fetchDashboardData();
  };

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="topbar-left">
          <div className="brand-mark">SP</div>
          <div>
            <h1 className="brand-title">SafePay Risk Gateway</h1>
            <p className="brand-subtitle">
              Real-Time LightGBM + SHAP Transaction Scoring Engine
            </p>
          </div>
        </div>

        <div className="topbar-controls">
          <span className={`status-pill ${isHealthy ? "status-online" : "status-offline"}`}>
            <span className="status-dot" />
            {isHealthy ? "ML Engine Ready" : "Engine Offline"}
          </span>

          <label className="poll-toggle">
            <input
              type="checkbox"
              checked={autoPoll}
              onChange={(e) => setAutoPoll(e.target.checked)}
            />
            <span>Live Stream (2.5s)</span>
          </label>

          <button type="button" className="btn-ghost" onClick={handleClearLedger}>
            Reset Ledger
          </button>
        </div>
      </header>

      {errorMsg && <div className="error-banner">{errorMsg}</div>}

      <main className="main-content">
        <KpiStrip stats={stats} />

        <div className="workspace-grid">
          <SimulatorForm onSubmitTransaction={handleNewTransaction} />
          <TransactionFeed
            transactions={transactions}
            filterDecision={filterDecision}
            onFilterChange={setFilterDecision}
            selectedId={selectedTx?.id ?? null}
            onSelectTransaction={setSelectedTx}
          />
        </div>
      </main>

      <ShapDrawer transaction={selectedTx} onClose={() => setSelectedTx(null)} />
    </div>
  );
}
