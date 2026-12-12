import "./KpiStrip.css";

export default function KpiStrip({ stats }) {
  const flaggedCount = stats.blocked_count + stats.review_count;
  const flagRate =
    stats.total_transactions > 0
      ? ((flaggedCount / stats.total_transactions) * 100).toFixed(1)
      : "0.0";

  return (
    <section className="kpi-grid">
      <div className="kpi-card">
        <span className="kpi-label">Total Screened</span>
        <strong className="kpi-value">{stats.total_transactions.toLocaleString()}</strong>
        <span className="kpi-meta">
          {stats.approved_count} approved · {stats.review_count} review
        </span>
      </div>

      <div className="kpi-card">
        <span className="kpi-label">Blocked Fraud Volume</span>
        <strong className="kpi-value kpi-danger">
          ${stats.blocked_volume.toLocaleString(undefined, { minimumFractionDigits: 2 })}
        </strong>
        <span className="kpi-meta">{stats.blocked_count} transactions auto-blocked</span>
      </div>

      <div className="kpi-card">
        <span className="kpi-label">Flag &amp; Hold Rate</span>
        <strong className="kpi-value kpi-warn">{flagRate}%</strong>
        <span className="kpi-meta">Threshold: &ge; 0.30 Review / &ge; 0.70 Block</span>
      </div>

      <div className="kpi-card">
        <span className="kpi-label">Avg Pipeline Latency</span>
        <strong className="kpi-value kpi-ok">{stats.avg_latency_ms.toFixed(1)} ms</strong>
        <span className="kpi-meta">MySQL window lookup + LightGBM + SHAP</span>
      </div>
    </section>
  );
}
