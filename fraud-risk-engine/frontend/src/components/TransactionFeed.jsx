import "./TransactionFeed.css";

const FILTERS = ["ALL", "APPROVED", "REVIEW", "BLOCKED"];

export default function TransactionFeed({
  transactions,
  filterDecision,
  onFilterChange,
  selectedId,
  onSelectTransaction,
}) {
  return (
    <section className="feed-panel">
      <div className="feed-header">
        <div>
          <h2>Live Decision Ledger</h2>
          <p>Click any row to inspect SHAP feature attributions</p>
        </div>

        <div className="filter-tabs">
          {FILTERS.map((f) => (
            <button
              key={f}
              type="button"
              className={`filter-tab ${filterDecision === f ? "active" : ""}`}
              onClick={() => onFilterChange(f)}
            >
              {f}
            </button>
          ))}
        </div>
      </div>

      <div className="table-wrapper">
        <table className="tx-table">
          <thead>
            <tr>
              <th>ID</th>
              <th>Route</th>
              <th>Type</th>
              <th>Amount</th>
              <th>1h Vel</th>
              <th>Risk Score</th>
              <th>Decision</th>
              <th>Latency</th>
            </tr>
          </thead>
          <tbody>
            {transactions.length === 0 ? (
              <tr>
                <td colSpan="8" className="empty-row">
                  No transactions logged yet. Submit one on the left or run{" "}
                  <code>python simulator.py</code>.
                </td>
              </tr>
            ) : (
              transactions.map((tx) => {
                const probPct = (tx.fraud_probability * 100).toFixed(1);
                return (
                  <tr
                    key={tx.id}
                    className={`tx-row ${selectedId === tx.id ? "selected" : ""}`}
                    onClick={() => onSelectTransaction(tx)}
                  >
                    <td className="mono-cell">#{tx.id}</td>
                    <td className="mono-cell">
                      {tx.sender_id} &rarr; {tx.recipient_id}
                    </td>
                    <td>
                      <span className="type-badge">{tx.tx_type}</span>
                    </td>
                    <td className="mono-cell">
                      ${tx.amount.toLocaleString(undefined, { minimumFractionDigits: 2 })}
                    </td>
                    <td className="mono-cell">{tx.tx_count_1h}x</td>
                    <td>
                      <div className="score-cell">
                        <div className="score-track">
                          <div
                            className={`score-fill decision-${tx.decision.toLowerCase()}`}
                            style={{ width: `${Math.min(100, Math.max(4, tx.fraud_probability * 100))}%` }}
                          />
                        </div>
                        <span className="mono-cell">{probPct}%</span>
                      </div>
                    </td>
                    <td>
                      <span className={`decision-pill pill-${tx.decision.toLowerCase()}`}>
                        {tx.decision}
                      </span>
                    </td>
                    <td className="mono-cell muted-cell">{tx.latency_ms.toFixed(1)} ms</td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>
    </section>
  );
}
