import React, { useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { BrainCircuit, FileText, Send } from "lucide-react";
import AppShell from "../components/AppShell";
import PageTitle from "../components/PageTitle";
import { api } from "../api";

const QUICK_PROMPTS = [
  ["Show my matches", "Show my matches"],
  ["Show my exchanges", "Show my exchanges"],
  ["My listings & requirements", "Show my listings and requirements"],
  ["Polymers Star uses", "What polymers does Star use?"],
  ["Star testing", "Can Star test tensile strength?"],
];

const MARKDOWN_COMPONENTS = {
  table: ({ node, ...props }) => (
    <div className="md-table-wrap">
      <table {...props} />
    </div>
  ),
};

export default function Assistant() {
  const [messages, setMessages] = useState([
    {
      from: "ai",
      text: "Hello! I'm SymbioAI. I can answer questions about your own matches, exchanges, waste listings, and requirements, plus retrieve answers from company documents using Groq.",
      sources: [],
    },
  ]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);

  const send = async promptText => {
    const q = (typeof promptText === "string" ? promptText : input).trim();
    if (!q || busy) return;
    setInput("");
    setMessages(m => [...m, { from: "user", text: q, sources: [] }]);
    setBusy(true);
    try {
      const data = await api("/api/assistant", {
        method: "POST",
        body: JSON.stringify({ message: q }),
      });
      setMessages(m => [
        ...m,
        {
          from: "ai",
          text: data.answer,
          sources: Array.isArray(data.sources) ? data.sources : [],
        },
      ]);
    } catch (e) {
      setMessages(m => [
        ...m,
        {
          from: "ai",
          isError: true,
          text: e.message || "Unable to get a response from SymbioAI right now.",
          sources: [],
        },
      ]);
    } finally {
      setBusy(false);
    }
  };

  return (
    <AppShell>
      <PageTitle
        title="SymbioAI Assistant"
        subtitle="Ask about your company records or uploaded reference documents."
      />
      <div className="chat-card">
        <div className="chat-head">
          <div className="ai-avatar">
            <BrainCircuit />
          </div>
          <div>
            <b>SymbioAI</b>
            <span>Groq LLM · Company-scoped data · Document RAG</span>
          </div>
        </div>
        <div className="messages">
          {messages.map((m, i) => (
            <div className={"message " + m.from + (m.isError ? " error" : "")} key={i}>
              {m.from === "ai" ? (
                <div className="msg-bubble">
                  <div className="msg-markdown">
                    <ReactMarkdown remarkPlugins={[remarkGfm]} components={MARKDOWN_COMPONENTS}>
                      {m.text}
                    </ReactMarkdown>
                  </div>
                  {m.sources && m.sources.length > 0 && (
                    <div className="msg-sources">
                      <span className="msg-sources-label">
                        <FileText size={12} /> Sources
                      </span>
                      {m.sources.map((s, idx) => (
                        <span className="source-chip" key={`${s.document}-${s.section}-${idx}`}>
                          {s.document} · {s.section}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              ) : (
                <div style={{ whiteSpace: "pre-wrap" }}>{m.text}</div>
              )}
            </div>
          ))}
          {busy && (
            <div className="message ai">
              <div>Checking your records and documents…</div>
            </div>
          )}
        </div>
        <div className="quick">
          {QUICK_PROMPTS.map(([label, prompt]) => (
            <button key={label} type="button" disabled={busy} onClick={() => setInput(prompt)}>
              {label}
            </button>
          ))}
        </div>
        <div className="chat-input">
          <input
            value={input}
            onChange={e => setInput(e.target.value)}
            onKeyDown={e => e.key === "Enter" && send()}
            placeholder="Ask about your matches, EX-2026-0001, listings, or Star Enterprises…"
          />
          <button type="button" disabled={busy} onClick={() => send()} aria-label="Send message">
            <Send size={18} />
          </button>
        </div>
      </div>
    </AppShell>
  );
}
