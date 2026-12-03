import {
  Bookmark,
  BookOpen,
  GraduationCap,
  History,
  LayoutDashboard,
  Settings,
  Sparkles,
  X,
} from "lucide-react";

const NAV_ITEMS = [
  { id: "overview", label: "Overview", icon: LayoutDashboard },
  { id: "research", label: "New Research", icon: Sparkles },
  { id: "academic", label: "PhD & Papers Hub", icon: GraduationCap },
  { id: "history", label: "Research History", icon: History },
  { id: "saved", label: "Saved Research", icon: Bookmark },
  { id: "sources", label: "Sources Library", icon: BookOpen },
  { id: "settings", label: "Settings", icon: Settings },
];

export default function SidebarNav({
  activeTab,
  onSelectTab,
  historyCount = 0,
  savedCount = 0,
  sourcesCount = 0,
  isMobileOpen,
  onCloseMobile,
}) {
  function handleNavClick(tabId) {
    onSelectTab(tabId);
    onCloseMobile();
  }

  return (
    <>
      {isMobileOpen && (
        <div
          className="nav-mobile-backdrop"
          onClick={onCloseMobile}
          aria-hidden="true"
        />
      )}
      <aside
        className={`sidebar-nav ${isMobileOpen ? "open" : ""}`}
        aria-label="Primary navigation"
      >
        <div className="sidebar-brand">
          <div className="brand-mark" aria-hidden="true">
            <span>AI</span>
          </div>
          <div>
            <div className="brand-name">Bedrock Research</div>
            <div className="brand-tag">Enterprise Studio</div>
          </div>
          <button
            type="button"
            className="mobile-close-btn"
            onClick={onCloseMobile}
            aria-label="Close navigation"
          >
            <X size={18} />
          </button>
        </div>

        <nav className="nav-list">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = activeTab === item.id;
            const count =
              item.id === "history"
                ? historyCount
                : item.id === "saved"
                  ? savedCount
                  : item.id === "sources"
                    ? sourcesCount
                    : null;

            return (
              <button
                key={item.id}
                type="button"
                className={`nav-item ${active ? "active" : ""}`}
                onClick={() => handleNavClick(item.id)}
              >
                <Icon size={17} aria-hidden="true" />
                <span className="nav-item-label">{item.label}</span>
                {count !== null && <span className="nav-count">{count}</span>}
              </button>
            );
          })}
        </nav>

        <div className="sidebar-footer">
          <div className="architecture-card">
            <span className="arch-label">Execution Mode</span>
            <strong>Mock AI · SQLite Local</strong>
            <small>
              OpenAlex/arXiv papers, Wikimedia visuals, PDF/Word/Excel exports &amp; Concept Helper.
            </small>
          </div>
        </div>
      </aside>
    </>
  );
}
