from datetime import datetime, timezone
from sqlalchemy import BigInteger, DateTime, Enum, Float, Index, JSON, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base


def utc_now_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Transaction(Base):
    __tablename__ = "transactions"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    idempotency_key: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    sender_id: Mapped[str] = mapped_column(String(32), nullable=False)
    recipient_id: Mapped[str] = mapped_column(String(32), nullable=False)
    tx_type: Mapped[str] = mapped_column(
        Enum("PAYMENT", "TRANSFER", "CASH_OUT", "DEBIT", "CASH_IN", name="tx_type_enum"),
        nullable=False,
    )
    amount: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    tx_count_1h: Mapped[int] = mapped_column(BigInteger, nullable=False, default=1)
    amount_vs_user_avg: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    fraud_probability: Mapped[float] = mapped_column(Float, nullable=False)
    decision: Mapped[str] = mapped_column(
        Enum("APPROVED", "REVIEW", "BLOCKED", name="decision_enum"),
        nullable=False,
    )
    shap_reasons: Mapped[list] = mapped_column(JSON, nullable=False)
    latency_ms: Mapped[float] = mapped_column(Float, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=utc_now_naive,
        nullable=False,
    )

    __table_args__ = (
        Index("idx_sender_created", "sender_id", "created_at"),
        Index("idx_decision_created", "decision", "created_at"),
    )
