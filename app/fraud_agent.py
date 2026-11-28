import json
import time
from google import genai
from google.genai import errors, types
from app.config import settings
from app.database import get_customer_profile, get_recent_transactions
from app.rag_engine import search_compliance_rules
from app.schemas import TransactionEvent, FraudVerdict

client = genai.Client(api_key=settings.GEMINI_API_KEY)


# --- AGENT TOOLS (Read-Only Diagnostic Tools) ---
def fetch_customer_history(user_id: str) -> dict:
    """Fetches a customer's KYC profile, home city, average spend, known device, and last 5 transactions.

    Args:
        user_id: Exact customer ID (e.g., 'CUST_101').
    """
    profile = get_customer_profile(user_id)
    if not profile:
        return {"error": f"Customer '{user_id}' not found in KYC database."}
    recent = get_recent_transactions(user_id, limit=5)
    return {"kyc_profile": profile, "recent_transactions": recent}


def lookup_compliance_policy(scenario_query: str) -> dict:
    """Searches official RBI, AML, and card-network chargeback compliance rules for a fraud scenario.

    Args:
        scenario_query: Description of the suspicious payment pattern (e.g., 'high value new device different city').
    """
    matches = search_compliance_rules(scenario_query, top_k=2)
    return {"matching_policies": matches}


TOOL_REGISTRY = {
    "fetch_customer_history": fetch_customer_history,
    "lookup_compliance_policy": lookup_compliance_policy,
}


def _call_gemini_with_fallback(contents: list, config: types.GenerateContentConfig):
    for model_name in settings.CHAT_MODELS:
        try:
            return client.models.generate_content(
                model=model_name,
                contents=contents,
                config=config,
            )
        except errors.APIError as e:
            if e.code in [404, 429, 503]:
                continue
            raise
    raise RuntimeError("All configured Gemini fallback models are currently unavailable.")


def investigate_transaction(txn: TransactionEvent, fast_path_flags: list[str], max_steps: int = 5) -> dict:
    """Runs the autonomous Fraud Investigator Agent and returns a validated FraudVerdict + telemetry."""
    start_time = time.perf_counter()
    tools_used: list[str] = []

    investigation_prompt = (
        f"Investigate this flagged payment transaction:\n"
        f"{txn.model_dump_json(indent=2)}\n\n"
        f"Fast-Path Triage Flags Triggered: {fast_path_flags}\n\n"
        f"Step 1: Call 'fetch_customer_history' for user_id='{txn.user_id}'.\n"
        f"Step 2: Call 'lookup_compliance_policy' to find the exact RBI/AML/Visa rule matching this pattern.\n"
        f"Step 3: Summarize your complete findings clearly once both checks are done."
    )

    tool_config = types.GenerateContentConfig(
        system_instruction=(
            "You are a Principal Financial Fraud & AML Investigator. "
            "Always verify both the customer's KYC/transaction history AND the official compliance policy "
            "before reaching a conclusion. Never guess rules or customer history."
        ),
        tools=[fetch_customer_history, lookup_compliance_policy],
        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        temperature=0.0,
    )

    contents: list = [investigation_prompt]
    step = 1
    evidence_summary = ""

    while step <= max_steps:
        response = _call_gemini_with_fallback(contents, tool_config)

        if response.function_calls:
            contents.append(response.candidates[0].content)
            fn_responses = []

            for fn_call in response.function_calls:
                fn_name = fn_call.name
                fn_args = dict(fn_call.args)
                tools_used.append(f"{fn_name}({json.dumps(fn_args)})")

                target_fn = TOOL_REGISTRY.get(fn_name)
                output = target_fn(**fn_args) if target_fn else {"error": f"Unknown tool '{fn_name}'"}

                fn_responses.append(
                    types.Part.from_function_response(name=fn_name, response=output)
                )

            contents.append(types.Content(role="user", parts=fn_responses))
            step += 1
        else:
            evidence_summary = response.text or "Investigation completed."
            break

    # Phase 2: Constrained Decoding into strict FraudVerdict JSON schema
    verdict_config = types.GenerateContentConfig(
        system_instruction="Convert the fraud investigation findings into a strict, accurate FraudVerdict JSON object.",
        response_mime_type="application/json",
        response_schema=FraudVerdict,
        temperature=0.0,
    )

    verdict_response = _call_gemini_with_fallback(
        [f"Transaction:\n{txn.model_dump_json()}\n\nFlags: {fast_path_flags}\n\nInvestigation Findings:\n{evidence_summary}"],
        verdict_config,
    )
    verdict: FraudVerdict = verdict_response.parsed
    latency_ms = round((time.perf_counter() - start_time) * 1000, 1)

    return {
        "verdict": verdict,
        "telemetry": {
            "latency_ms": latency_ms,
            "steps_taken": step,
            "tools_used": tools_used,
        },
    }