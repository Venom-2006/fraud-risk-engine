from pathlib import Path
import joblib
import lightgbm as lgb
import numpy as np
import pandas as pd
import shap
from sklearn.metrics import average_precision_score, classification_report, roc_auc_score
from sklearn.model_selection import train_test_split

TX_TYPES = ["PAYMENT", "TRANSFER", "CASH_OUT", "DEBIT", "CASH_IN"]
BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "data" / "paysim.csv"
ARTIFACT_PATH = BASE_DIR / "artifacts" / "fraud_model.joblib"


def generate_synthetic_paysim(n_rows: int = 150_000, seed: int = 42) -> pd.DataFrame:
    """Generates PaySim-structured transactions with realistic behavioral fraud patterns."""
    rng = np.random.default_rng(seed)
    n_users = 8_000
    users = np.array([f"C{100000 + i}" for i in range(n_users)])

    steps = np.sort(rng.integers(1, 744, size=n_rows))
    sender_idx = rng.integers(0, n_users, size=n_rows)
    user_baselines = rng.lognormal(mean=7.4, sigma=0.85, size=n_users)

    tx_type = rng.choice(
        TX_TYPES, size=n_rows, p=[0.34, 0.09, 0.35, 0.01, 0.21]
    )
    amounts = user_baselines[sender_idx] * rng.lognormal(mean=0.0, sigma=0.45, size=n_rows)
    amounts = np.round(np.clip(amounts, 5.0, 2_500_000.0), 2)

    df = pd.DataFrame({
        "step": steps,
        "type": tx_type,
        "amount": amounts,
        "nameOrig": users[sender_idx],
        "isFraud": np.zeros(n_rows, dtype=int),
    })

    # Inject fraud bursts: elevated spend spikes during off-hours on TRANSFER / CASH_OUT
    fraud_mask = rng.random(n_rows) < 0.02
    n_fraud = int(fraud_mask.sum())
    df.loc[fraud_mask, "type"] = rng.choice(["TRANSFER", "CASH_OUT"], size=n_fraud)
    df.loc[fraud_mask, "amount"] = np.round(
        user_baselines[sender_idx[fraud_mask]] * rng.uniform(5.5, 18.0, size=n_fraud), 2
    )
    df.loc[fraud_mask, "step"] = (df.loc[fraud_mask, "step"] // 24) * 24 + rng.choice(
        [0, 1, 2, 3, 4, 23], size=n_fraud
    )
    df.loc[fraud_mask, "isFraud"] = 1

    # Also inject rapid velocity bursts for a subset of fraudulent accounts
    burst_senders = rng.choice(users, size=120, replace=False)
    burst_rows = []
    for sender in burst_senders:
        base_step = int(rng.integers(10, 720))
        baseline = float(rng.uniform(400, 1500))
        for _ in range(int(rng.integers(4, 8))):
            burst_rows.append({
                "step": base_step,
                "type": "TRANSFER",
                "amount": round(baseline * float(rng.uniform(4.0, 10.0)), 2),
                "nameOrig": sender,
                "isFraud": 1,
            })

    df = pd.concat([df, pd.DataFrame(burst_rows)], ignore_index=True)
    return df.sort_values("step").reset_index(drop=True)


def load_dataset() -> pd.DataFrame:
    if DATA_PATH.exists():
        print(f"Loading PaySim CSV from {DATA_PATH}...")
        cols = ["step", "type", "amount", "nameOrig", "isFraud"]
        df = pd.read_csv(DATA_PATH, usecols=cols)
        fraud_df = df[df["isFraud"] == 1]
        legit_df = df[df["isFraud"] == 0].sample(
            n=min(600_000, len(df[df["isFraud"] == 0])),
            random_state=42,
        )
        return pd.concat([fraud_df, legit_df]).sort_values("step").reset_index(drop=True)

    print("ml/data/paysim.csv not found — generating synthetic PaySim dataset...")
    return generate_synthetic_paysim()


def engineer_features(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series, list[str]]:
    df = df.sort_values("step").reset_index(drop=True)

    # 1. Hour of day (PaySim 1 step = 1 hour)
    df["hour_of_day"] = df["step"] % 24

    # 2. Rolling 1-hour sender velocity (cumulative count in current hour window)
    df["tx_count_1h"] = df.groupby(["nameOrig", "step"]).cumcount() + 1

    # 3. Leakage-free ratio against sender's strictly prior average spend
    prior_sum = df.groupby("nameOrig")["amount"].cumsum() - df["amount"]
    prior_cnt = df.groupby("nameOrig").cumcount()
    hist_avg = np.where(prior_cnt > 0, prior_sum / prior_cnt, df["amount"])
    df["amount_vs_user_avg"] = np.round(df["amount"] / np.maximum(hist_avg, 1.0), 4)

    # 4. Deterministic one-hot encoding for transaction types
    for tx_type in TX_TYPES:
        df[f"type_{tx_type}"] = (df["type"] == tx_type).astype(int)

    feature_cols = [
        "amount",
        "hour_of_day",
        "tx_count_1h",
        "amount_vs_user_avg",
        *[f"type_{t}" for t in TX_TYPES],
    ]
    return df[feature_cols], df["isFraud"], feature_cols


def train() -> None:
    raw_df = load_dataset()
    print(f"Dataset shape: {raw_df.shape} | Fraud rate: {raw_df['isFraud'].mean():.4%}")

    X, y, feature_cols = engineer_features(raw_df)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    model = lgb.LGBMClassifier(
        n_estimators=220,
        learning_rate=0.05,
        num_leaves=31,
        subsample_for_bin=50_000,
        is_unbalance=True,
        random_state=42,
        n_jobs=-1,
        verbose=-1,
    )
    model.fit(X_train, y_train)

    probs = model.predict_proba(X_test)[:, 1]
    preds = (probs >= 0.70).astype(int)

    pr_auc = average_precision_score(y_test, probs)
    roc_auc = roc_auc_score(y_test, probs)
    print(f"\nEvaluation -> PR-AUC: {pr_auc:.4f} | ROC-AUC: {roc_auc:.4f}")
    print("\nClassification Report (Threshold = 0.70):")
    print(classification_report(y_test, preds, digits=4))

    explainer = shap.TreeExplainer(model)

    ARTIFACT_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(
        {
            "model": model,
            "explainer": explainer,
            "feature_columns": feature_cols,
            "tx_types": TX_TYPES,
        },
        ARTIFACT_PATH,
    )
    print(f"Successfully exported artifact to {ARTIFACT_PATH}")


if __name__ == "__main__":
    train()
