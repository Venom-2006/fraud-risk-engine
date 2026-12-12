from app.schemas import DecisionType

REVIEW_THRESHOLD = 0.30
BLOCK_THRESHOLD = 0.70


def evaluate_policy(fraud_probability: float) -> DecisionType:
    """Deterministic risk policy mapping model probability to payment action."""
    if fraud_probability >= BLOCK_THRESHOLD:
        return "BLOCKED"
    if fraud_probability >= REVIEW_THRESHOLD:
        return "REVIEW"
    return "APPROVED"
