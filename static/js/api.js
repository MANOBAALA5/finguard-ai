export async function fetchSystemState() {
  const res = await fetch("/api/state");
  if (!res.ok) throw new Error(`State request failed (${res.status})`);
  return res.json();
}

export async function postSimulateTransaction(isFraud) {
  const res = await fetch(`/api/transactions/simulate?fraud=${Boolean(isFraud)}`, {
    method: "POST",
  });
  if (!res.ok) throw new Error(`Simulation request failed (${res.status})`);
  return res.json();
}

export async function postToggleStream() {
  const res = await fetch("/api/stream/toggle", { method: "POST" });
  if (!res.ok) throw new Error(`Stream toggle failed (${res.status})`);
  return res.json();
}

export async function postOfficerDecision(txnId, decision, officerId = "OFFICER_MANO") {
  const res = await fetch("/api/decisions", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ txn_id: txnId, decision, officer_id: officerId }),
  });
  if (!res.ok) throw new Error(`Decision submission failed (${res.status})`);
  return res.json();
}