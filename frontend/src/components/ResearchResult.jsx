import { useState } from "react";
import {
  AlertTriangle,
  Bookmark,
  BookmarkCheck,
  Download,
  ExternalLink,
  FileText,
  GraduationCap,
  Image as ImageIcon,
  Layers,
  Loader2,
  MessageSquarePlus,
  Send,
  ShieldAlert,
} from "lucide-react";
import { getExportUrl } from "../services/api";
import { RESEARCH_PROFILES } from "./AcademicHubView";

const FOLLOW_UP_SUGGESTIONS = [
  "Which academic papers are available for this topic?",
  "Explain the architecture layers in simpler detail",
  "What are the main limitations and risks?",
  "Summarize the key supporting sources",
];

function CitationBadges({ numbers = [], onJump }) {
  if (!numbers.length) return null;
  return (
    <span className="citation-badge-group">
      {numbers.map((num) => (
        <button
          key={num}
          type="button"
          className="citation-link-pill"
          onClick={() => onJump(num)}
          title={`Jump to source [${num}]`}
        >
          [{num}]
        </button>
      ))}
    </span>
  );
}

export default function ResearchResult({
  result,
  isLoading,
  onToggleSave,
  onSendFollowUp,
  isSendingFollowUp = false,
}) {
  const [highlightedCitation, setHighlightedCitation] = useState(null);
  const [followUpText, setFollowUpText] = useState("");
  const [followUpError, setFollowUpError] = useState("");

  function jumpToSource(citationNumber) {
    setHighlightedCitation(citationNumber);
    const el = document.getElementById(`citation-card-${citationNumber}`);
    if (el) {
      el.scrollIntoView({ behavior: "smooth", block: "center" });
    }
    window.setTimeout(() => {
      setHighlightedCitation((prev) => (prev === citationNumber ? null : prev));
    }, 2400);
  }

  async function handleFollowUpSubmit(event) {
    event.preventDefault();
    const cleaned = followUpText.trim();
    if (cleaned.length < 2) {
      setFollowUpError("Please enter at least 2 characters for your follow-up.");
      return;
    }
    setFollowUpError("");
    setFollowUpText("");
    await onSendFollowUp(result.id, cleaned);
  }

  if (isLoading) {
    return (
      <section className="panel loading-skeleton-panel" aria-busy="true">
        <div className="skel skel-lg" />
        <div className="skel skel-md" />
        <div className="skel skel-sm" />
        <div className="skel-grid">
          <div className="skel skel-box" />
          <div className="skel skel-box" />
        </div>
      </section>
    );
  }

  if (!result) {
    return (
      <section className="panel empty-report-panel">
        <h3>Ready for Enterprise Research</h3>
        <p className="muted-text">
          Enter a question above to generate a complete report with academic papers, numbered
          citations, Wikimedia Commons imagery, export options, and continuous follow-up chat.
        </p>
      </section>
    );
  }

  const findings = result.key_findings || [];
  const concepts = result.important_concepts || [];
  const arch = result.technical_architecture || { overview: "", layers: [], data_flow: "" };
  const advLim = result.advantages_and_limitations || { advantages: [], limitations: [] };
  const images = result.images || [];
  const papers = result.academic_papers || [];
  const sources = result.sources || [];
  const furtherReading = result.further_reading || [];
  const followUps = result.follow_up_messages || [];
  const profileLabel =
    RESEARCH_PROFILES.find((p) => p.id === result.research_profile)?.label ||
    result.research_profile ||
    "General";

  return (
    <div className="report-container">
      {/* Provenance, Save & Export Header Card */}
      <section className="panel report-header-panel">
        <div className="report-top-row">
          <div className="report-badges">
            <span className="pill pill-mode">
              {result.is_simulated_ai ? "Simulated Mock AI Synthesis" : result.mode.toUpperCase()}
            </span>
            <span className="pill pill-depth">Depth: {result.depth}</span>
            <span className="pill pill-neutral">Lens: {profileLabel}</span>
            <span className="pill pill-neutral">Sources: {result.source_provider}</span>
            <span className="pill pill-neutral">
              Region: {result.aws_region} ({result.aws_region_verified ? "Verified" : "Target Only"})
            </span>
            <span className="pill pill-neutral">{result.latency_ms} ms</span>
          </div>

          <div className="report-action-toolbar">
            <div className="export-group" role="group" aria-label="Download report">
              <a
                href={getExportUrl(result.id, "pdf")}
                download
                className="export-btn"
                title="Download report as PDF"
              >
                <Download size={14} /> PDF
              </a>
              <a
                href={getExportUrl(result.id, "docx")}
                download
                className="export-btn"
                title="Download report as Microsoft Word (.docx)"
              >
                <Download size={14} /> Word
              </a>
              <a
                href={getExportUrl(result.id, "xlsx")}
                download
                className="export-btn"
                title="Download report as Excel (.xlsx)"
              >
                <Download size={14} /> Excel
              </a>
            </div>

            <button
              type="button"
              className={`save-toggle-btn ${result.is_saved ? "saved" : ""}`}
              onClick={() => onToggleSave(result.id, !result.is_saved)}
            >
              {result.is_saved ? <BookmarkCheck size={16} /> : <Bookmark size={16} />}
              {result.is_saved ? "Saved" : "Save"}
            </button>
          </div>
        </div>

        <h2 className="report-title">{result.question}</h2>
        <p className="report-meta-line">
          Generated {new Date(result.generated_at).toLocaleString()} &middot; Profile:{" "}
          <code>{result.model_id}</code>
        </p>

        {result.is_simulated_ai && (
          <div className="simulated-banner">
            <ShieldAlert size={16} />
            <span>
              <strong>Mock AI Notice:</strong> Narrative synthesis is simulated locally with zero AWS
              credentials. Academic papers, Wikimedia images, and Wikipedia/Tavily cards reflect
              real retrieved links when online.
            </span>
          </div>
        )}
      </section>

      {/* 1. Executive Summary */}
      <section className="panel">
        <h3 className="section-heading">1. Executive Summary</h3>
        <p className="body-prose">{result.executive_summary || result.summary}</p>
      </section>

      {/* 2. Key Findings */}
      <section className="panel">
        <h3 className="section-heading">2. Key Findings ({findings.length})</h3>
        <ul className="findings-stack">
          {findings.map((finding, idx) => (
            <li key={idx} className="finding-row">
              <span className="finding-num">{idx + 1}</span>
              <div className="finding-body">
                <span>{finding.text}</span>
                <CitationBadges numbers={finding.citation_numbers} onJump={jumpToSource} />
              </div>
            </li>
          ))}
        </ul>
      </section>

      {/* 3. Detailed Explanation */}
      <section className="panel">
        <h3 className="section-heading">3. Detailed Explanation</h3>
        <div className="prose-paragraphs">
          {String(result.detailed_explanation || "")
            .split("\n\n")
            .filter(Boolean)
            .map((para, idx) => (
              <p key={idx}>{para}</p>
            ))}
        </div>
      </section>

      {/* 4. Technical Architecture */}
      <section className="panel">
        <h3 className="section-heading">
          <Layers size={17} /> 4. Technical Architecture
        </h3>
        <p className="body-prose">{arch.overview}</p>
        {arch.layers?.length > 0 && (
          <ul className="arch-layer-list">
            {arch.layers.map((layer, idx) => (
              <li key={idx}>{layer}</li>
            ))}
          </ul>
        )}
        {arch.data_flow && (
          <div className="dataflow-box">
            <span className="mini-heading">Request &amp; Data Flow</span>
            <code>{arch.data_flow}</code>
          </div>
        )}
      </section>

      {/* 5. Important Concepts */}
      <section className="panel">
        <h3 className="section-heading">5. Important Concepts</h3>
        <div className="concepts-grid">
          {concepts.map((concept, idx) => (
            <div key={idx} className="concept-card">
              <div className="concept-top">
                <strong>{concept.term}</strong>
                <CitationBadges numbers={concept.citation_numbers} onJump={jumpToSource} />
              </div>
              <p>{concept.definition}</p>
            </div>
          ))}
        </div>
      </section>

      {/* 6. Advantages and Limitations */}
      <section className="panel">
        <h3 className="section-heading">6. Advantages &amp; Limitations</h3>
        <div className="two-col-grid">
          <div className="subpanel subpanel-ok">
            <h4>Advantages</h4>
            <ul>
              {(advLim.advantages || []).map((item, idx) => (
                <li key={idx}>{item}</li>
              ))}
            </ul>
          </div>
          <div className="subpanel subpanel-warn">
            <h4>Limitations</h4>
            <ul>
              {(advLim.limitations || []).map((item, idx) => (
                <li key={idx}>{item}</li>
              ))}
            </ul>
          </div>
        </div>
      </section>

      {/* 7. Practical Applications */}
      <section className="panel">
        <h3 className="section-heading">7. Practical Applications</h3>
        <ul className="applications-list">
          {(result.practical_applications || []).map((appItem, idx) => (
            <li key={idx}>{appItem}</li>
          ))}
        </ul>
      </section>

      {/* 8. Relevant Images and Visual References */}
      <section className="panel">
        <div className="panel-header">
          <div>
            <h3 className="section-heading">
              <ImageIcon size={17} /> 8. Relevant Images &amp; Visual References ({images.length})
            </h3>
            <p className="muted-text">{result.image_message || "Fetched from Wikimedia Commons."}</p>
          </div>
        </div>

        {result.image_status === "error" && (
          <div className="state-notice error">
            <AlertTriangle size={16} />
            <span>{result.image_message}</span>
          </div>
        )}

        {(result.image_status === "empty" || result.image_status === "disabled") &&
          images.length === 0 && (
            <div className="state-notice empty">
              <span>{result.image_message || "No visual references available for this query."}</span>
            </div>
          )}

        {images.length > 0 && (
          <div className="image-gallery">
            {images.map((img) => (
              <figure key={img.id} className="image-card">
                <div className="image-thumb-wrap">
                  <img src={img.thumbnail_url} alt={img.title} loading="lazy" />
                </div>
                <figcaption className="image-meta">
                  <strong className="image-title" title={img.title}>
                    {img.title}
                  </strong>
                  <span className="image-source">Source: {img.source}</span>
                  <span className="image-attribution" title={img.attribution}>
                    Attribution: {img.attribution}
                  </span>
                  <div className="image-actions">
                    <a href={img.original_url} target="_blank" rel="noreferrer" className="mini-link">
                      Open Original <ExternalLink size={12} />
                    </a>
                    <a href={img.page_url} target="_blank" rel="noreferrer" className="mini-link">
                      Commons Page <ExternalLink size={12} />
                    </a>
                  </div>
                </figcaption>
              </figure>
            ))}
          </div>
        )}
      </section>

      {/* 9. Source References and Citations */}
      <section className="panel">
        <div className="panel-header">
          <div>
            <h3 className="section-heading">9. Source References &amp; Citations ({sources.length})</h3>
            <p className="muted-text">
              Click any numbered citation badge above to highlight its supporting source card here.
            </p>
          </div>
        </div>

        <div className="sources-list-grid">
          {sources.map((src) => {
            const isHighlighted = highlightedCitation === src.citation_number;
            return (
              <article
                key={src.id}
                id={`citation-card-${src.citation_number}`}
                className={`citation-card ${isHighlighted ? "highlighted" : ""}`}
              >
                <div className="citation-card-top">
                  <span className="citation-index">[{src.citation_number}]</span>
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
                  <span>Relevance: {Math.round(src.relevance_score * 100)}%</span>
                </div>
              </article>
            );
          })}
        </div>
      </section>

      {/* 10. Further Reading */}
      <section className="panel">
        <h3 className="section-heading">10. Further Reading</h3>
        <div className="further-list">
          {furtherReading.map((item, idx) => (
            <div key={idx} className="further-item">
              <div>
                {item.url ? (
                  <a href={item.url} target="_blank" rel="noreferrer" className="further-link">
                    {item.title} <ExternalLink size={13} />
                  </a>
                ) : (
                  <strong>{item.title}</strong>
                )}
                <p className="muted-text">{item.reason}</p>
              </div>
              {item.is_simulated && <span className="pill pill-sim">Simulated</span>}
            </div>
          ))}
        </div>
      </section>

      {/* 11. Academic Research Papers (OpenAlex & arXiv) */}
      <section className="panel">
        <div className="panel-header">
          <div>
            <h3 className="section-heading">
              <GraduationCap size={18} /> 11. Available Academic Research Papers ({papers.length})
            </h3>
            <p className="muted-text">
              {result.paper_message || "Real academic works retrieved via OpenAlex & arXiv APIs."}
            </p>
          </div>
        </div>

        {papers.length === 0 ? (
          <div className="state-notice empty">
            <span>
              {result.paper_message || "No matching academic papers were found for this query."}
            </span>
          </div>
        ) : (
          <div className="papers-grid">
            {papers.map((paper) => (
              <article key={paper.id} className="paper-card sub-paper-card">
                <div className="paper-card-top">
                  <span className="pill pill-verified">{paper.provider}</span>
                  <span className="pill pill-neutral">
                    {paper.publication_year || "Year n/a"} &middot; {paper.venue}
                  </span>
                  {paper.cited_by_count !== null && paper.cited_by_count !== undefined && (
                    <span className="pill pill-depth">{paper.cited_by_count} citations</span>
                  )}
                </div>

                <h4 className="paper-title">{paper.title}</h4>
                <p className="paper-authors">{paper.authors.join(", ")}</p>
                <p className="citation-snippet">{paper.abstract_excerpt}</p>

                <div className="paper-links-row">
                  <a href={paper.url} target="_blank" rel="noreferrer" className="mini-link">
                    Open Paper Link <ExternalLink size={12} />
                  </a>
                  {paper.pdf_url && (
                    <a href={paper.pdf_url} target="_blank" rel="noreferrer" className="mini-link">
                      <FileText size={12} /> Open PDF <ExternalLink size={12} />
                    </a>
                  )}
                </div>
              </article>
            ))}
          </div>
        )}
      </section>

      {/* 12. Continuous Research Follow-Up Thread */}
      <section className="panel followup-panel" aria-label="Continue research conversation">
        <div className="panel-header">
          <div>
            <h3 className="section-heading">
              <MessageSquarePlus size={18} /> 12. Continue Research (Follow-Up Questions)
            </h3>
            <p className="muted-text">
              Ask any follow-up message to keep exploring this explanation. Every turn is saved in
              SQLite and included in PDF/Word/Excel exports.
            </p>
          </div>
        </div>

        <div className="chip-row" style={{ marginBottom: 14 }}>
          {FOLLOW_UP_SUGGESTIONS.map((suggestion) => (
            <button
              key={suggestion}
              type="button"
              className="chip-btn"
              disabled={isSendingFollowUp}
              onClick={() => onSendFollowUp(result.id, suggestion)}
            >
              {suggestion}
            </button>
          ))}
        </div>

        {followUps.length > 0 && (
          <div className="followup-thread">
            {followUps.map((msg) => (
              <div key={msg.id} className={`followup-bubble ${msg.role}`}>
                <div className="followup-bubble-head">
                  <strong>{msg.role === "user" ? "You" : "Research Assistant"}</strong>
                  <span>{new Date(msg.created_at).toLocaleTimeString()}</span>
                </div>
                <p>{msg.content}</p>
                {msg.citation_numbers?.length > 0 && (
                  <CitationBadges numbers={msg.citation_numbers} onJump={jumpToSource} />
                )}
              </div>
            ))}
          </div>
        )}

        <form className="followup-form" onSubmit={handleFollowUpSubmit}>
          <input
            type="text"
            value={followUpText}
            onChange={(e) => {
              setFollowUpText(e.target.value);
              if (followUpError) setFollowUpError("");
            }}
            placeholder="Ask a follow-up question about this explanation, architecture, or papers..."
            maxLength={500}
            disabled={isSendingFollowUp}
          />
          <button
            type="submit"
            className="primary-btn"
            disabled={isSendingFollowUp || followUpText.trim().length < 2}
          >
            {isSendingFollowUp ? (
              <>
                <Loader2 size={15} className="spin" />
                Sending...
              </>
            ) : (
              <>
                <Send size={15} />
                Continue Research
              </>
            )}
          </button>
        </form>
        {followUpError && (
          <p className="field-error" role="alert">
            {followUpError}
          </p>
        )}
      </section>
    </div>
  );
}
