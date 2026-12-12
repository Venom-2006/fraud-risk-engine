import argparse
import asyncio
import random
import uuid
import httpx

API_URL = "http://127.0.0.1:8000/api/transactions"
USERS = [f"C{10010 + i}" for i in range(25)]
MERCHANTS = [f"M{90010 + i}" for i in range(40)]


async def send_tx(client: httpx.AsyncClient, payload: dict) -> None:
    try:
        res = await client.post(API_URL, json=payload, timeout=5.0)
        res.raise_for_status()
        data = res.json()
        print(
            f"[{data['decision']:8s}] {data['sender_id']} -> {data['recipient_id']} | "
            f"{data['tx_type']:8s} | ${data['amount']:10,.2f} | "
            f"Prob: {data['fraud_probability']:.2%} | {data['latency_ms']} ms"
        )
    except Exception as exc:
        print(f"[ERROR] {exc}")


async def run_simulation(total: int, delay: float, fraud_rate: float) -> None:
    async with httpx.AsyncClient() as client:
        for _ in range(total):
            sender = random.choice(USERS)
            is_attack = random.random() < fraud_rate

            if is_attack:
                # Simulate off-hour high-value TRANSFER/CASH_OUT velocity burst
                burst_len = random.randint(2, 4)
                for _ in range(burst_len):
                    payload = {
                        "idempotency_key": f"sim-{uuid.uuid4().hex[:16]}",
                        "sender_id": sender,
                        "recipient_id": f"C{random.randint(80000, 99999)}",
                        "tx_type": random.choice(["TRANSFER", "CASH_OUT"]),
                        "amount": round(random.uniform(18_000, 95_000), 2),
                        "hour_override": random.choice([1, 2, 3, 23]),
                    }
                    await send_tx(client, payload)
                    await asyncio.sleep(0.12)
            else:
                payload = {
                    "idempotency_key": f"sim-{uuid.uuid4().hex[:16]}",
                    "sender_id": sender,
                    "recipient_id": random.choice(MERCHANTS),
                    "tx_type": random.choice(["PAYMENT", "CASH_IN", "DEBIT"]),
                    "amount": round(random.uniform(15, 650), 2),
                    "hour_override": random.randint(9, 20),
                }
                await send_tx(client, payload)

            await asyncio.sleep(delay)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Stream simulated transactions to Fraud Engine")
    parser.add_argument("--count", type=int, default=40, help="Number of traffic events to send")
    parser.add_argument("--delay", type=float, default=0.4, help="Seconds between events")
    parser.add_argument("--fraud-rate", type=float, default=0.22, help="Probability of fraud burst")
    args = parser.parse_args()

    asyncio.run(run_simulation(args.count, args.delay, args.fraud_rate))
