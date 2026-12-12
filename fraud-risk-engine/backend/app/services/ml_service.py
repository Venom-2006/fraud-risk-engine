import os
from pathlib import Path
import joblib
import numpy as np
import pandas as pd


class FraudMLService:
    def __init__(self) -> None:
        self.model = None
        self.explainer = None
        self.feature_columns: list[str] = []
        self.tx_types: list[str] = []

    def load_artifact(self) -> None:
        default_path = Path(__file__).resolve().parents[3] / "ml" / "artifacts" / "fraud_model.joblib"
        artifact_path = Path(os.getenv("MODEL_ARTIFACT_PATH", str(default_path))).resolve()

        if not artifact_path.exists():
            raise FileNotFoundError(
                f"Model artifact not found at {artifact_path}. Run `python ml/train.py` first."
            )

        bundle = joblib.load(artifact_path)
        self.model = bundle["model"]
        self.explainer = bundle["explainer"]
        self.feature_columns = bundle["feature_columns"]
        self.tx_types = bundle["tx_types"]

    @property
    def is_ready(self) -> bool:
        return self.model is not None and self.explainer is not None

    def predict(self, features: dict) -> tuple[float, list[dict]]:
        if not self.is_ready:
            raise RuntimeError("ML model artifact is not loaded.")

        row: dict[str, float | int] = {
            "amount": features["amount"],
            "hour_of_day": features["hour_of_day"],
            "tx_count_1h": features["tx_count_1h"],
            "amount_vs_user_avg": features["amount_vs_user_avg"],
        }
        for tx_t in self.tx_types:
            row[f"type_{tx_t}"] = 1 if features["tx_type"] == tx_t else 0

        df = pd.DataFrame([row])[self.feature_columns]

        prob = float(self.model.predict_proba(df)[0, 1])

        # Compute SHAP log-odds contributions safely across SHAP/LightGBM versions
        raw_shap = self.explainer.shap_values(df)
        if isinstance(raw_shap, list):
            sv = np.asarray(raw_shap[1][0], dtype=float)
        elif np.asarray(raw_shap).ndim == 3:
            sv = np.asarray(raw_shap)[0, :, 1].astype(float)
        else:
            sv = np.asarray(raw_shap)[0].astype(float)

        drivers = []
        for idx, col in enumerate(self.feature_columns):
            drivers.append({
                "feature": col,
                "value": round(float(df.iloc[0][col]), 4),
                "impact": round(float(sv[idx]), 4),
            })

        # Sort by absolute SHAP magnitude descending and keep top 4 drivers
        drivers.sort(key=lambda item: abs(item["impact"]), reverse=True)
        return round(prob, 4), drivers[:4]


ml_service = FraudMLService()
