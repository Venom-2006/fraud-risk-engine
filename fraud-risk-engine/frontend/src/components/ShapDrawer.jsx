import "./ShapDrawer.css";

export default function ShapDrawer({ transaction, onClose }) {
  if (!transaction) return null;

  const maxAbsImpact = Math.max(
    0.01,
    ...transaction.shap_reasons.map((r) => Math.abs(r.impact))
  );

  return (
    <div className="drawer-backdrop" onClick={onClose}>
      <aside className="shap-drawer" onClick={(e) => e.stopPropagation()}>
        <div className="drawer-header">
          <div>
            <span className="drawer-eyebrow">Explainable AI Audit</span>
            <h3>Transaction #{transaction.id}</h3>
          </div>
          <button type="button" className="close-btn" onClick={onClose}>
            &times;
          </button>
        </div>

        <div className="drawer-summary">
          <div className="summary-box">
            <span>Fraud Probability</span>
            <strong>{(transaction.fraud_probability * 100).toFixed(2)}%</strong>
          </div>
          <div className="summary-box">
            <span>Policy Action</span>
            <strong className={`text-${transaction.decision.toLowerCase()}`}>
              {transaction.decision}
            </strong>
          </div>
        </div>

        <div className="context-grid">
          <div className="context-item">
            <span>Sender</span>
            <code>{transaction.sender_id}</code>
          </div>
          <div className="context-item">
            <span>Amount</span>
            <code>${transaction.amount.toLocaleString()}</code>
          </div>
          <div className="context-item">
            <span>1h Velocity</span>
            <code>{transaction.tx_count_1h} tx</code>
          </div>
          <div className="context-item">
            <span>Spend Ratio</span>
            <code>{transaction.amount_vs_user_avg}x avg</code>
          </div>
        </div>

        <div className="shap-section">
          <h4>Top SHAP Feature Drivers (Log-Odds Impact)</h4>
          <p className="shap-caption">
            Positive values push risk higher; negative values indicate legitimate behavior.
          </p>

          <div className="driver-list">
            {transaction.shap_reasons.map((driver) => {
              const isRiskUp = driver.impact >= 0;
              const widthPct = Math.min(100, (Math.abs(driver.impact) / maxAbsImpact) * 100);
              return (
                <div key={driver.feature} className="driver-card">
                  <div className="driver-top">
                    <span className="driver-name">
                      {driver.feature} <small>(val: {driver.value})</small>
                    </span>
                    <span className={`driver-impact ${isRiskUp ? "imp-pos" : "imp-neg"}`}>
                      {isRiskUp ? `+${driver.impact.toFixed(4)}` : driver.impact.toFixed(4)}
                    </span>
                  </div>
                  <div className="driver-bar-track">
                    <div
                      className={`driver-bar-fill ${isRiskUp ? "bar-pos" : "bar-neg"}`}
                      style={{ width: `${widthPct}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </aside>
    </div>
  );
}
