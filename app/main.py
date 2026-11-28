import asyncio
import json
import random
import uuid
from datetime import datetime
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from app.config import BASE_DIR
from app.database import (
    init_db, get_connection, save_transaction, apply_officer_decision
)
from app.fraud_agent import investigate_transaction
from app.schemas import TransactionEvent, OfficerDecision
from app.triage_engine import evaluate_fast_path

app = FastAPI(title="FinGuard AI — Real-Time Payment Fraud & Dispute Investigator", version="1.0.0")
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")

# Active SSE subscriber queues for real-time dashboard push
subscribers: list[asyncio.Queue] = []
stream_running: bool = False


async def broadcast_event(event_type: str, payload: dict) -> None:
    message = f"event: {event_type}\ndata: {json.dumps(payload)}\n\n"
    for queue in list(subscribers):
        await queue.put(message)


async def process_transaction(txn: TransactionEvent) -> dict:
    is_suspicious, flags = evaluate_fast_path(txn)

    if not is_suspicious:
        save_transaction(txn, status="CLEARED", verdict=None)
        event_data = {"transaction": txn.model_dump(), "status": "CLEARED", "flags": [], "verdict": None, "telemetry": None}
        await broadcast_event("transaction_processed", event_data)
        return event_data

    # Run AI Investigator off the main event loop so streaming stays responsive
    agent_result = await asyncio.to_thread(investigate_transaction, txn, flags)
    verdict = agent_result["verdict"]
    telemetry = agent_result["telemetry"]

    status = "PENDING_REVIEW" if verdict.risk_level in ["HIGH", "CRITICAL"] else "CLEARED"
    save_transaction(txn, status=status, verdict=verdict)

    event_data = {
        "transaction": txn.model_dump(),
        "status": status,
        "flags": flags,
        "verdict": verdict.model_dump(),
        "telemetry": telemetry,
    }
    await broadcast_event("transaction_processed", event_data)
    return event_data


def _generate_sample_txn(force_fraud: bool = False) -> TransactionEvent:
    scenarios_normal = [
        ("CUST_101", 1450.0, "Swiggy", "Food", "Chennai", "DEV_IPHONE_15"),
        ("CUST_102", 3200.0, "Amazon India", "Retail", "Bengaluru", "DEV_PIXEL_8"),
        ("CUST_103", 950.0, "Uber India", "Transport", "Mumbai", "DEV_GALAXY_S24"),
    ]
    scenarios_fraud = [
        ("CUST_101", 88500.0, "Luxury Watches Mumbai", "Jewelry", "Mumbai", "DEV_UNKNOWN_X9"),
        ("CUST_102", 64000.0, "Global Crypto Exchange", "Financial", "Delhi", "DEV_TOR_BROWSER"),
        ("CUST_103", 52000.0, "Apple Store Online", "Electronics", "Kolkata", "DEV_NEW_LINUX"),
    ]
    pool = scenarios_fraud if force_fraud else scenarios_normal
    user_id, amt, merchant, cat, city, dev = random.choice(pool)
    return TransactionEvent(
        txn_id=f"TXN_{uuid.uuid4().hex[:6].upper()}",
        user_id=user_id,
        amount_inr=amt,
        merchant=merchant,
        category=cat,
        city=city,
        device_id=dev,
        timestamp=datetime.now().isoformat(timespec="seconds"),
    )


async def _background_simulator():
    global stream_running
    while stream_running:
        # 75% normal traffic, 25% suspicious anomaly traffic
        txn = _generate_sample_txn(force_fraud=(random.random() < 0.25))
        await process_transaction(txn)
        await asyncio.sleep(5)


@app.on_event("startup")
def startup_event():
    init_db()


@app.get("/")
def serve_dashboard():
    return FileResponse(str(BASE_DIR / "static" / "index.html"))


@app.get("/api/state")
def get_initial_state():
    with get_connection() as conn:
        txns = [dict(r) for r in conn.execute("SELECT * FROM transactions ORDER BY timestamp DESC LIMIT 20").fetchall()]
        customers = [dict(r) for r in conn.execute("SELECT * FROM customers").fetchall()]
        audits = [dict(r) for r in conn.execute("SELECT * FROM audit_logs ORDER BY audit_id DESC LIMIT 15").fetchall()]
    return {"transactions": txns, "customers": customers, "audit_logs": audits, "stream_running": stream_running}


@app.get("/api/stream")
async def sse_stream():
    queue: asyncio.Queue = asyncio.Queue()
    subscribers.append(queue)

    async def event_generator():
        try:
            while True:
                msg = await queue.get()
                yield msg
        except asyncio.CancelledError:
            subscribers.remove(queue)

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@app.post("/api/stream/toggle")
async def toggle_stream():
    global stream_running
    stream_running = not stream_running
    if stream_running:
        asyncio.create_task(_background_simulator())
    return {"stream_running": stream_running}


@app.post("/api/transactions/simulate")
async def simulate_single_transaction(fraud: bool = False):
    txn = _generate_sample_txn(force_fraud=fraud)
    return await process_transaction(txn)


@app.post("/api/decisions")
async def submit_officer_decision(decision: OfficerDecision):
    result = apply_officer_decision(decision)
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    await broadcast_event("decision_applied", result)
    return result