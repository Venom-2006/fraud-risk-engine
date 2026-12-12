# SentinelPay — Real-Time Transaction Fraud & Risk Scoring Engine

Full-stack real-time payment risk gateway powered by **LightGBM**, **SHAP**, **FastAPI**, **MySQL 8.0**, and **React (Vite + Vanilla CSS)**.

## Architecture
- **`ml/`**: Offline training pipeline (`train.py`) with leakage-free behavioral feature engineering, class-imbalance handling, PR-AUC evaluation, and `joblib` export (`model` + `shap.TreeExplainer`).
- **`backend/`**: Async **FastAPI** + **SQLAlchemy (aiomysql)** service computing rolling 1-hour sender velocity (`tx_count_1h`) and historical spend ratios (`amount_vs_user_avg`) via composite-indexed MySQL queries, running LightGBM + SHAP inference off the event loop, and enforcing deterministic thresholds (`APPROVED < 0.30`, `REVIEW 0.30-0.70`, `BLOCKED >= 0.70`).
- **`frontend/`**: **React + Vite** operations console with live KPI tracking, interactive transaction presets, filterable decision ledger, and a SHAP feature attribution drawer.

## Quick Start

### 1. Create MySQL Database
```sql
CREATE DATABASE IF NOT EXISTS fraud_engine CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### 2. Train & Export ML Model
```bash
cd ml
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
python train.py
```
*(Optional: Download the Kaggle PaySim dataset and place it at `ml/data/paysim.csv` before running `train.py`. If absent, `train.py` automatically generates a realistic PaySim-structured synthetic dataset.)*

### 3. Start FastAPI Backend
```bash
cd backend
cp .env.example .env
# Update DATABASE_URL in .env with your MySQL credentials
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### 4. Start React Console
```bash
cd frontend
npm install
npm run dev
```

### 5. Stream Simulated Traffic (Optional)
```bash
cd backend
source venv/bin/activate
python simulator.py --count 50 --delay 0.3
```
