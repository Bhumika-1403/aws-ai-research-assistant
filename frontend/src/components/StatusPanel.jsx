import { CheckCircle2, RefreshCw, ServerCrash, ShieldAlert, X } from "lucide-react";

export default function StatusPanel({
  isOpen,
  onClose,
  health,
  healthStatus,
  lastCheckedAt,
  selectedRegion,
  regionName,
  onRefresh,
  isRefreshing,
}) {
  if (!isOpen) return null;

  const isOnline = healthStatus === "online";
  const backendBadge =
    healthStatus === "checking"
      ? "Connecting"
      : isOnline
        ? "Online"
        : "Offline";

  const aiBadge =
    health?.bedrock_connected
      ? "AWS Bedrock Connected"
      : health?.ai_mode === "bedrock"
        ? "AWS Bedrock Not Configured"
        : "Mock Mode";

  return (
    <div className="modal-backdrop" role="presentation" onClick={onClose}>
      <div
        className="status-modal glass-panel"
        role="dialog"
        aria-modal="true"
        aria-label="System and API status panel"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="modal-header">
          <div>
            <h2>System &amp; API Diagnostics</h2>
            <p className="muted-text">
              Live telemetry from React frontend and FastAPI backend.
            </p>
          </div>
          <button
            type="button"
            className="icon-close-btn"
            onClick={onClose}
            aria-label="Close status panel"
          >
            <X size={18} />
          </button>
        </div>

        <div className="status-grid">
          <div className="status-kv">
            <span className="kv-label">Backend API</span>
            <span className={`kv-value ${isOnline ? "text-ok" : "text-danger"}`}>
              {isOnline ? <CheckCircle2 size={15} /> : <ServerCrash size={15} />}
              {backendBadge}
            </span>
          </div>

          <div className="status-kv">
            <span className="kv-label">Frontend App</span>
            <span className="kv-value text-ok">
              <CheckCircle2 size={15} />
              Online (Vite React)
            </span>
          </div>

          <div className="status-kv">
            <span className="kv-label">AI Provider Mode</span>
            <span className="kv-value text-accent">{aiBadge}</span>
          </div>

          <div className="status-kv">
            <span className="kv-label">Selected AWS Region</span>
            <span className="kv-value">
              {regionName} ({selectedRegion})
            </span>
          </div>

          <div className="status-kv">
            <span className="kv-label">AWS Connectivity</span>
            <span className="kv-value text-warn">
              <ShieldAlert size={15} />
              {health?.aws_region_verified ? "Verified Connected" : "Target Only (Not Verified)"}
            </span>
          </div>

          <div className="status-kv">
            <span className="kv-label">Last Successful Check</span>
            <span className="kv-value">
              {lastCheckedAt ? new Date(lastCheckedAt).toLocaleTimeString() : "Never"}
            </span>
          </div>
        </div>

        <div className="health-json-box">
          <div className="health-json-header">
            <span>FastAPI `/api/health` Response</span>
            <span>Storage: {health?.storage_engine || "sqlite"}</span>
          </div>
          <pre>
            {health
              ? JSON.stringify(health, null, 2)
              : "Backend unreachable. Start FastAPI on port 8000 and click Refresh."}
          </pre>
        </div>

        <div className="modal-footer">
          <button
            type="button"
            className="primary-btn"
            onClick={onRefresh}
            disabled={isRefreshing}
          >
            <RefreshCw size={15} className={isRefreshing ? "spin" : ""} />
            {isRefreshing ? "Checking..." : "Refresh Connection Status"}
          </button>
        </div>
      </div>
    </div>
  );
}
