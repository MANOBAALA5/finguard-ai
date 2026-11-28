import sqlite3
from app.config import settings
from app.schemas import TransactionEvent, FraudVerdict, OfficerDecision


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(settings.SQLITE_DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_connection() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS customers (
                user_id TEXT PRIMARY KEY,
                full_name TEXT NOT NULL,
                home_city TEXT NOT NULL,
                avg_spend_inr REAL NOT NULL,
                known_device TEXT NOT NULL,
                account_status TEXT DEFAULT 'ACTIVE'
            );

            CREATE TABLE IF NOT EXISTS transactions (
                txn_id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                amount_inr REAL NOT NULL,
                merchant TEXT NOT NULL,
                category TEXT NOT NULL,
                city TEXT NOT NULL,
                device_id TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                status TEXT DEFAULT 'CLEARED',
                risk_score INTEGER DEFAULT 0,
                ai_verdict_json TEXT
            );

            CREATE TABLE IF NOT EXISTS audit_logs (
                audit_id INTEGER PRIMARY KEY AUTOINCREMENT,
                txn_id TEXT NOT NULL,
                officer_id TEXT NOT NULL,
                decision TEXT NOT NULL,
                notes TEXT,
                decided_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
        """)

        # Seed baseline KYC profiles if empty
        count = conn.execute("SELECT COUNT(*) FROM customers").fetchone()[0]
        if count == 0:
            conn.executemany(
                "INSERT INTO customers VALUES (?, ?, ?, ?, ?, ?)",
                [
                    ("CUST_101", "Arjun Mehta", "Chennai", 2400.0, "DEV_IPHONE_15", "ACTIVE"),
                    ("CUST_102", "Priya Nair", "Bengaluru", 4800.0, "DEV_PIXEL_8", "ACTIVE"),
                    ("CUST_103", "Rohan Sharma", "Mumbai", 1500.0, "DEV_GALAXY_S24", "ACTIVE"),
                ],
            )
            conn.executemany(
                "INSERT INTO transactions (txn_id, user_id, amount_inr, merchant, category, city, device_id, timestamp, status) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                [
                    ("TXN_HIST_01", "CUST_101", 1850.0, "Swiggy Instamart", "Groceries", "Chennai", "DEV_IPHONE_15", "2026-11-27T10:15:00", "CLEARED"),
                    ("TXN_HIST_02", "CUST_101", 2600.0, "Shell Fuel Station", "Fuel", "Chennai", "DEV_IPHONE_15", "2026-11-28T09:30:00", "CLEARED"),
                    ("TXN_HIST_03", "CUST_102", 4200.0, "Amazon India", "Retail", "Bengaluru", "DEV_PIXEL_8", "2026-11-27T18:00:00", "CLEARED"),
                    ("TXN_HIST_04", "CUST_103", 1200.0, "Zomato", "Dining", "Mumbai", "DEV_GALAXY_S24", "2026-11-28T13:10:00", "CLEARED"),
                ],
            )


def get_customer_profile(user_id: str) -> dict | None:
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM customers WHERE user_id = ?", (user_id,)).fetchone()
        return dict(row) if row else None


def get_recent_transactions(user_id: str, limit: int = 5) -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT txn_id, amount_inr, merchant, city, device_id, timestamp, status FROM transactions WHERE user_id = ? ORDER BY timestamp DESC LIMIT ?",
            (user_id, limit),
        ).fetchall()
        return [dict(r) for r in rows]


def save_transaction(txn: TransactionEvent, status: str = "CLEARED", verdict: FraudVerdict | None = None) -> None:
    with get_connection() as conn:
        conn.execute(
            """INSERT OR REPLACE INTO transactions
               (txn_id, user_id, amount_inr, merchant, category, city, device_id, timestamp, status, risk_score, ai_verdict_json)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                txn.txn_id, txn.user_id, txn.amount_inr, txn.merchant, txn.category,
                txn.city, txn.device_id, txn.timestamp, status,
                verdict.risk_score if verdict else 0,
                verdict.model_dump_json() if verdict else None,
            ),
        )


def apply_officer_decision(decision: OfficerDecision) -> dict:
    with get_connection() as conn:
        row = conn.execute("SELECT user_id FROM transactions WHERE txn_id = ?", (decision.txn_id,)).fetchone()
        if not row:
            return {"error": f"Transaction {decision.txn_id} not found."}

        user_id = row["user_id"]
        conn.execute("UPDATE transactions SET status = ? WHERE txn_id = ?", (decision.decision, decision.txn_id))

        if decision.decision == "FROZEN_AND_DISPUTED":
            conn.execute("UPDATE customers SET account_status = 'FROZEN' WHERE user_id = ?", (user_id,))

        conn.execute(
            "INSERT INTO audit_logs (txn_id, officer_id, decision, notes) VALUES (?, ?, ?, ?)",
            (decision.txn_id, decision.officer_id, decision.decision, decision.notes),
        )
        return {"txn_id": decision.txn_id, "user_id": user_id, "new_status": decision.decision}