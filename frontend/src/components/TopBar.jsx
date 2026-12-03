import { Activity, ChevronDown, Globe, Menu, ShieldAlert } from "lucide-react";

export const AWS_REGION_OPTIONS = [
  { code: "us-east-1", name: "US East (N. Virginia)" },
  { code: "us-east-2", name: "US East (Ohio)" },
  { code: "us-west-2", name: "US West (Oregon)" },
  { code: "eu-west-1", name: "Europe (Ireland)" },
  { code: "eu-central-1", name: "Europe (Frankfurt)" },
  { code: "ap-south-1", name: "Asia Pacific (Mumbai)" },
  { code: "ap-southeast-1", name: "Asia Pacific (Singapore)" },
  { code: "ap-southeast-2", name: "Asia Pacific (Sydney)" },
];

export default function TopBar({
  selectedRegion,
  regions = AWS_REGION_OPTIONS,
  onRegionChange,
  isSavingRegion,
  health,
  healthStatus,
  onOpenStatusPanel,
  onToggleMobileNav,
  activePageTitle,
}) {
  const regionList = regions.length > 0 ? regions : AWS_REGION_OPTIONS;

  function resolveStatusText() {
    if (healthStatus === "checking") return "Connecting...";
    if (healthStatus === "offline") return "Offline";
    if (health?.bedrock_connected) return "AWS Bedrock Connected";
    if (health?.ai_mode === "bedrock") return "AWS Bedrock Not Configured";
    return "Online · Mock Mode";
  }

  const statusTone =
    healthStatus === "offline"
      ? "offline"
      : healthStatus === "checking"
        ? "connecting"
        : health?.bedrock_connected
          ? "bedrock-ok"
          : health?.ai_mode === "bedrock"
            ? "warn"
            : "online";

  return (
    <header className="topbar">
      <div className="topbar-left">
        <button
          type="button"
          className="mobile-menu-btn"
          onClick={onToggleMobileNav}
          aria-label="Toggle navigation menu"
        >
          <Menu size={18} />
        </button>
        <div>
          <span className="topbar-eyebrow">Enterprise Research Workspace</span>
          <h1 className="topbar-title">{activePageTitle}</h1>
        </div>
      </div>

      <div className="topbar-controls">
        <div className="region-control">
          <Globe size={15} className="control-icon" aria-hidden="true" />
          <label htmlFor="aws-region-select" className="sr-only">
            Target AWS Region
          </label>
          <select
            id="aws-region-select"
            className="region-select"
            value={selectedRegion}
            disabled={isSavingRegion}
            onChange={(e) => onRegionChange(e.target.value)}
            title="Select target AWS region for future Bedrock integration"
          >
            {regionList.map((region) => (
              <option key={region.code} value={region.code}>
                {region.name} – {region.code}
              </option>
            ))}
          </select>
          <ChevronDown size={14} className="select-chevron" aria-hidden="true" />
          <span
            className="target-badge"
            title="Selected target region only; AWS connectivity has not been verified"
          >
            <ShieldAlert size={11} />
            Target
          </span>
        </div>

        <button
          type="button"
          className={`status-trigger ${statusTone}`}
          onClick={onOpenStatusPanel}
          aria-label="Inspect live API and AWS connection status"
        >
          <span className="status-pulse" aria-hidden="true" />
          <Activity size={14} aria-hidden="true" />
          <span>{resolveStatusText()}</span>
        </button>
      </div>
    </header>
  );
}
