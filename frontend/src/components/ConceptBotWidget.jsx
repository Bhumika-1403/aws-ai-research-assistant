import { useState } from "react";
import { Bot, ExternalLink, HelpCircle, Loader2, Send, X } from "lucide-react";
import { explainConcept } from "../services/api";

const QUICK_TERMS = ["RAG", "Amazon Bedrock", "IAM", "Embeddings", "DOI", "CORS"];

export default function ConceptBotWidget({ activeQuestion = "" }) {
  const [isOpen, setIsOpen] = useState(false);
  const [term, setTerm] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState("");
  const [messages, setMessages] = useState([
    {
      id: "welcome",
      role: "bot",
      term: "Concept Helper Bot",
      text: "Type any confusing word, acronym, or technical phrase from your research and I will explain its meaning clearly.",
      related: QUICK_TERMS.slice(0, 4),
    },
  ]);

  async function lookupTerm(targetTerm) {
    const cleaned = targetTerm.trim();
    if (!cleaned || isLoading) return;

    setIsLoading(true);
    setError("");
    setTerm("");

    const userMsg = {
      id: `u-${Date.now()}`,
      role: "user",
      text: `What does "${cleaned}" mean?`,
    };
    setMessages((prev) => [...prev, userMsg]);

    try {
      const res = await explainConcept(cleaned, activeQuestion || null);
      setMessages((prev) => [
        ...prev,
        {
          id: `b-${Date.now()}`,
          role: "bot",
          term: res.term,
          text: res.explanation,
          example: res.example,
          sourceLabel: res.source_label,
          sourceUrl: res.source_url,
          related: res.related_terms || [],
        },
      ]);
    } catch (err) {
      setError(err.message || "Could not look up that term right now.");
    } finally {
      setIsLoading(false);
    }
  }

  function handleSubmit(event) {
    event.preventDefault();
    lookupTerm(term);
  }

  return (
    <div className="corner-bot-anchor">
      {isOpen ? (
        <section
          className="corner-bot-panel glass-panel"
          aria-label="Concept Helper Bot"
        >
          <div className="bot-header">
            <div className="bot-title-group">
              <div className="bot-avatar" aria-hidden="true">
                <Bot size={16} />
              </div>
              <div>
                <strong>Concept Helper Bot</strong>
                <small>Plain-English term &amp; acronym explainer</small>
              </div>
            </div>
            <button
              type="button"
              className="icon-close-btn"
              onClick={() => setIsOpen(false)}
              aria-label="Minimize Concept Helper Bot"
            >
              <X size={16} />
            </button>
          </div>

          <div className="bot-quick-terms">
            {QUICK_TERMS.map((item) => (
              <button
                key={item}
                type="button"
                className="bot-chip"
                onClick={() => lookupTerm(item)}
                disabled={isLoading}
              >
                {item}
              </button>
            ))}
          </div>

          <div className="bot-messages">
            {messages.map((msg) => (
              <div key={msg.id} className={`bot-msg ${msg.role}`}>
                {msg.term && msg.role === "bot" && (
                  <strong className="bot-msg-term">{msg.term}</strong>
                )}
                <p>{msg.text}</p>
                {msg.example && (
                  <p className="bot-msg-example">
                    <em>Example:</em> {msg.example}
                  </p>
                )}
                {msg.sourceLabel && (
                  <div className="bot-msg-meta">
                    <span>{msg.sourceLabel}</span>
                    {msg.sourceUrl && (
                      <a href={msg.sourceUrl} target="_blank" rel="noreferrer">
                        Wikipedia <ExternalLink size={11} />
                      </a>
                    )}
                  </div>
                )}
                {msg.related?.length > 0 && (
                  <div className="bot-related-row">
                    {msg.related.map((rel) => (
                      <button
                        key={rel}
                        type="button"
                        className="bot-mini-chip"
                        onClick={() => lookupTerm(rel)}
                      >
                        {rel}
                      </button>
                    ))}
                  </div>
                )}
              </div>
            ))}
            {isLoading && (
              <div className="bot-msg bot">
                <span className="bot-loading">
                  <Loader2 size={14} className="spin" /> Looking up meaning...
                </span>
              </div>
            )}
          </div>

          {error && <p className="bot-error">{error}</p>}

          <form className="bot-input-form" onSubmit={handleSubmit}>
            <input
              type="text"
              value={term}
              onChange={(e) => setTerm(e.target.value)}
              placeholder="Ask meaning of a term (e.g. RAG, IAM, DOI)..."
              maxLength={120}
              disabled={isLoading}
            />
            <button
              type="submit"
              className="primary-btn compact-btn"
              disabled={isLoading || !term.trim()}
              aria-label="Explain term"
            >
              <Send size={14} />
            </button>
          </form>
        </section>
      ) : (
        <button
          type="button"
          className="corner-bot-trigger"
          onClick={() => setIsOpen(true)}
          aria-label="Open Concept Helper Bot"
        >
          <HelpCircle size={18} />
          <span>Concept Helper</span>
        </button>
      )}
    </div>
  );
}
