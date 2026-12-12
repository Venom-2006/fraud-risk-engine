import asyncio
import time
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import case, delete, desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models import Transaction
from app.schemas import DashboardStats, DecisionType, TransactionCreate, TransactionResponse
from app.services.feature_service import extract_behavioral_features
from app.services.ml_service import ml_service
from app.services.policy_service import evaluate_policy

router = APIRouter(prefix="/api", tags=["Transactions"])


@router.post("/transactions", response_model=TransactionResponse)
async def ingest_transaction(
    payload: TransactionCreate,
    db: AsyncSession = Depends(get_db),
) -> Transaction:
    start_time = time.perf_counter()

    # 1. Idempotency check: return existing record if key was already processed
    existing_stmt = select(Transaction).where(
        Transaction.idempotency_key == payload.idempotency_key
    )
    existing_res = await db.execute(existing_stmt)
    existing_tx = existing_res.scalar_one_or_none()
    if existing_tx is not None:
        return existing_tx

    # 2. Extract real-time rolling behavioral features from MySQL
    features = await extract_behavioral_features(
        db=db,
        sender_id=payload.sender_id,
        amount=payload.amount,
        tx_type=payload.tx_type,
        hour_override=payload.hour_override,
    )

    # 3. Run CPU-bound LightGBM + SHAP inference off the async event loop
    try:
        fraud_prob, shap_drivers = await asyncio.to_thread(ml_service.predict, features)
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Inference failure: {exc}") from exc

    # 4. Enforce threshold decision policy
    decision = evaluate_policy(fraud_prob)
    latency_ms = round((time.perf_counter() - start_time) * 1000, 2)

    # 5. Persist transaction ledger entry
    tx = Transaction(
        idempotency_key=payload.idempotency_key,
        sender_id=payload.sender_id,
        recipient_id=payload.recipient_id,
        tx_type=payload.tx_type,
        amount=payload.amount,
        tx_count_1h=features["tx_count_1h"],
        amount_vs_user_avg=features["amount_vs_user_avg"],
        fraud_probability=fraud_prob,
        decision=decision,
        shap_reasons=shap_drivers,
        latency_ms=latency_ms,
    )
    db.add(tx)
    await db.commit()
    await db.refresh(tx)
    return tx


@router.get("/transactions", response_model=list[TransactionResponse])
async def list_transactions(
    limit: int = Query(default=50, ge=1, le=200),
    decision: DecisionType | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> list[Transaction]:
    stmt = select(Transaction).order_by(desc(Transaction.id)).limit(limit)
    if decision is not None:
        stmt = stmt.where(Transaction.decision == decision)

    result = await db.execute(stmt)
    return list(result.scalars().all())


@router.get("/stats", response_model=DashboardStats)
async def get_dashboard_stats(
    db: AsyncSession = Depends(get_db),
) -> DashboardStats:
    stmt = select(
        func.count(Transaction.id).label("total"),
        func.sum(case((Transaction.decision == "APPROVED", 1), else_=0)).label("approved"),
        func.sum(case((Transaction.decision == "REVIEW", 1), else_=0)).label("review"),
        func.sum(case((Transaction.decision == "BLOCKED", 1), else_=0)).label("blocked"),
        func.sum(
            case((Transaction.decision == "BLOCKED", Transaction.amount), else_=0)
        ).label("blocked_vol"),
        func.avg(Transaction.latency_ms).label("avg_lat"),
    )
    res = await db.execute(stmt)
    row = res.one()

    return DashboardStats(
        total_transactions=int(row.total or 0),
        approved_count=int(row.approved or 0),
        review_count=int(row.review or 0),
        blocked_count=int(row.blocked or 0),
        blocked_volume=round(float(row.blocked_vol or 0.0), 2),
        avg_latency_ms=round(float(row.avg_lat or 0.0), 2),
    )


@router.delete("/transactions")
async def clear_transactions(db: AsyncSession = Depends(get_db)) -> dict:
    await db.execute(delete(Transaction))
    await db.commit()
    return {"status": "cleared"}
