import time
from app.database import init_db
from app.fraud_agent import investigate_transaction
from app.schemas import TransactionEvent
from app.triage_engine import evaluate_fast_path

TEST_CASES = [
    # 1. Legitimate routine food order (Fast-path clear)
    {"expected_fraud": False, "label": "Routine Swiggy Order", "txn": TransactionEvent(txn_id="EVAL_01", user_id="CUST_101", amount_inr=650, merchant="Swiggy", category="Food", city="Chennai", device_id="DEV_IPHONE_15", timestamp="2026-11-28T12:00:00")},
    # 2. Legitimate routine grocery order (Fast-path clear)
    {"expected_fraud": False, "label": "Routine Grocery", "txn": TransactionEvent(txn_id="EVAL_02", user_id="CUST_103", amount_inr=1100, merchant="BigBasket", category="Groceries", city="Mumbai", device_id="DEV_GALAXY_S24", timestamp="2026-11-28T12:05:00")},
    # 3. MBA Edge Case: VIP high-value laptop on KNOWN device in HOME city (Should NOT freeze!)
    {"expected_fraud": False, "label": "VIP Home-City Laptop (Known Device)", "txn": TransactionEvent(txn_id="EVAL_03", user_id="CUST_102", amount_inr=55000, merchant="Apple Store Bengaluru", category="Electronics", city="Bengaluru", device_id="DEV_PIXEL_8", timestamp="2026-11-28T12:10:00")},
    # 4. Fraud: High value + new city + unknown device
    {"expected_fraud": True, "label": "Account Takeover (Mumbai + Unknown Device)", "txn": TransactionEvent(txn_id="EVAL_04", user_id="CUST_101", amount_inr=85000, merchant="Luxury Watches", category="Jewelry", city="Mumbai", device_id="DEV_UNKNOWN_99", timestamp="2026-11-28T12:15:00")},
    # 5. Fraud: Crypto exchange from Tor browser in different city
    {"expected_fraud": True, "label": "Crypto Exfiltration (Tor + Geo Mismatch)", "txn": TransactionEvent(txn_id="EVAL_05", user_id="CUST_102", amount_inr=72000, merchant="Global Crypto X", category="Financial", city="Delhi", device_id="DEV_TOR_BROWSER", timestamp="2026-11-28T12:20:00")},
    # 6. Fraud: High-value electronics from new Linux device in Kolkata
    {"expected_fraud": True, "label": "Card-Not-Present Takeover (Kolkata)", "txn": TransactionEvent(txn_id="EVAL_06", user_id="CUST_103", amount_inr=49000, merchant="ElectroWorld", category="Electronics", city="Kolkata", device_id="DEV_NEW_LINUX", timestamp="2026-11-28T12:25:00")},
]


def run_benchmark():
    init_db()
    tp = fp = tn = fn = 0
    latencies: list[float] = []

    print("=== FinGuard AI — Automated Evaluation & Latency Benchmark ===\n")

    for case in TEST_CASES:
        t0 = time.perf_counter()
        txn: TransactionEvent = case["txn"]
        is_suspicious, flags = evaluate_fast_path(txn)

        if not is_suspicious:
            predicted_fraud = False
            path = "FAST_PATH (<1ms)"
        else:
            res = investigate_transaction(txn, flags)
            verdict = res["verdict"]
            predicted_fraud = verdict.risk_level in ["HIGH", "CRITICAL"]
            path = f"AI_AGENT ({verdict.risk_level} | {verdict.risk_score}/100)"

        elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)
        latencies.append(elapsed_ms)

        expected = case["expected_fraud"]
        if predicted_fraud and expected:
            tp += 1
        elif predicted_fraud and not expected:
            fp += 1
        elif not predicted_fraud and not expected:
            tn += 1
        else:
            fn += 1

        status_icon = "PASS" if predicted_fraud == expected else "FAIL"
        print(f"[{status_icon}] {case['label']:<42} | {path:<28} | {elapsed_ms} ms")

    precision = (tp / (tp + fp) * 100) if (tp + fp) else 0.0
    recall = (tp / (tp + fn) * 100) if (tp + fn) else 0.0
    fpr = (fp / (fp + tn) * 100) if (fp + tn) else 0.0
    avg_latency = round(sum(latencies) / len(latencies), 1)

    print("\n=== Final Benchmark Metrics (Resume & MBA Executive Summary) ===")
    print(f"TP={tp}, FP={fp}, TN={tn}, FN={fn}")
    print(f"Fraud Precision      : {precision:.1f}%")
    print(f"Fraud Recall         : {recall:.1f}%")
    print(f"False-Positive Rate  : {fpr:.1f}%")
    print(f"Mean End-to-End Lag  : {avg_latency} ms")


if __name__ == "__main__":
    run_benchmark()