# FinGuard AI — Real-Time Payment Fraud & AML Investigator

[![Live Demo](https://img.shields.io/badge/Live_Demo-Render_Cloud-10b981?style=for-the-badge)](https://finguard-ai-t97d.onrender.com)
[![Python 3.11](https://img.shields.io/badge/Python-3.11-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-SSE_Streaming-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![ChromaDB](https://img.shields.io/badge/ChromaDB-Vector_RAG-f59e0b?style=for-the-badge)](https://www.trychroma.com/)

**Live Production Dashboard:** [https://finguard-ai-t97d.onrender.com](https://finguard-ai-t97d.onrender.com)  
*(Note: Hosted on Render's free tier—allow ~30–50 seconds for cold-start wake-up on the initial visit.)*

**FinGuard AI** is an event-driven, real-time payment fraud detection and Anti-Money Laundering (AML) triage platform built for FinTech risk operations. It combines sub-millisecond deterministic anomaly filtering, relational SQLite OLTP customer ledgers, persistent ChromaDB regulatory RAG, constrained LLM structured verdicts, and Human-in-the-Loop (HITL) officer governance.

---

## Executive & Financial Business Case (MBA Finance Perspective)

Modern digital payment networks face an asymmetric unit-economics trade-off:
1. **False Negatives (Missed Fraud):** Uncaught Account Takeover (ATO) and Card-Not-Present (CNP) attacks trigger direct chargeback losses under card-network liability rules (`VISA-CB-10.4`) and regulatory penalties.
2. **False Positives (Customer Friction):** Over-aggressive static rules block legitimate high-value transactions from trusted customers, destroying interchange revenue and customer lifetime value (LTV).
3. **Operational Triage Latency:** Manual fraud analysts spend 15–20 minutes per alert cross-referencing customer KYC profiles, velocity history, and RBI/AML circulars.

**How FinGuard AI Solves It:**
* **Cost & Latency Optimization:** A `<1 ms` deterministic fast-path clears routine low-risk transactions at `$0` LLM inference cost, reserving autonomous AI investigation strictly for multi-factor anomalies.
* **Precision Risk Scoring:** Cross-verifies customer KYC baselines against regulatory exemptions (e.g., `Policy AML-2025-07` VIP home-city known-device exemption) to minimize false positives while escalating genuine threats with quantified `financial_exposure_inr`.
* **Regulatory Auditability:** Enforces a strict separation of duties—the AI agent uses read-only diagnostic tools, while account freezes require explicit Risk Officer sign-off recorded in an immutable SQLite compliance log (`audit_logs`).

---

## System Architecture

```text
Incoming Payment Event (POST /api/transactions/simulate or 5s Live Stream)
       │
       ▼
┌──────────────────────────────────────────────────────────────────────┐
│ Tier 1: Sub-Millisecond Deterministic Triage Engine (triage_engine)  │
│ • Evaluates High-Value Amount, Spend Spike Ratio, Geo & Device Delta │
│ • Clears routine payments in <1 ms ($0 API cost)                     │
└──────┬───────────────────────────────────────────────────────┬───────┘
       │ Safe (CLEARED)                                        │ Anomaly Flagged
       ▼                                                       ▼
  SQLite OLTP Ledger                            ┌──────────────────────────────────────────┐
  & Real-Time SSE Push                          │ Tier 2: Autonomous Fraud Agent           │
                                                │ • Tool 1: SQLite KYC & Txn History       │
                                                │ • Tool 2: ChromaDB RBI/AML Policy RAG    │
                                                │ • Phase 2: Constrained Pydantic Verdict  │
                                                └────────────────────┬─────────────────────┘
                                                                     │
                                                                     ▼
                                                ┌──────────────────────────────────────────┐
                                                │ Tier 3: Human-in-the-Loop Command UI     │
                                                │ • Live SSE Alert Escalation Card         │
                                                │ • Officer Sign-Off (Freeze / Approve)    │
                                                │ • Immutable Regulatory Audit Trail       │
                                                └──────────────────────────────────────────┘