import { useState, useEffect, useRef, useCallback } from "react";
import "./App.css";
import {
  uploadFile,
  uploadText,
  listDocuments,
  deleteDocument,
  askQuestion,
  getHealth,
} from "./services/api";

function useToast() {
  const [toasts, setToasts] = useState([]);
  const add = useCallback((msg, type = "info") => {
    const id = Date.now();
    setToasts((t) => [...t, { id, msg, type }]);
    setTimeout(() => setToasts((t) => t.filter((x) => x.id !== id)), 4000);
  }, []);
  return { toasts, add };
}

function Sidebar({ docs, onDocsChange, toast }) {
  const [dragging, setDragging] = useState(false);
  const [paste, setPaste] = useState("");
  const [uploading, setUploading] = useState(false);

  const handleFile = async (file) => {
    if (!file) return;
    setUploading(true);
    try {
      const res = await uploadFile(file);
      toast.add(`✓ ${res.data.filename} — ${res.data.chunk_count} chunks`, "success");
      onDocsChange();
    } catch (e) {
      toast.add(e.response?.data?.detail || "Upload failed", "error");
    } finally {
      setUploading(false);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setDragging(false);
    const file = e.dataTransfer.files[0];
    if (file) handleFile(file);
  };

  const handlePasteUpload = async () => {
    if (!paste.trim()) return;
    setUploading(true);
    try {
      const res = await uploadText(paste.trim(), "pasted_text.txt", "text");
      toast.add(`✓ ${res.data.chunk_count} chunks ingested`, "success");
      setPaste("");
      onDocsChange();
    } catch (e) {
      toast.add(e.response?.data?.detail || "Upload failed", "error");
    } finally {
      setUploading(false);
    }
  };

  const handleDelete = async (doc_id, filename) => {
    try {
      await deleteDocument(doc_id);
      toast.add(`Deleted ${filename}`, "info");
      onDocsChange();
    } catch {
      toast.add("Delete failed", "error");
    }
  };

  const fileIcon = (filename) => {
    const ext = filename?.split(".").pop()?.toLowerCase();
    if (ext === "json") return "📋";
    return "📄";
  };

  return (
    <aside className="sidebar">
      <div className="sidebar-section">
        <h3>Upload Content</h3>
        <div
          className={`drop-zone ${dragging ? "dragging" : ""}`}
          onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
          onDragLeave={() => setDragging(false)}
          onDrop={handleDrop}
        >
          <input
            type="file"
            accept=".txt,.json,text/plain,application/json"
            onChange={(e) => handleFile(e.target.files[0])}
          />
          <div className="icon">📁</div>
          <p>Drop a file or <span>browse</span></p>
          <p style={{ fontSize: 11, marginTop: 4 }}>Supports .txt · .json</p>
        </div>

        <div className="paste-area">
          <textarea
            value={paste}
            onChange={(e) => setPaste(e.target.value)}
            placeholder="…or paste text here"
            rows={3}
          />
          <button
            className="btn btn-primary"
            onClick={handlePasteUpload}
            disabled={uploading || !paste.trim()}
          >
            {uploading ? "Uploading…" : "Upload Pasted Text"}
          </button>
        </div>
      </div>

      <div className="sidebar-section" style={{ flex: "none" }}>
        <h3>Documents ({docs.length})</h3>
      </div>

      <div className="doc-list">
        {docs.length === 0 && (
          <p style={{ color: "var(--text-muted)", fontSize: 13, padding: "12px 8px" }}>
            No documents yet.
          </p>
        )}
        {docs.map((doc) => (
          <div className="doc-item" key={doc.id}>
            <span className="doc-icon">{fileIcon(doc.filename)}</span>
            <div className="doc-info">
              <div className="doc-name" title={doc.filename}>{doc.filename}</div>
              <div className="doc-meta">{doc.chunk_count} chunks · {doc.content_type}</div>
            </div>
            <div className="doc-del">
              <button
                className="btn btn-sm btn-danger"
                onClick={() => handleDelete(doc.id, doc.filename)}
              >
                ✕
              </button>
            </div>
          </div>
        ))}
      </div>
    </aside>
  );
}


function QACard({ item }) {
  return (
    <div className="qa-card">
      <div className="qa-question">
        <span className="q-icon">?</span>
        <span>{item.question}</span>
      </div>
      <div className="qa-answer">{item.answer}</div>
      <div className="qa-meta">
        <span className="pill">{item.retrieval_method}</span>
        {item.cached && <span className="pill cached">⚡ cached</span>}
        <span style={{ marginLeft: "auto" }}>{item.sources.length} source(s)</span>
      </div>
      {item.sources.length > 0 && (
        <div className="sources">
          <h4>Sources</h4>
          {item.sources.map((src, i) => (
            <div className="source-item" key={i}>
              <div className="source-header">
                <span className="source-filename">📄 {src.filename}</span>
                <span style={{ color: "var(--text-muted)", fontSize: 11 }}>
                  chunk #{src.chunk_index}
                </span>
                <span className="source-score">score: {src.score.toFixed(3)}</span>
              </div>
              <div className="source-text">{src.chunk_text}</div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export default function App() {
  const toast = useToast();
  const [docs, setDocs] = useState([]);
  const [health, setHealth] = useState(null);
  const [history, setHistory] = useState([]);
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const bottomRef = useRef(null);

  const fetchDocs = useCallback(async () => {
    try {
      const res = await listDocuments();
      setDocs(res.data);
    } catch { /* ignore */ }
  }, []);

  const fetchHealth = useCallback(async () => {
    try {
      const res = await getHealth();
      setHealth(res.data);
    } catch { /* ignore */ }
  }, []);

  useEffect(() => {
    fetchDocs();
    fetchHealth();
    const interval = setInterval(fetchHealth, 15000);
    return () => clearInterval(interval);
  }, [fetchDocs, fetchHealth]);

  const handleAsk = async () => {
    if (!question.trim() || loading) return;
    const q = question.trim();
    setQuestion("");
    setLoading(true);
    try {
      const res = await askQuestion(q, 5);
      setHistory((h) => [...h, res.data]);
      setTimeout(() => bottomRef.current?.scrollIntoView({ behavior: "smooth" }), 100);
      fetchHealth();
    } catch (e) {
      toast.add(e.response?.data?.detail || "Query failed", "error");
    } finally {
      setLoading(false);
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleAsk();
    }
  };

  return (
    <div className="layout">
      {/* Header */}
      <header className="header">
        <span className="logo">🔍 QA Service</span>
        <span className="tagline">BM25 · Extractive QA · No external AI</span>
        {health && (
          <span className={`badge ${health.status === "ok" ? "ok" : ""}`}>
            {health.status === "ok" ? "● " : "○ "}{health.document_count} docs · {health.total_chunks} chunks
          </span>
        )}
      </header>

      {/* Sidebar */}
      <Sidebar docs={docs} onDocsChange={() => { fetchDocs(); fetchHealth(); }} toast={toast} />

      {/* Main */}
      <main className="main">
        <div className="answer-area">
          {history.length === 0 && !loading && (
            <div className="empty-state">
              <div className="big-icon">💬</div>
              <p>Upload a document, then ask a question.</p>
              <p style={{ fontSize: 12, color: "var(--text-muted)" }}>
                Retrieval uses BM25 + keyword boost. No external APIs.
              </p>
            </div>
          )}
          {history.map((item, i) => (
            <QACard key={i} item={item} />
          ))}
          {loading && (
            <div className="loader">
              <div className="spinner" />
              Retrieving and generating answer…
            </div>
          )}
          <div ref={bottomRef} />
        </div>

        {/* Input bar */}
        <div className="question-bar">
          <textarea
            rows={1}
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask a question about your documents… (Enter to send)"
            disabled={loading}
          />
          <button
            className="btn-ask"
            onClick={handleAsk}
            disabled={loading || !question.trim()}
            title="Send"
          >
            ➤
          </button>
        </div>
      </main>

      {/* Toasts */}
      <div className="toast-container">
        {toast.toasts.map((t) => (
          <div key={t.id} className={`toast ${t.type}`}>{t.msg}</div>
        ))}
      </div>
    </div>
  );
}
