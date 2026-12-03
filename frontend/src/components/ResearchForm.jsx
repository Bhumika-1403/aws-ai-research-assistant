import { useEffect, useState } from "react";
import { Eraser, Loader2, Sparkles } from "lucide-react";
import { RESEARCH_PROFILES } from "./AcademicHubView";

const DEPTH_OPTIONS = [
  { value: "quick", label: "Quick", detail: "3 findings · fast overview" },
  { value: "standard", label: "Standard", detail: "5 findings · balanced brief" },
  { value: "deep", label: "Deep Dive", detail: "7 findings · full evidence" },
];

const SUGGESTED_QUESTIONS = [
  "How does Amazon Bedrock integrate securely with FastAPI?",
  "What is Retrieval-Augmented Generation (RAG) and how are citations grounded?",
  "Compare AWS Lambda vs Amazon ECS Fargate for Python APIs",
  "How does quantum computing impact modern cryptography?",
];

const PROGRESS_STAGES = [
  "Validating research prompt, profile, and target region...",
  "Querying live sources (Tavily / Wikipedia) & OpenAlex/arXiv papers...",
  "Fetching visual references from Wikimedia Commons...",
  "Synthesizing report sections and binding numbered citations...",
];

export default function ResearchForm({
  onSubmit,
  isLoading,
  defaultDepth = "standard",
  recentQuestions = [],
  prefillQuestion = "",
  prefillProfile = "general",
}) {
  const [question, setQuestion] = useState(prefillQuestion);
  const [depth, setDepth] = useState(defaultDepth);
  const [researchProfile, setResearchProfile] = useState(prefillProfile);
  const [validationError, setValidationError] = useState("");
  const [stageIndex, setStageIndex] = useState(0);

  useEffect(() => {
    setDepth(defaultDepth);
  }, [defaultDepth]);

  useEffect(() => {
    if (prefillQuestion) {
      setQuestion(prefillQuestion);
      setValidationError("");
    }
  }, [prefillQuestion]);

  useEffect(() => {
    if (prefillProfile) {
      setResearchProfile(prefillProfile);
    }
  }, [prefillProfile]);

  useEffect(() => {
    if (!isLoading) {
      setStageIndex(0);
      return;
    }
    const timer = window.setInterval(() => {
      setStageIndex((prev) => (prev + 1) % PROGRESS_STAGES.length);
    }, 950);
    return () => window.clearInterval(timer);
  }, [isLoading]);

  const trimmedLength = question.trim().length;

  function handleSubmit(event) {
    event.preventDefault();
    const cleaned = question.trim();
    if (cleaned.length < 5) {
      setValidationError("Please enter at least 5 characters for your research question.");
      return;
    }
    if (cleaned.length > 500) {
      setValidationError("Research question must be 500 characters or fewer.");
      return;
    }
    setValidationError("");
    onSubmit({ question: cleaned, depth, research_profile: researchProfile });
  }

  function handleClear() {
    setQuestion("");
    setValidationError("");
  }

  return (
    <section className="panel form-panel" aria-label="Intelligent research query builder">
      <div className="panel-header">
        <div>
          <h2>Intelligent Research Studio</h2>
          <p className="muted-text">
            Pick your researcher track, submit any topic, fetch live citations &amp; academic papers,
            and continue with follow-up questions.
          </p>
        </div>
      </div>

      <form onSubmit={handleSubmit} noValidate>
        <div className="profile-select-row">
          <div className="setting-row">
            <label htmlFor="research-profile-select">Researcher Category / Lens</label>
            <select
              id="research-profile-select"
              value={researchProfile}
              disabled={isLoading}
              onChange={(e) => setResearchProfile(e.target.value)}
            >
              {RESEARCH_PROFILES.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.label}
                </option>
              ))}
            </select>
          </div>
          <p className="profile-focus-note">
            {RESEARCH_PROFILES.find((p) => p.id === researchProfile)?.focus}
          </p>
        </div>

        <div className="field-group">
          <div className="field-label-row">
            <label htmlFor="research-question">Research Question or Topic</label>
            <span className={`char-count ${trimmedLength > 450 ? "warn" : ""}`}>
              {trimmedLength} / 500
            </span>
          </div>

          <textarea
            id="research-question"
            rows={3}
            maxLength={500}
            value={question}
            onChange={(e) => {
              setQuestion(e.target.value);
              if (validationError) setValidationError("");
            }}
            placeholder="e.g., How does Retrieval-Augmented Generation work with Amazon Bedrock and OpenSearch?"
            disabled={isLoading}
          />
          {validationError && (
            <p className="field-error" role="alert">
              {validationError}
            </p>
          )}
        </div>

        <div className="suggestions-block">
          <span className="mini-heading">Suggested Questions</span>
          <div className="chip-row">
            {SUGGESTED_QUESTIONS.map((sample) => (
              <button
                key={sample}
                type="button"
                className="chip-btn"
                disabled={isLoading}
                onClick={() => {
                  setQuestion(sample);
                  setValidationError("");
                }}
              >
                {sample}
              </button>
            ))}
          </div>
        </div>

        {recentQuestions.length > 0 && (
          <div className="suggestions-block">
            <span className="mini-heading">Recent Searches</span>
            <div className="chip-row">
              {recentQuestions.slice(0, 4).map((recent) => (
                <button
                  key={recent}
                  type="button"
                  className="chip-btn recent-chip"
                  disabled={isLoading}
                  onClick={() => {
                    setQuestion(recent);
                    setValidationError("");
                  }}
                >
                  {recent}
                </button>
              ))}
            </div>
          </div>
        )}

        <div className="form-controls-row">
          <div className="depth-selector" role="radiogroup" aria-label="Research depth">
            <span className="mini-heading">Research Depth</span>
            <div className="depth-grid">
              {DEPTH_OPTIONS.map((opt) => {
                const active = depth === opt.value;
                return (
                  <button
                    key={opt.value}
                    type="button"
                    role="radio"
                    aria-checked={active}
                    className={`depth-card ${active ? "active" : ""}`}
                    disabled={isLoading}
                    onClick={() => setDepth(opt.value)}
                  >
                    <strong>{opt.label}</strong>
                    <span>{opt.detail}</span>
                  </button>
                );
              })}
            </div>
          </div>

          <div className="submit-actions">
            <button
              type="button"
              className="secondary-btn"
              onClick={handleClear}
              disabled={isLoading || !question}
            >
              <Eraser size={15} />
              Clear
            </button>
            <button type="submit" className="primary-btn" disabled={isLoading}>
              {isLoading ? (
                <>
                  <Loader2 size={15} className="spin" />
                  Researching...
                </>
              ) : (
                <>
                  <Sparkles size={15} />
                  Generate Brief
                </>
              )}
            </button>
          </div>
        </div>

        {isLoading && (
          <div className="progress-banner" role="status" aria-live="polite">
            <Loader2 size={16} className="spin" />
            <div>
              <strong>Running Research Pipeline</strong>
              <span>{PROGRESS_STAGES[stageIndex]}</span>
            </div>
          </div>
        )}
      </form>
    </section>
  );
}
