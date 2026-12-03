import { useState } from "react";
import { ArrowRight, Bookmark, BookOpen, Cpu, Image as ImageIcon, Sparkles } from "lucide-react";
import ResearchGlobe3D from "./ResearchGlobe3D";

export default function OverviewView({
  overview,
  selectedRegion,
  regionName,
  activeTopic = "",
  onLaunchQuery,
  onOpenReport,
  onNavigate,
}) {
  const [quickPrompt, setQuickPrompt] = useState("");

  function handleQuickSubmit(event) {
    event.preventDefault();
    const cleaned = quickPrompt.trim();
    if (cleaned.length < 5) return;
    onLaunchQuery(cleaned);
    setQuickPrompt("");
  }

  return (
    <div className="view-stack">
      <section className="hero-panel glass-panel">
        <div className="hero-copy">
          <span className="hero-badge">
            <Cpu size={13} />
            Enterprise AI Research Platform &middot; Mock Mode Active
          </span>
          <h2>Investigate Cloud, AI &amp; Academic Literature with Dynamic 3D Telemetry</h2>
          <p className="muted-text">
            Combine live OpenAlex/arXiv research papers, Wikipedia/Tavily sources, Wikimedia Commons
            imagery, continuous follow-up Q&amp;A, and PDF/Word/Excel exports.
          </p>

          <form className="quick-launch-form" onSubmit={handleQuickSubmit}>
            <input
              type="text"
              value={quickPrompt}
              onChange={(e) => setQuickPrompt(e.target.value)}
              placeholder="Ask any cloud, AI, or academic research question..."
              aria-label="Quick launch research question"
            />
            <button
              type="submit"
              className="primary-btn"
              disabled={quickPrompt.trim().length < 5}
            >
              <Sparkles size={15} />
              Launch Research
            </button>
          </form>

          <div className="hero-meta-row">
            <span>
              Target AWS Region: <strong>{regionName}</strong> ({selectedRegion}) —{" "}
              <em>Target Only</em>
            </span>
            <button
              type="button"
              className="link-btn"
              onClick={() => onNavigate("academic")}
            >
              Explore PhD &amp; Papers Hub <ArrowRight size={13} />
            </button>
          </div>
        </div>

        <div className="hero-globe-pane">
          <ResearchGlobe3D activeRegion={selectedRegion} activeTopic={activeTopic} />
        </div>
      </section>

      <section className="kpi-grid" aria-label="Workspace metrics">
        <div className="kpi-card">
          <div className="kpi-top">
            <span className="kpi-label">Total Researches</span>
            <Sparkles size={16} className="kpi-icon" />
          </div>
          <div className="kpi-value">{overview?.total_researches ?? 0}</div>
          <span className="kpi-foot">Persisted in local SQLite</span>
        </div>

        <div className="kpi-card">
          <div className="kpi-top">
            <span className="kpi-label">Saved Briefs</span>
            <Bookmark size={16} className="kpi-icon" />
          </div>
          <div className="kpi-value">{overview?.saved_researches ?? 0}</div>
          <span className="kpi-foot">Bookmarked in Saved Research</span>
        </div>

        <div className="kpi-card">
          <div className="kpi-top">
            <span className="kpi-label">Indexed Sources</span>
            <BookOpen size={16} className="kpi-icon" />
          </div>
          <div className="kpi-value">{overview?.unique_sources ?? 0}</div>
          <span className="kpi-foot">
            {overview?.verified_sources ?? 0} live verified references
          </span>
        </div>

        <div className="kpi-card">
          <div className="kpi-top">
            <span className="kpi-label">Visual References</span>
            <ImageIcon size={16} className="kpi-icon" />
          </div>
          <div className="kpi-value">{overview?.total_images ?? 0}</div>
          <span className="kpi-foot">Fetched via Wikimedia Commons</span>
        </div>
      </section>

      <section className="panel">
        <div className="panel-header">
          <div>
            <h3>Recent Research Activity</h3>
            <p className="muted-text">Click any brief to reopen its report and follow-up thread.</p>
          </div>
          <button
            type="button"
            className="secondary-btn"
            onClick={() => onNavigate("history")}
          >
            View All History
          </button>
        </div>

        {!overview?.recent_items?.length ? (
          <div className="empty-inline">
            <p>No research briefs generated yet. Start a query from New Research or the bar above.</p>
            <button
              type="button"
              className="primary-btn"
              onClick={() => onNavigate("research")}
            >
              Create First Research Brief
            </button>
          </div>
        ) : (
          <div className="recent-list">
            {overview.recent_items.map((item) => (
              <button
                key={item.id}
                type="button"
                className="recent-row"
                onClick={() => onOpenReport(item)}
              >
                <div className="recent-main">
                  <strong>{item.question}</strong>
                  <span className="recent-sub">
                    {item.source_provider} &middot; {item.sources?.length || 0} citations &middot;{" "}
                    {item.academic_papers?.length || 0} papers &middot; {item.images?.length || 0}{" "}
                    images
                  </span>
                </div>
                <div className="recent-badges">
                  <span className="pill pill-depth">{item.depth}</span>
                  {item.is_saved && <span className="pill pill-saved">Saved</span>}
                </div>
              </button>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
