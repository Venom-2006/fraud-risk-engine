import { useState } from "react";
import "./SimulatorForm.css";

const TX_TYPES = ["PAYMENT", "TRANSFER", "CASH_OUT", "DEBIT", "CASH_IN"];

export default function SimulatorForm({ onSubmitTransaction }) {
  const [senderId, setSenderId] = useState("C10012");
  const [recipientId, setRecipientId] = useState("M90045");
  const [txType, setTxType] = useState("PAYMENT");
  const [amount, setAmount] = useState("145.50");
  const [hourOverride, setHourOverride] = useState("14");
  const [submitting, setSubmitting] = useState(false);
  const [formError, setFormError] = useState("");

  const applyPreset = (preset) => {
    setFormError("");
    if (preset === "legit") {
      setSenderId("C10012");
      setRecipientId("M90045");
      setTxType("PAYMENT");
      setAmount("120.00");
      setHourOverride("14");
    } else if (preset === "review") {
      setSenderId("C10012");
      setRecipientId("C88410");
      setTxType("CASH_OUT");
      setAmount("4200.00");
      setHourOverride("22");
    } else if (preset === "fraud") {
      setSenderId("C10012");
      setRecipientId("C99104");
      setTxType("TRANSFER");
      setAmount("68500.00");
      setHourOverride("2");
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setFormError("");
    setSubmitting(true);

    try {
      const payload = {
        idempotency_key: `ui-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
        sender_id: senderId.trim(),
        recipient_id: recipientId.trim(),
        tx_type: txType,
        amount: parseFloat(amount),
        hour_override: hourOverride === "" ? null : parseInt(hourOverride, 10),
      };
      await onSubmitTransaction(payload);
    } catch (err) {
      setFormError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <aside className="sim-panel">
      <div className="panel-header">
        <h2>Transaction Simulator</h2>
        <p>Submit live events or test behavioral edge cases</p>
      </div>

      <div className="preset-row">
        <button type="button" className="preset-btn" onClick={() => applyPreset("legit")}>
          Normal Spend
        </button>
        <button type="button" className="preset-btn" onClick={() => applyPreset("review")}>
          Suspicious Cash-Out
        </button>
        <button type="button" className="preset-btn preset-danger" onClick={() => applyPreset("fraud")}>
          Off-Hour Drain
        </button>
      </div>

      <form className="sim-form" onSubmit={handleSubmit}>
        <div className="field-group">
          <label htmlFor="sender-id">Sender Account ID</label>
          <input
            id="sender-id"
            type="text"
            value={senderId}
            onChange={(e) => setSenderId(e.target.value)}
            required
          />
        </div>

        <div className="field-group">
          <label htmlFor="recipient-id">Recipient ID</label>
          <input
            id="recipient-id"
            type="text"
            value={recipientId}
            onChange={(e) => setRecipientId(e.target.value)}
            required
          />
        </div>

        <div className="field-row">
          <div className="field-group">
            <label htmlFor="tx-type">Transaction Type</label>
            <select
              id="tx-type"
              value={txType}
              onChange={(e) => setTxType(e.target.value)}
            >
              {TX_TYPES.map((t) => (
                <option key={t} value={t}>
                  {t}
                </option>
              ))}
            </select>
          </div>

          <div className="field-group">
            <label htmlFor="tx-hour">Hour (0–23)</label>
            <input
              id="tx-hour"
              type="number"
              min="0"
              max="23"
              value={hourOverride}
              onChange={(e) => setHourOverride(e.target.value)}
            />
          </div>
        </div>

        <div className="field-group">
          <label htmlFor="tx-amount">Amount (USD)</label>
          <input
            id="tx-amount"
            type="number"
            step="0.01"
            min="0.01"
            value={amount}
            onChange={(e) => setAmount(e.target.value)}
            required
          />
        </div>

        {formError && <p className="form-error">{formError}</p>}

        <button type="submit" className="submit-btn" disabled={submitting}>
          {submitting ? "Scoring..." : "Evaluate Transaction"}
        </button>
      </form>
    </aside>
  );
}
