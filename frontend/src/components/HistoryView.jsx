import { useState } from "react";
import { Bookmark, BookmarkCheck, ExternalLink, Search, Trash2 } from "lucide-react";

export default function HistoryView({
  title,
  subtitle,
  items,
  savedOnly = false,
  searchQuery,
  onSearchChange,
  onOpenReport,
  onToggleSave,
  onDeleteItem,
  onClearAll,
  isBusy,
}) {
  const [confirmClear, setConfirmClear] = useState(false);

  return (
    <div className="view-stack">
      <section className="panel">
        <div className="panel-header">
          <div>
            <h2>{title}</h2>
            <p className="muted-text">{subtitle}</p>
          </div>
          {items.length > 0 && (
            <div className="clear-actions">
              {confirmClear ? (
                <div className="confirm-row">
                  <span>Confirm clear?</span>
                  <button
                    type="button"
                    className="danger-btn"
                    disabled={isBusy}
                    onClick={() => {
                      onClearAll(savedOnly ? true : null);
                      setConfirmClear(false);
                    }}
                  >
                    Yes, Clear
                  </button>
                  <button
                    type="button"
                    className="secondary-btn"
                    onClick={() => setConfirmClear(false)}
                  >
                    Cancel
                  </button>
                </div>
              ) : (
                <button
                  type="button"
                  className="secondary-btn danger-outline"
                  disabled={isBusy}
                  onClick={() => setConfirmClear(true)}
                >
                  <Trash2 size={14} />
                  {savedOnly ? "Clear Saved" : "Clear History"}
                </button>
              )}
            </div>
          )}
        </div>

        <div className="search-bar-row">
          <Search size={16} className="search-icon" aria-hidden="true" />
          <input
            type="search"
            value={searchQuery}
            onChange={(e) => onSearchChange(e.target.value)}
            placeholder={
              savedOnly
                ? "Search saved research briefs..."
                : "Search research history by question or AWS region..."
            }
            aria-label="Search research entries"
          />
        </div>
      </section>

      {items.length === 0 ? (
        <section className="panel empty-report-panel">
          <h3>{savedOnly ? "No Saved Research Yet" : "No Matching History"}</h3>
          <p className="muted-text">
            {savedOnly
              ? "Click 'Save Research' on any report to build your curated Saved Research library."
              : "Run a research query or adjust your search filter to see persisted briefs here."}
          </p>
        </section>
      ) : (
        <div className="history-cards-grid">
          {items.map((item) => (
            <article key={item.id} className="panel history-entry-card">
              <div className="history-entry-top">
                <div className="report-badges">
                  <span className="pill pill-depth">{item.depth}</span>
                  <span className="pill pill-neutral">{item.aws_region}</span>
                  <span className="pill pill-neutral">{item.source_provider}</span>
                </div>
                <span className="muted-text small-time">
                  {new Date(item.generated_at).toLocaleString()}
                </span>
              </div>

              <h3 className="history-entry-title">{item.question}</h3>
              <p className="history-entry-summary">
                {item.executive_summary || item.summary}
              </p>

              <div className="history-entry-footer">
                <span className="muted-text small-stats">
                  {item.key_findings?.length || 0} findings &middot; {item.sources?.length || 0}{" "}
                  citations &middot; {item.images?.length || 0} images
                </span>

                <div className="history-entry-actions">
                  <button
                    type="button"
                    className={`icon-action-btn ${item.is_saved ? "saved" : ""}`}
                    onClick={() => onToggleSave(item.id, !item.is_saved)}
                    disabled={isBusy}
                    title={item.is_saved ? "Remove from Saved Research" : "Save Research"}
                  >
                    {item.is_saved ? <BookmarkCheck size={15} /> : <Bookmark size={15} />}
                  </button>
                  <button
                    type="button"
                    className="icon-action-btn danger"
                    onClick={() => onDeleteItem(item.id)}
                    disabled={isBusy}
                    title="Delete entry"
                  >
                    <Trash2 size={15} />
                  </button>
                  <button
                    type="button"
                    className="primary-btn compact-btn"
                    onClick={() => onOpenReport(item)}
                  >
                    Open Report <ExternalLink size={13} />
                  </button>
                </div>
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  );
}
