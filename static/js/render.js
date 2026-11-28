export function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

export function formatINR(num) {
  return "\u20B9" + Number(num || 0).toLocaleString("en-IN");
}

function getStatusBadge(status) {
  switch (status) {
    case "CLEARED":
      return { cls: "bg-emerald-950/90 text-emerald-300 border-emerald-700/80", label: "\u2713 CLEARED" };
    case "PENDING_REVIEW":
      return { cls: "bg-amber-950/90 text-amber-300 border-amber-700/80", label: "\u26A0 PENDING REVIEW" };
    case "FROZEN_AND_DISPUTED":
      return { cls: "bg-rose-950/90 text-rose-300 border-rose-700/80", label: "\u26D4 FROZEN & DISPUTED" };
    default:
      return { cls: "bg-sky-950/90 text-sky-300 border-sky-700/80", label: "\u2714 " + escapeHtml(status) };
  }
}

export function renderDashboard(state) {
  const txns = state.transactions || [];
  const pending = txns.filter(t => t.status === "PENDING_REVIEW");
  const frozenExposure = txns
    .filter(t => t.status === "FROZEN_AND_DISPUTED" || t.status === "PENDING_REVIEW")
    .reduce((sum, t) => sum + Number(t.amount_inr || 0), 0);

  document.getElementById("kpiTotal").textContent = txns.length;
  document.getElementById("kpiPending").textContent = pending.length;
  document.getElementById("pendingBadge").textContent = `${pending.length} Pending`;
  document.getElementById("kpiExposure").textContent = formatINR(frozenExposure);

  const streamBtn = document.getElementById("streamBtn");
  const kpiStream = document.getElementById("kpiStream");
  streamBtn.setAttribute("aria-pressed", String(Boolean(state.stream_running)));

  if (state.stream_running) {
    streamBtn.textContent = "Stop Live Stream";
    streamBtn.className = "btn-base px-4 py-2 bg-amber-600 hover:bg-amber-500 text-white text-xs font-semibold inline-flex items-center justify-center";
    kpiStream.textContent = "\u25CF LIVE STREAMING (5s)";
    kpiStream.className = "text-sm font-bold text-emerald-400 mt-2.5";
  } else {
    streamBtn.textContent = "Start Live Stream";
    streamBtn.className = "btn-base px-4 py-2 bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold inline-flex items-center justify-center";
    kpiStream.textContent = "CONNECTED \u2022 IDLE";
    kpiStream.className = "text-sm font-bold text-slate-200 mt-2.5";
  }

  // Escalated HITL Alerts
  const alertsEl = document.getElementById("alertsContainer");
  if (pending.length === 0) {
    alertsEl.innerHTML = `
      <div class="surface-card p-5 text-xs text-slate-400 leading-relaxed">
        No escalated fraud alerts pending review. Use <strong class="text-slate-200">Inject Fraud Attack</strong> or <strong class="text-slate-200">Start Live Stream</strong> to test real-time AI investigation.
      </div>`;
  } else {
    alertsEl.innerHTML = pending.map(t => {
      let v = {};
      try { v = t.ai_verdict_json ? JSON.parse(t.ai_verdict_json) : {}; } catch (_) {}
      const safeId = escapeHtml(t.txn_id);
      return `
        <article class="surface-card border-l-4 border-l-rose-500 p-4 shadow-md space-y-3" aria-label="Fraud alert for ${safeId}">
          <div class="flex flex-wrap justify-between items-start gap-2">
            <div>
              <span class="text-xs font-mono text-rose-300">${safeId} &bull; ${escapeHtml(t.user_id)}</span>
              <h3 class="text-base font-bold text-slate-50 mt-0.5">${formatINR(t.amount_inr)} &mdash; ${escapeHtml(t.merchant)}</h3>
              <p class="text-xs text-slate-300 mt-0.5">${escapeHtml(t.city)} &bull; Device: <span class="font-mono text-slate-200">${escapeHtml(t.device_id)}</span></p>
            </div>
            <span class="px-2.5 py-1 rounded bg-rose-950 text-rose-200 border border-rose-700 text-xs font-bold">
              \u26A0 RISK ${escapeHtml(v.risk_score ?? t.risk_score)}/100 (${escapeHtml(v.risk_level || "HIGH")})
            </span>
          </div>
          <div class="bg-slate-950/90 rounded-lg p-3 text-xs space-y-1.5 border border-slate-800">
            <p><span class="text-slate-400">Pattern:</span> <strong class="text-amber-300">${escapeHtml(v.fraud_pattern || "Anomaly Detected")}</strong></p>
            <p><span class="text-slate-400">Cited Policy:</span> <span class="text-emerald-300 font-medium">${escapeHtml(v.cited_policy || "RBI Compliance Rule")}</span></p>
            <p class="text-slate-200 leading-relaxed pt-0.5">${escapeHtml(v.analyst_reasoning || "")}</p>
          </div>
          <div class="grid grid-cols-1 sm:grid-cols-2 gap-2.5 pt-1">
            <button type="button" data-action="decide" data-txn="${safeId}" data-decision="FROZEN_AND_DISPUTED"
              class="btn-base px-3 py-2 bg-rose-600 hover:bg-rose-500 text-xs font-bold text-white">
              \u26D4 Freeze Card &amp; Open Dispute
            </button>
            <button type="button" data-action="decide" data-txn="${safeId}" data-decision="APPROVED"
              class="btn-base px-3 py-2 bg-slate-800 hover:bg-slate-700 text-xs font-semibold text-slate-100 border border-slate-700">
              \u2713 Override &amp; Approve
            </button>
          </div>
        </article>`;
    }).join("");
  }

  // Desktop/Tablet Semantic Table
  document.getElementById("ledgerBody").innerHTML = txns.map(t => {
    const badge = getStatusBadge(t.status);
    return `
      <tr class="hover:bg-slate-800/40 transition-colors">
        <td class="px-3.5 py-2.5 font-mono text-slate-200 whitespace-nowrap">${escapeHtml(t.txn_id)}</td>
        <td class="px-3.5 py-2.5 text-slate-200 whitespace-nowrap">${escapeHtml(t.user_id)}</td>
        <td class="px-3.5 py-2.5 font-semibold text-slate-50 whitespace-nowrap">${formatINR(t.amount_inr)}</td>
        <td class="px-3.5 py-2.5 text-slate-300">${escapeHtml(t.city)} &bull; <span class="font-mono text-[11px]">${escapeHtml(t.device_id)}</span></td>
        <td class="px-3.5 py-2.5 font-mono text-slate-200">${escapeHtml(t.risk_score)}</td>
        <td class="px-3.5 py-2.5 whitespace-nowrap"><span class="inline-flex items-center px-2 py-0.5 rounded border text-[11px] font-medium ${badge.cls}">${badge.label}</span></td>
      </tr>`;
  }).join("");

  // Mobile Stacked Cards (< 640px)
  document.getElementById("ledgerMobileList").innerHTML = txns.map(t => {
    const badge = getStatusBadge(t.status);
    return `
      <div class="p-3.5 space-y-1.5 text-xs">
        <div class="flex justify-between items-center gap-2">
          <span class="font-mono font-semibold text-slate-200">${escapeHtml(t.txn_id)} &bull; ${escapeHtml(t.user_id)}</span>
          <span class="font-bold text-slate-50">${formatINR(t.amount_inr)}</span>
        </div>
        <div class="flex justify-between items-center gap-2 text-slate-400">
          <span>${escapeHtml(t.city)} &bull; ${escapeHtml(t.device_id)}</span>
          <span>Risk: <strong class="text-slate-200">${escapeHtml(t.risk_score)}</strong></span>
        </div>
        <div class="pt-1">
          <span class="inline-flex items-center px-2 py-0.5 rounded border text-[11px] font-medium ${badge.cls}">${badge.label}</span>
        </div>
      </div>`;
  }).join("");

  // Immutable Audit Trail
  const audits = state.audit_logs || [];
  document.getElementById("auditContainer").innerHTML = audits.length === 0
    ? `<p class="text-slate-400">No officer actions recorded yet.</p>`
    : audits.map(a => `
        <div class="flex flex-col sm:flex-row sm:justify-between sm:items-center gap-1 bg-slate-950/90 px-3.5 py-2.5 rounded-lg border border-slate-800">
          <span><strong class="text-emerald-400">${escapeHtml(a.officer_id)}</strong> marked <span class="font-mono text-slate-200">${escapeHtml(a.txn_id)}</span> as <strong class="text-slate-100">${escapeHtml(a.decision)}</strong></span>
          <span class="text-slate-400 font-mono text-[11px]">${escapeHtml(a.decided_at)}</span>
        </div>`).join("");
}