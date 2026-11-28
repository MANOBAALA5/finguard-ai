export function subscribeToEventStream(onUpdate) {
  const evtSource = new EventSource("/api/stream");
  evtSource.addEventListener("transaction_processed", () => onUpdate("transaction_processed"));
  evtSource.addEventListener("decision_applied", () => onUpdate("decision_applied"));
  return evtSource;
}