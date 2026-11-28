import { fetchSystemState, postSimulateTransaction, postToggleStream, postOfficerDecision } from "./api.js";
import { subscribeToEventStream } from "./stream.js";
import { renderDashboard } from "./render.js";

let appState = { transactions: [], customers: [], audit_logs: [], stream_running: false };
let toastTimer = null;

function showToast(message, isError = false) {
  const wrap = document.getElementById("statusToast");
  const inner = document.getElementById("statusToastInner");
  wrap.classList.remove("hidden");
  inner.textContent = message;
  inner.className = isError
    ? "text-xs font-medium px-3.5 py-2.5 rounded-lg border bg-rose-950/90 border-rose-700 text-rose-200"
    : "text-xs font-medium px-3.5 py-2.5 rounded-lg border bg-slate-900 border-emerald-700/70 text-emerald-200";
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => wrap.classList.add("hidden"), 4000);
}

async function refreshState() {
  try {
    appState = await fetchSystemState();
    renderDashboard(appState);
  } catch (_) {
    showToast("Unable to sync dashboard state. Verify FastAPI server is running.", true);
  }
}

async function handleSimulate(isFraud, btn) {
  btn.disabled = true;
  showToast(isFraud ? "Injecting fraud attack & running AI Investigator..." : "Processing normal payment via Fast-Path...");
  try {
    await postSimulateTransaction(isFraud);
    await refreshState();
    showToast(isFraud ? "Fraud alert escalated for officer review." : "Normal payment cleared in <1ms.");
  } catch (_) {
    showToast("Simulation request failed.", true);
  } finally {
    btn.disabled = false;
  }
}

async function handleToggleStream(btn) {
  btn.disabled = true;
  try {
    const data = await postToggleStream();
    appState.stream_running = data.stream_running;
    renderDashboard(appState);
    showToast(appState.stream_running ? "Live transaction stream started." : "Live transaction stream paused.");
  } catch (_) {
    showToast("Could not toggle live stream.", true);
  } finally {
    btn.disabled = false;
  }
}

async function handleDecision(txnId, decision, btn) {
  btn.disabled = true;
  try {
    await postOfficerDecision(txnId, decision, "OFFICER_MANO");
    await refreshState();
    showToast(`Audit recorded: ${txnId} marked ${decision}.`);
  } catch (_) {
    showToast("Failed to record officer decision.", true);
    btn.disabled = false;
  }
}

// Bind static header buttons
document.getElementById("btnSimNormal").addEventListener("click", e => handleSimulate(false, e.currentTarget));
document.getElementById("btnSimFraud").addEventListener("click", e => handleSimulate(true, e.currentTarget));
document.getElementById("streamBtn").addEventListener("click", e => handleToggleStream(e.currentTarget));

// Event delegation for dynamically rendered HITL alert buttons (zero inline onclick)
document.getElementById("alertsContainer").addEventListener("click", e => {
  const btn = e.target.closest("button[data-action='decide']");
  if (!btn) return;
  handleDecision(btn.dataset.txn, btn.dataset.decision, btn);
});

subscribeToEventStream(() => refreshState());
refreshState();