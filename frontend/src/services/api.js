const API_BASE = "/api";

function extractErrorMessage(payload, fallback) {
  if (!payload) return fallback;
  if (typeof payload.detail === "string") return payload.detail;
  if (Array.isArray(payload.detail) && payload.detail.length > 0) {
    return payload.detail
      .map((item) => item?.msg || JSON.stringify(item))
      .join(" ");
  }
  return fallback;
}

async function requestJson(path, options = {}) {
  let response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      headers: {
        "Content-Type": "application/json",
        ...(options.headers || {}),
      },
      ...options,
    });
  } catch {
    throw new Error(
      "Cannot reach the FastAPI backend. Ensure uvicorn is running on port 8000."
    );
  }

  let data = null;
  try {
    data = await response.json();
  } catch {
    data = null;
  }

  if (!response.ok) {
    throw new Error(
      extractErrorMessage(data, `Request failed with status ${response.status}.`)
    );
  }

  return data;
}

export function fetchHealth() {
  return requestJson("/health");
}

export function fetchOverview() {
  return requestJson("/overview");
}

export function runResearch({ question, depth, research_profile = "general", aws_region }) {
  return requestJson("/research", {
    method: "POST",
    body: JSON.stringify({ question, depth, research_profile, aws_region }),
  });
}

export function sendFollowUp(itemId, message) {
  return requestJson(`/research/${encodeURIComponent(itemId)}/follow-up`, {
    method: "POST",
    body: JSON.stringify({ message }),
  });
}

export function getExportUrl(itemId, format = "pdf") {
  return `${API_BASE}/research/${encodeURIComponent(itemId)}/export?format=${encodeURIComponent(format)}`;
}

export function searchAcademicPapers(topic, limit = 8) {
  const params = new URLSearchParams({ topic, limit: String(limit) });
  return requestJson(`/papers/search?${params.toString()}`);
}

export function explainConcept(term, contextQuestion = null) {
  return requestJson("/glossary/explain", {
    method: "POST",
    body: JSON.stringify({ term, context_question: contextQuestion }),
  });
}

export function fetchHistory({ q = "", savedOnly = false } = {}) {
  const params = new URLSearchParams();
  if (q.trim()) params.set("q", q.trim());
  if (savedOnly) params.set("saved_only", "true");
  const suffix = params.toString() ? `?${params.toString()}` : "";
  return requestJson(`/research/history${suffix}`);
}

export function toggleSaveResearch(itemId, saved) {
  return requestJson(`/research/history/${encodeURIComponent(itemId)}/save`, {
    method: "PATCH",
    body: JSON.stringify({ saved }),
  });
}

export function deleteHistoryItem(itemId) {
  return requestJson(`/research/history/${encodeURIComponent(itemId)}`, {
    method: "DELETE",
  });
}

export function clearHistory(savedOnly = null) {
  const suffix = savedOnly === null ? "" : `?saved_only=${savedOnly}`;
  return requestJson(`/research/history${suffix}`, {
    method: "DELETE",
  });
}

export function fetchSourcesLibrary() {
  return requestJson("/sources");
}

export function fetchSettings() {
  return requestJson("/settings");
}

export function updateSettings(updates) {
  return requestJson("/settings", {
    method: "PUT",
    body: JSON.stringify(updates),
  });
}

export function runDiagnostics() {
  return requestJson("/diagnostics/check", {
    method: "POST",
  });
}
