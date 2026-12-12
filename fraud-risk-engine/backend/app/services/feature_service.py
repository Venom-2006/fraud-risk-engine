from datetime import datetime, timedelta, timezone
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import Transaction


async def extract_behavioral_features(
    db: AsyncSession,
    sender_id: str,
    amount: float,
    tx_type: str,
    hour_override: int | None = None,
) -> dict:
    """Computes rolling 1-hour sender velocity and historical spend ratio via MySQL indexes."""
    now_utc = datetime.now(timezone.utc).replace(tzinfo=None)
    one_hour_ago = now_utc - timedelta(hours=1)

    # 1. Count sender transactions in the past 60 minutes (uses idx_sender_created)
    recent_stmt = select(func.count(Transaction.id)).where(
        Transaction.sender_id == sender_id,
        Transaction.created_at >= one_hour_ago,
    )
    recent_res = await db.execute(recent_stmt)
    prior_1h_count = int(recent_res.scalar() or 0)
    tx_count_1h = prior_1h_count + 1

    # 2. Historical baseline spend for sender
    hist_stmt = select(
        func.count(Transaction.id),
        func.avg(Transaction.amount),
    ).where(Transaction.sender_id == sender_id)
    hist_res = await db.execute(hist_stmt)
    prior_total_count, prior_avg_amount = hist_res.one()

    if prior_total_count and prior_avg_amount is not None and float(prior_avg_amount) > 0:
        amount_vs_user_avg = round(float(amount) / float(prior_avg_amount), 4)
    else:
        amount_vs_user_avg = 1.0

    hour_of_day = hour_override if hour_override is not None else now_utc.hour

    return {
        "amount": float(amount),
        "hour_of_day": int(hour_of_day),
        "tx_count_1h": int(tx_count_1h),
        "amount_vs_user_avg": float(amount_vs_user_avg),
        "tx_type": tx_type,
    }
