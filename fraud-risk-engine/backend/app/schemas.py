from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field

TxType = Literal["PAYMENT", "TRANSFER", "CASH_OUT", "DEBIT", "CASH_IN"]
DecisionType = Literal["APPROVED", "REVIEW", "BLOCKED"]


class TransactionCreate(BaseModel):
    idempotency_key: str = Field(..., min_length=4, max_length=64)
    sender_id: str = Field(..., min_length=2, max_length=32)
    recipient_id: str = Field(..., min_length=2, max_length=32)
    tx_type: TxType
    amount: float = Field(..., gt=0, le=10_000_000)
    hour_override: int | None = Field(default=None, ge=0, le=23)


class ShapDriver(BaseModel):
    feature: str
    value: float
    impact: float


class TransactionResponse(BaseModel):
    id: int
    idempotency_key: str
    sender_id: str
    recipient_id: str
    tx_type: TxType
    amount: float
    tx_count_1h: int
    amount_vs_user_avg: float
    fraud_probability: float
    decision: DecisionType
    shap_reasons: list[ShapDriver]
    latency_ms: float
    created_at: datetime

    model_config = {"from_attributes": True}


class DashboardStats(BaseModel):
    total_transactions: int
    approved_count: int
    review_count: int
    blocked_count: int
    blocked_volume: float
    avg_latency_ms: float
