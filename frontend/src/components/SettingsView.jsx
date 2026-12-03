import { Activity, CheckCircle2, Database, ShieldAlert, XCircle } from "lucide-react";
import { AWS_REGION_OPTIONS } from "./TopBar";

export default function SettingsView({
  settings,
  onUpdateSettings,
  isSaving,
  diagnostics,
  onRunDiagnostics,
  isRunningDiagnostics,
}) {
  const regions = settings?.available_regions?.length
    ? settings.available_regions
    : AWS_REGION_OPTIONS;

  return (
    <div className="view-stack">
      <div className="settings-grid">
        {/* AWS & AI Provider Configuration */}
        <section className="panel">
          <h2>AWS &amp; AI Provider Settings</h2>
          <p className="muted-text">
            Preferences persist in backend SQLite. API keys stay strictly in backend environment
            variables.
          </p>

          <div className="settings-form">
            <div className="setting-row">
              <label htmlFor="settings-region">Target AWS Region</label>
              <select
                id="settings-region"
                value={settings?.selected_aws_region || "us-east-1"}
                disabled={isSaving}
                onChange={(e) => onUpdateSettings({ selected_aws_region: e.target.value })}
              >
                {regions.map((reg) => (
                  <option key={reg.code} value={reg.code}>
                    {reg.name} – {reg.code}
                  </option>
                ))}
              </select>
              <small className="setting-hint">
                Target only — AWS connectivity is{" "}
                <strong>
                  {settings?.aws_region_verified ? "Verified" : "Not Verified (Mock Mode)"}
                </strong>
                .
              </small>
            </div>

            <div className="setting-row">
              <label htmlFor="settings-provider">AI Provider Selection</label>
              <select
                id="settings-provider"
                value={settings?.ai_provider || "mock"}
                disabled={isSaving}
                onChange={(e) => onUpdateSettings({ ai_provider: e.target.value })}
              >
                <option value="mock">Mock AI Engine (Default · Local Demo)</option>
                <option value="bedrock">Amazon Bedrock (Requires AWS IAM Setup)</option>
              </select>
              <small className="setting-hint">
                Current AI Status: <strong>{settings?.bedrock_status_label || "Mock Mode"}</strong>
              </small>
            </div>

            {settings?.ai_provider === "bedrock" && !settings?.bedrock_connected && (
              <div className="simulated-banner">
                <ShieldAlert size={16} />
                <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                  <span>
                    Amazon Bedrock is selected, but live AWS credentials are not configured. Research
                    queries will fail safely until you switch back to Mock Mode or configure IAM.
                  </span>
                  <div>
                    <button
                      type="button"
                      className="secondary-btn compact-btn"
                      disabled={isSaving}
                      onClick={() => onUpdateSettings({ ai_provider: "mock" })}
                    >
                      Revert to Mock Mode
                    </button>
                  </div>
                </div>
              </div>
            )}

            <div className="setting-row">
              <label>Target Bedrock Model ID</label>
              <input
                type="text"
                readOnly
                value={settings?.bedrock_model_id || "anthropic.claude-3-5-sonnet-20241022-v2:0"}
              />
            </div>
          </div>
        </section>

        {/* Research & Theme Preferences */}
        <section className="panel">
          <h2>Research &amp; Interface Preferences</h2>
          <p className="muted-text">
            Control default depth, external retrieval providers, and dashboard theme.
          </p>

          <div className="settings-form">
            <div className="setting-row">
              <label htmlFor="settings-depth">Default Research Depth</label>
              <select
                id="settings-depth"
                value={settings?.default_depth || "standard"}
                disabled={isSaving}
                onChange={(e) => onUpdateSettings({ default_depth: e.target.value })}
              >
                <option value="quick">Quick (3 findings · 3 sources)</option>
                <option value="standard">Standard (5 findings · 4 sources)</option>
                <option value="deep">Deep Dive (7 findings · 6 sources)</option>
              </select>
            </div>

            <div className="setting-row">
              <label htmlFor="settings-theme">Dashboard Theme</label>
              <select
                id="settings-theme"
                value={settings?.theme || "midnight"}
                disabled={isSaving}
                onChange={(e) => onUpdateSettings({ theme: e.target.value })}
              >
                <option value="midnight">Midnight Electric (Dark Navy + Electric Blue)</option>
                <option value="abyss">Abyssal Charcoal (Obsidian + Cyan)</option>
              </select>
            </div>

            <label className="toggle-row">
              <input
                type="checkbox"
                checked={Boolean(settings?.enable_web_sources ?? true)}
                disabled={isSaving}
                onChange={(e) => onUpdateSettings({ enable_web_sources: e.target.checked })}
              />
              <div>
                <strong>Enable Live Source Retrieval (Tavily / Wikipedia)</strong>
                <small>Falls back to explicitly labeled simulated sources if disabled or offline.</small>
              </div>
            </label>

            <label className="toggle-row">
              <input
                type="checkbox"
                checked={Boolean(settings?.enable_wikimedia_images ?? true)}
                disabled={isSaving}
                onChange={(e) =>
                  onUpdateSettings({ enable_wikimedia_images: e.target.checked })
                }
              />
              <div>
                <strong>Enable Wikimedia Commons Visual References</strong>
                <small>Fetches real thumbnails, attributions, and original file links.</small>
              </div>
            </label>
          </div>
        </section>
      </div>

      {/* API Configuration & Connection Diagnostics */}
      <section className="panel">
        <div className="panel-header">
          <div>
            <h2>Connection Diagnostics &amp; AWS Readiness</h2>
            <p className="muted-text">
              Verify backend storage, AWS module readiness, and live Wikipedia/Wikimedia access.
            </p>
          </div>
          <button
            type="button"
            className="primary-btn"
            onClick={onRunDiagnostics}
            disabled={isRunningDiagnostics}
          >
            <Activity size={15} />
            {isRunningDiagnostics ? "Running Diagnostics..." : "Run Connection Diagnostics"}
          </button>
        </div>

        <div className="diag-status-pills">
          <span className="pill pill-neutral">
            <Database size={13} /> Storage: SQLite Persistent
          </span>
          <span className={`pill ${settings?.tavily_configured ? "pill-verified" : "pill-neutral"}`}>
            Tavily API Key: {settings?.tavily_configured ? "Configured (Backend Env)" : "Not Set (Using Wikipedia/Mock)"}
          </span>
          <span className="pill pill-neutral">
            AWS S3 Bucket: {settings?.s3_configured ? "Configured" : "Not Set"}
          </span>
          <span className="pill pill-neutral">
            AWS RDS Host: {settings?.rds_configured ? "Configured" : "Not Set"}
          </span>
        </div>

        {diagnostics && (
          <div className="diagnostics-grid">
            <div className="diag-item">
              <span className="diag-label">Backend &amp; SQLite Storage</span>
              <span className="diag-val text-ok">
                <CheckCircle2 size={15} /> Online &middot;{" "}
                {diagnostics.storage_ok ? "SQLite Healthy" : "Storage Error"}
              </span>
            </div>

            <div className="diag-item">
              <span className="diag-label">Wikipedia Source API</span>
              <span className={`diag-val ${diagnostics.wikipedia_reachable ? "text-ok" : "text-warn"}`}>
                {diagnostics.wikipedia_reachable ? (
                  <>
                    <CheckCircle2 size={15} /> Reachable
                  </>
                ) : (
                  <>
                    <XCircle size={15} /> Unreachable (Mock fallback active)
                  </>
                )}
              </span>
            </div>

            <div className="diag-item">
              <span className="diag-label">Wikimedia Commons Image API</span>
              <span className={`diag-val ${diagnostics.wikimedia_reachable ? "text-ok" : "text-warn"}`}>
                {diagnostics.wikimedia_reachable ? (
                  <>
                    <CheckCircle2 size={15} /> Reachable
                  </>
                ) : (
                  <>
                    <XCircle size={15} /> Unreachable
                  </>
                )}
              </span>
            </div>

            <div className="diag-item">
              <span className="diag-label">AWS IAM &amp; Bedrock</span>
              <span className="diag-val text-warn">{diagnostics.bedrock_status}</span>
            </div>

            <div className="diag-item">
              <span className="diag-label">AWS S3 Storage Module</span>
              <span className="diag-val">{diagnostics.s3_status}</span>
            </div>

            <div className="diag-item">
              <span className="diag-label">AWS RDS Persistence Module</span>
              <span className="diag-val">{diagnostics.rds_status}</span>
            </div>
          </div>
        )}
      </section>
    </div>
  );
}
