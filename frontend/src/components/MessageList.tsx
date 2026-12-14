import type { Message, Metrics } from "../types";

interface Props {
  messages: Message[];
  streamText: string;
  streamThinking: string;
  metrics: Metrics | null;
  streaming: boolean;
  error: string | null;
}

function Thinking({ text }: { text: string }) {
  if (!text) return null;
  return (
    <details className="thinking">
      <summary>Razonamiento del modelo</summary>
      <div className="content">{text}</div>
    </details>
  );
}

function Stats({ m }: { m: { latency_ms: number | null; tokens: number | null; tokens_per_sec: number | null } }) {
  if (m.latency_ms == null && m.tokens == null) return null;
  return (
    <div className="stats">
      {m.latency_ms != null && `${(m.latency_ms / 1000).toFixed(2)} s`}
      {m.tokens != null && ` · ${m.tokens} tokens`}
      {m.tokens_per_sec != null && ` · ${m.tokens_per_sec} tok/s`}
    </div>
  );
}

export function MessageList({ messages, streamText, streamThinking, metrics, streaming, error }: Props) {
  return (
    <div className="messages">
      {messages.map((m) => (
        <div key={m.id} className={`msg ${m.role}`}>
          <div className="avatar">{m.role === "user" ? "Tú" : "IA"}</div>
          <div style={{ flex: 1 }}>
            {m.role === "assistant" && m.thinking && <Thinking text={m.thinking} />}
            <div className="bubble">{m.content}</div>
            {m.role === "assistant" && <Stats m={m} />}
          </div>
        </div>
      ))}

      {streaming && (
        <div className="msg assistant">
          <div className="avatar">IA</div>
          <div style={{ flex: 1 }}>
            {streamThinking && <Thinking text={streamThinking} />}
            <div className={`bubble ${!streamText ? "cursor" : ""}`}>{streamText || "…"}</div>
            {metrics && <Stats m={{ latency_ms: metrics.latency_ms ?? null, tokens: metrics.tokens ?? null, tokens_per_sec: metrics.tokens_per_sec ?? null }} />}
          </div>
        </div>
      )}

      {error && <div className="error">{error}</div>}
    </div>
  );
}
