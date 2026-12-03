import { useCallback, useEffect, useState } from "react";
import {
  BookOpen,
  ExternalLink,
  FileText,
  GraduationCap,
  Loader2,
  Search,
  Sparkles,
} from "lucide-react";
import { searchAcademicPapers } from "../services/api";

export const RESEARCH_PROFILES = [
  {
    id: "phd_academic",
    label: "PhD / Academic Researcher",
    focus: "Peer-reviewed papers (OpenAlex/arXiv), methodology, citation lineage, and open gaps.",
    sampleTopic: "Retrieval-Augmented Generation faithfulness evaluation",
  },
  {
    id: "cloud_architect",
    label: "Cloud & AWS Architect",
    focus: "Managed AWS boundaries (Bedrock, Lambda, S3, RDS), IAM isolation, and scalability.",
    sampleTopic: "Serverless generative AI architecture on Amazon Bedrock",
  },
  {
    id: "ml_engineer",
    label: "AI / ML Engineer",
    focus: "Transformer architectures, vector embeddings, latency, and benchmark metrics.",
    sampleTopic: "Dense passage retrieval and vector database indexing",
  },
  {
    id: "security_analyst",
    label: "Security & Governance Analyst",
    focus: "Least-privilege IAM, LLM OWASP risks, CORS, and credential hygiene.",
    sampleTopic: "Prompt injection mitigation and LLM security controls",
  },
  {
    id: "student_beginner",
    label: "Student / Learner",
    focus: "Clear mental models, intuitive explanations, and step-by-step foundational concepts.",
    sampleTopic: "How large language models and attention mechanisms work",
  },
  {
    id: "general",
    label: "General / Industry Practitioner",
    focus: "Balanced executive summary, practical applications, and cited evidence.",
    sampleTopic: "Enterprise adoption of generative AI assistants",
  },
];

export default function AcademicHubView({ onLaunchProfileResearch }) {
  const [selectedProfile, setSelectedProfile] = useState("phd_academic");
  const [topic, setTopic] = useState("Retrieval-Augmented Generation");
  const [papers, setPapers] = useState([]);
  const [status, setStatus] = useState("idle");
  const [statusMessage, setStatusMessage] = useState("");
  const [error, setError] = useState("");

  const activeProfileObj =
    RESEARCH_PROFILES.find((p) => p.id === selectedProfile) || RESEARCH_PROFILES[0];

  const loadPapers = useCallback(async (searchTopic) => {
    const cleaned = searchTopic.trim();
    if (cleaned.length < 2) {
      setError("Enter at least 2 characters to search research papers.");
      return;
    }

    setError("");
    setStatus("loading");
    try {
      const res = await searchAcademicPapers(cleaned, 10);
      setPapers(res.papers || []);
      setStatus(res.status);
      setStatusMessage(res.message);
    } catch (err) {
      setStatus("error");
      setError(err.message || "Failed to query academic paper providers.");
    }
  }, []);

  useEffect(() => {
    loadPapers("Retrieval-Augmented Generation");
  }, [loadPapers]);

  async function handleSearchPapers(event) {
    event?.preventDefault();
    await loadPapers(topic);
  }

  return (
    <div className="view-stack">
      <section className="panel">
        <div className="panel-header">
          <div>
            <h2>
              <GraduationCap size={20} style={{ verticalAlign: "middle", marginRight: 8 }} />
              PhD &amp; Specialized Researcher Hub
            </h2>
            <p className="muted-text">
              Choose your specialized research track, discover real published papers via OpenAlex &amp;
              arXiv with direct links, or launch a tailored brief.
            </p>
          </div>
        </div>

        <div className="profile-cards-grid" role="radiogroup" aria-label="Researcher category">
          {RESEARCH_PROFILES.map((profile) => {
            const active = selectedProfile === profile.id;
            return (
              <button
                key={profile.id}
                type="button"
                role="radio"
                aria-checked={active}
                className={`profile-select-card ${active ? "active" : ""}`}
                onClick={() => {
                  setSelectedProfile(profile.id);
                  setTopic(profile.sampleTopic);
                }}
              >
                <strong>{profile.label}</strong>
                <span>{profile.focus}</span>
              </button>
            );
          })}
        </div>
      </section>

      <section className="panel">
        <div className="panel-header">
          <div>
            <h3>Find Published Research Papers</h3>
            <p className="muted-text">
              Live literature search powered by OpenAlex &amp; arXiv APIs (real DOIs, authors, and
              open-access PDFs).
            </p>
          </div>
          <button
            type="button"
            className="primary-btn"
            disabled={topic.trim().length < 5}
            onClick={() => onLaunchProfileResearch(topic.trim(), selectedProfile)}
          >
            <Sparkles size={15} />
            Run Full {activeProfileObj.label.split("/")[0].trim()} Brief
          </button>
        </div>

        <form className="paper-search-bar" onSubmit={handleSearchPapers}>
          <div className="search-bar-row flex-1">
            <Search size={16} className="search-icon" aria-hidden="true" />
            <input
              type="search"
              value={topic}
              onChange={(e) => setTopic(e.target.value)}
              placeholder="Search academic topic (e.g., Retrieval-Augmented Generation, Federated Learning, AWS Serverless)..."
              aria-label="Academic paper search topic"
            />
          </div>
          <button type="submit" className="secondary-btn" disabled={status === "loading"}>
            {status === "loading" ? (
              <>
                <Loader2 size={15} className="spin" />
                Searching...
              </>
            ) : (
              <>
                <BookOpen size={15} />
                List Available Papers
              </>
            )}
          </button>
        </form>

        {error && (
          <p className="field-error" role="alert">
            {error}
          </p>
        )}

        {statusMessage && status !== "loading" && (
          <p className="muted-text" style={{ marginTop: 10 }}>
            {statusMessage}
          </p>
        )}
      </section>

      {papers.length > 0 && (
        <div className="papers-grid">
          {papers.map((paper) => (
            <article key={paper.id} className="panel paper-card">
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
    </div>
  );
}
