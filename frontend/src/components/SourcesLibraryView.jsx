import { useState } from "react";
import { BookOpen, ExternalLink, RefreshCw, Search } from "lucide-react";

export default function SourcesLibraryView({ sources, onRefresh, isLoading }) {
  const [filterMode, setFilterMode] = useState("all");
  const [query, setQuery] = useState("");

  const filtered = sources.filter((src) => {
    if (filterMode === "verified" && src.is_simulated) return false;
    if (filterMode === "simulated" && !src.is_simulated) return false;
    if (!query.trim()) return true;
    const q = query.trim().toLowerCase();
    return (
      src.title.toLowerCase().includes(q) ||
      src.publisher.toLowerCase().includes(q) ||
      src.snippet.toLowerCase().includes(q)
    );
  });

  return (
    <div className="view-stack">
      <section className="panel">
        <div className="panel-header">
          <div>
            <h2>Sources Library</h2>
            <p className="muted-text">
              Deduplicated references collected across your persisted research sessions.
            </p>
          </div>
          <button
            type="button"
            className="secondary-btn"
            onClick={onRefresh}
            disabled={isLoading}
          >
            <RefreshCw size={14} className={isLoading ? "spin" : ""} />
            Refresh
          </button>
        </div>

        <div className="library-toolbar">
          <div className="search-bar-row flex-1">
            <Search size={16} className="search-icon" aria-hidden="true" />
            <input
              type="search"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Filter sources by title, publisher, or excerpt..."
              aria-label="Filter sources library"
            />
          </div>

          <div className="filter-pills">
            {[
              { id: "all", label: `All (${sources.length})` },
              {
                id: "verified",
                label: `Live Verified (${sources.filter((s) => !s.is_simulated).length})`,
              },
              {
                id: "simulated",
                label: `Simulated (${sources.filter((s) => s.is_simulated).length})`,
              },
            ].map((tab) => (
              <button
                key={tab.id}
                type="button"
                className={`filter-pill ${filterMode === tab.id ? "active" : ""}`}
                onClick={() => setFilterMode(tab.id)}
              >
                {tab.label}
              </button>
            ))}
          </div>
        </div>
      </section>

      {filtered.length === 0 ? (
        <section className="panel empty-report-panel">
          <BookOpen size={24} className="muted-icon" />
          <h3>No Sources Indexed Yet</h3>
          <p className="muted-text">
            Run a research query to populate your persistent library of Tavily, Wikipedia, or
            fallback references.
          </p>
        </section>
      ) : (
        <div className="sources-list-grid">
          {filtered.map((src) => (
            <article key={`${src.url}-${src.title}`} className="panel citation-card">
              <div className="citation-card-top">
                <span className="citation-publisher">{src.publisher}</span>
                <span className={`pill ${src.is_simulated ? "pill-sim" : "pill-verified"}`}>
                  {src.is_simulated ? "Simulated Mock" : `Live (${src.source_type})`}
                </span>
              </div>

              <a href={src.url} target="_blank" rel="noreferrer" className="citation-title">
                {src.title} <ExternalLink size={13} />
              </a>
              <p className="citation-snippet">{src.snippet}</p>
              <div className="citation-footer">
                <span>
                  Published: {src.published_date ? src.published_date : "Date not provided"}
                </span>
                <span>Cited in {src.referenced_in_count} brief(s)</span>
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  );
}
