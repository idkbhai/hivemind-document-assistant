import { useState } from "react";
import "./App.css";

const API = "http://127.0.0.1:8000";
const SESSION = crypto.randomUUID(); // a new chat each time the page loads

async function call(path, options) {
  const res = await fetch(API + path, options);
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || "Server error. Check PowerShell.");
  return data;
}

export default function App() {
  const [files, setFiles] = useState([]);
  const [messages, setMessages] = useState([]);
  const [question, setQuestion] = useState("");
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");

  async function upload(event) {
    const file = event.target.files[0];
    if (!file) return;
    const body = new FormData();
    body.append("file", file);
    setBusy("Reading your document...");
    setError("");
    try {
      const data = await call("/upload", { method: "POST", body });
      setFiles((old) => [...new Set([...old, data.filename])]);
    } catch (e) {
      setError(e.message);
    }
    setBusy("");
    event.target.value = "";
  }

  async function ask() {
    const text = question.trim();
    if (!text || busy) return;
    setMessages((old) => [...old, { role: "you", text }]);
    setQuestion("");
    setBusy("Thinking...");
    setError("");
    try {
      const query = new URLSearchParams({ question: text, session_id: SESSION });
      const data = await call("/chat?" + query, { method: "POST" });
      const pages = [...new Set(data.references.map((r) => r.page))];
      setMessages((old) => [...old, { role: "bot", text: data.answer, pages }]);
    } catch (e) {
      setError(e.message);
    }
    setBusy("");
  }

  return (
    <main>
      <header>
        <h1>Document Assistant</h1>
        <label className="upload">
          Upload document
          <input type="file" accept=".pdf,.txt,.md" onChange={upload} />
        </label>
      </header>
      <p className="files">{files.join(", ") || "Upload a PDF, TXT or MD file to begin."}</p>

      <section>
        {messages.map((m, i) => (
          <div key={i} className={m.role}>
            <p>{m.text}</p>
            {m.pages && (
              <div className="pages">
                {m.pages.map((p) => <span key={p}>Page {p}</span>)}
              </div>
            )}
          </div>
        ))}
        {busy && <p className="note">{busy}</p>}
        {error && <p className="error">{error}</p>}
      </section>

      <footer>
        <input
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && ask()}
          placeholder="Ask about your document"
        />
        <button onClick={ask} disabled={!!busy}>Ask</button>
      </footer>
    </main>
  );
}

