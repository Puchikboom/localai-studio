import { useState } from "react";
import type { Message, Metrics } from "../types";
import { useI18n } from "../i18n";
import { Markdown } from "./Markdown";

interface Props {
  messages: Message[];
  streamText: string;
  streamThinking: string;
  metrics: Metrics | null;
  streaming: boolean;
  error: string | null;
}

function Thinking({ text, label }: { text: string; label: string }) {
  if (!text) return null;
  return (
    <details className="thinking">
      <summary>{label}</summary>
      <div className="content">{text}</div>
    </details>
  );
}

function Stats({
  latency,
  tokens,
  tps,
}: {
  latency: number | null;
  tokens: number | null;
  tps: number | null;
}) {
  const { t } = useI18n();
  if (latency == null && tokens == null) return null;
  return (
    <div className="stats">
      {latency != null && `${(latency / 1000).toFixed(2)} s`}
      {tokens != null && ` · ${tokens} ${t("tokens")}`}
      {tps != null && ` · ${tps} ${t("tokPerSec")}`}
    </div>
  );
}

export function MessageList({ messages, streamText, streamThinking, metrics, streaming, error }: Props) {
  const { t } = useI18n();
  const [copiedId, setCopiedId] = useState<number | null>(null);

  function copy(m: Message) {
    navigator.clipboard?.writeText(m.content).then(() => {
      setCopiedId(m.id);
      setTimeout(() => setCopiedId(null), 1200);
    });
  }

  return (
    <div className="messages">
      {messages.map((m) => (
        <div key={m.id} className={`msg ${m.role}`}>
          <div className="avatar">{m.role === "user" ? t("you") : t("assistant")}</div>
          <div style={{ flex: 1, minWidth: 0 }}>
            {m.role === "assistant" && m.thinking && (
              <Thinking text={m.thinking} label={t("reasoningToggle")} />
            )}
            <div className="bubble">
              <Markdown>{m.content}</Markdown>
            </div>
            {m.role === "assistant" && (
              <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
                <Stats latency={m.latency_ms} tokens={m.tokens} tps={m.tokens_per_sec} />
                <button className="ghost" style={{ padding: "2px 6px", fontSize: 11 }} onClick={() => copy(m)}>
                  {copiedId === m.id ? t("copied") : t("copy")}
                </button>
              </div>
            )}
          </div>
        </div>
      ))}

      {streaming && (
        <div className="msg assistant">
          <div className="avatar">{t("assistant")}</div>
          <div style={{ flex: 1, minWidth: 0 }}>
            {streamThinking && <Thinking text={streamThinking} label={t("thinkingLabel")} />}
            <div className={`bubble ${!streamText ? "cursor" : ""}`}>
              {streamText ? <Markdown>{streamText}</Markdown> : "…"}
            </div>
            {metrics && (
              <Stats
                latency={metrics.latency_ms ?? null}
                tokens={metrics.tokens ?? null}
                tps={metrics.tokens_per_sec ?? null}
              />
            )}
          </div>
        </div>
      )}

      {error && <div className="error">{error}</div>}
    </div>
  );
}
