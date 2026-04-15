import { useState, useRef, useEffect } from "react";

function App() {
  const [input, setInput] = useState("");
  const [jurisdiction, setJurisdiction] = useState("Georgia");
  const [messages, setMessages] = useState([
    { role: "assistant", content: "Hi, I'm LawyerLookup. Select a jurisdiction and ask me anything about the law." }
  ]);
  const [loading, setLoading] = useState(false);
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const send = async () => {
    if (!input.trim() || loading) return;
    const userMsg = { role: "user", content: input };
    const newMessages = [...messages, userMsg];
    setMessages(newMessages);
    setInput("");
    setLoading(true);

    const history = newMessages.slice(1).map(m => ({ role: m.role, content: m.content }));

    setMessages(prev => [...prev, { role: "assistant", content: "", sources: [], streaming: true }]);

    try {
      const res = await fetch("/chat/stream", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: input, history, jurisdiction })
      });

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n\n");
        buffer = lines.pop();

        for (const line of lines) {
          if (!line.startsWith("data: ")) continue;
          try {
            const data = JSON.parse(line.slice(6));
            if (data.type === "sources") {
              setMessages(prev => {
                const updated = [...prev];
                updated[updated.length - 1].sources = data.sources;
                return updated;
              });
            } else if (data.type === "token") {
              setMessages(prev => {
                const updated = [...prev];
                updated[updated.length - 1].content += data.token;
                return updated;
              });
              bottomRef.current?.scrollIntoView({ behavior: "smooth" });
            } else if (data.type === "done") {
              setMessages(prev => {
                const updated = [...prev];
                updated[updated.length - 1].streaming = false;
                return updated;
              });
            }
          } catch {}
        }
      }
    } catch (e) {
      setMessages(prev => {
        const updated = [...prev];
        updated[updated.length - 1].content = "Something went wrong. Please try again.";
        updated[updated.length - 1].streaming = false;
        return updated;
      });
    }
    setLoading(false);
  };

  const switchJurisdiction = (j) => {
    setJurisdiction(j);
    setMessages([{ role: "assistant", content: `Switched to ${j} law. What would you like to know?` }]);
  };

  return (
    <div style={styles.shell}>
      <div style={styles.topbar}>
        <span style={styles.logo}>⚖ LawyerLookup</span>
        <div style={styles.tabs}>
          {["Georgia", "Japan"].map(j => (
            <button
              key={j}
              style={jurisdiction === j ? styles.tabActive : styles.tab}
              onClick={() => switchJurisdiction(j)}
            >{j}</button>
          ))}
        </div>
        <span style={styles.sub}>Powered by Llama 3.1</span>
      </div>
      <div style={styles.messages}>
        {messages.map((m, i) => (
          <div key={i} style={m.role === "user" ? styles.userRow : styles.botRow}>
            <div style={m.role === "user" ? styles.userBubble : styles.botBubble}>
              {m.content}
              {m.streaming && <span style={styles.cursor}>▋</span>}
              {m.sources && m.sources.length > 0 && !m.streaming && (
                <div style={styles.sources}>Sources: {m.sources.join(", ")}</div>
              )}
            </div>
          </div>
        ))}
        <div ref={bottomRef} />
      </div>
      <div style={styles.inputBar}>
        <input
          style={styles.input}
          placeholder={`Ask about ${jurisdiction} law...`}
          value={input}
          onChange={e => setInput(e.target.value)}
          onKeyDown={e => e.key === "Enter" && send()}
          disabled={loading}
        />
        <button
          style={loading ? styles.buttonDisabled : styles.button}
          onClick={send}
          disabled={loading}
        >
          {loading ? "..." : "Send"}
        </button>
      </div>
    </div>
  );
}

const styles = {
  shell: { background: "#111", minHeight: "100vh", color: "#e2e8f0", fontFamily: "sans-serif", display: "flex", flexDirection: "column" },
  topbar: { background: "#1a1a1a", borderBottom: "1px solid #2a2a2a", padding: "12px 24px", display: "flex", alignItems: "center", gap: "16px" },
  logo: { color: "#f0b429", fontWeight: "600", fontSize: "20px" },
  tabs: { display: "flex", gap: "6px" },
  tab: { background: "transparent", border: "1px solid #333", borderRadius: "6px", padding: "6px 14px", color: "#888", fontSize: "13px", cursor: "pointer" },
  tabActive: { background: "#f0b429", border: "1px solid #f0b429", borderRadius: "6px", padding: "6px 14px", color: "#111", fontSize: "13px", fontWeight: "600", cursor: "pointer" },
  sub: { color: "#555", fontSize: "13px", marginLeft: "auto" },
  messages: { flex: 1, padding: "24px", overflowY: "auto", display: "flex", flexDirection: "column", gap: "16px" },
  userRow: { display: "flex", justifyContent: "flex-end" },
  botRow: { display: "flex", justifyContent: "flex-start" },
  userBubble: { background: "#f0b429", color: "#111", padding: "12px 16px", borderRadius: "18px 18px 4px 18px", maxWidth: "70%", fontSize: "14px", lineHeight: "1.6" },
  botBubble: { background: "#1a1a1a", border: "1px solid #2a2a2a", color: "#e2e8f0", padding: "12px 16px", borderRadius: "18px 18px 18px 4px", maxWidth: "75%", fontSize: "14px", lineHeight: "1.7", whiteSpace: "pre-wrap" },
  cursor: { display: "inline-block", marginLeft: "2px", color: "#f0b429" },
  sources: { marginTop: "8px", fontSize: "11px", color: "#f0b429", borderTop: "1px solid #2a2a2a", paddingTop: "6px" },
  inputBar: { background: "#1a1a1a", borderTop: "1px solid #2a2a2a", padding: "16px 24px", display: "flex", gap: "12px" },
  input: { flex: 1, background: "#222", border: "1px solid #333", borderRadius: "8px", padding: "12px 16px", color: "#e2e8f0", fontSize: "14px", outline: "none" },
  button: { background: "#f0b429", border: "none", borderRadius: "8px", padding: "12px 24px", color: "#111", fontSize: "14px", fontWeight: "600", cursor: "pointer" },
  buttonDisabled: { background: "#555", border: "none", borderRadius: "8px", padding: "12px 24px", color: "#888", fontSize: "14px", cursor: "not-allowed" },
};

export default App;
