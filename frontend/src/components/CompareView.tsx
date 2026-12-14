import { useRef, useState } from "react";
import { streamCompare } from "../api";
import { useI18n } from "../i18n";
import type { CompareEvent, GenerationParams, HardwareInfo, Metrics, ModelInfo } from "../types";
import { Markdown } from "./Markdown";

interface Column {
  content: string;
  thinking: string;
  metrics: Metrics | null;
  error: string | null;
  status: "pending" | "running" | "done";
}

interface Props {
  models: ModelInfo[];
  params: GenerationParams;
  systemPrompt: string;
  hardware: HardwareInfo | null;
}

export function CompareView({ models, params, systemPrompt, hardware }: Props) {
  const { t } = useI18n();
  const [selected, setSelected] = useState<string[]>([]);
  const [prompt, setPrompt] = useState("");
  const [unload, setUnload] = useState(true);
  const [columns, setColumns] = useState<Record<string, Column>>({});
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const abortRef = useRef<AbortController | null>(null);

  function toggle(name: string) {
    setSelected((s) =>
      s.includes(name) ? s.filter((x) => x !== name) : s.length < 6 ? [...s, name] : s,
    );
  }

  async function run() {
    if (selected.length < 2 || !prompt.trim()) return;
    setError(null);
    setRunning(true);
    const init: Record<string, Column> = {};
    for (const m of selected) init[m] = { content: "", thinking: "", metrics: null, error: null, status: "pending" };
    setColumns(init);

    const controller = new AbortController();
    abortRef.current = controller;
    try {
      await streamCompare(
        {
          models: selected,
          content: prompt,
          system_prompt: systemPrompt,
          params,
          unload_between: unload,
        },
        (e: CompareEvent) => {
          setColumns((prev) => {
            const next = { ...prev };
            if (e.type === "model_start") next[e.model] = { ...next[e.model], status: "running" };
            else if (e.type === "token")
              next[e.model] = { ...next[e.model], content: next[e.model].content + e.content };
            else if (e.type === "thinking")
              next[e.model] = { ...next[e.model], thinking: next[e.model].thinking + e.content };
            else if (e.type === "model_done")
              next[e.model] = { ...next[e.model], status: "done", metrics: e.metrics };
            else if (e.type === "error")
              next[e.model] = { ...next[e.model], status: "done", error: e.detail };
            return next;
          });
        },
        controller.signal,
      );
    } catch (e) {
      if ((e as Error).name !== "AbortError") setError((e as Error).message);
    } finally {
      abortRef.current = null;
      setRunning(false);
    }
  }

  return (
    <>
      <div className="compare-form">
        <div className="hint" style={{ marginBottom: 10 }}>
          {t("compareSubtitle")}
          {hardware && ` · ${t("profile")}: ${hardware.profile_label}`}
        </div>
        <label>{t("selectModels")}</label>
        <div className="model-picker">
          {models.map((m) => (
            <label key={m.name}>
              <input
                type="checkbox"
                checked={selected.includes(m.name)}
                onChange={() => toggle(m.name)}
                disabled={running}
              />
              {m.name}
            </label>
          ))}
        </div>
        <div className="row">
          <textarea
            rows={2}
            placeholder={t("composerPlaceholder")}
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            disabled={running}
          />
          {running ? (
            <button className="danger" onClick={() => abortRef.current?.abort()}>
              ■ {t("stop")}
            </button>
          ) : (
            <button className="primary" onClick={run} disabled={selected.length < 2 || !prompt.trim()}>
              {t("runCompare")}
            </button>
          )}
        </div>
        <label style={{ marginTop: 8, display: "flex", alignItems: "center", gap: 6, textTransform: "none" }}>
          <input
            type="checkbox"
            style={{ width: "auto" }}
            checked={unload}
            onChange={(e) => setUnload(e.target.checked)}
            disabled={running}
          />
          <span style={{ fontSize: 12, color: "var(--text-dim)" }}>{t("unloadBetween")}</span>
        </label>
      </div>

      {error && <div className="error">{error}</div>}

      <div className="compare-grid">
        {Object.entries(columns).map(([model, col]) => (
          <div className="compare-col" key={model}>
            <header>
              <span>{model}</span>
              <span style={{ color: "var(--text-dim)" }}>{col.status}</span>
            </header>
            <div className="body">
              {col.thinking && (
                <details className="thinking">
                  <summary>{t("reasoningToggle")}</summary>
                  <div className="content">{col.thinking}</div>
                </details>
              )}
              {col.error ? (
                <div className="error" style={{ margin: 0 }}>
                  {col.error}
                </div>
              ) : (
                <Markdown>{col.content || "…"}</Markdown>
              )}
            </div>
            {col.metrics && (
              <div className="stats">
                {col.metrics.latency_ms != null && `${(col.metrics.latency_ms / 1000).toFixed(2)} s`}
                {col.metrics.tokens != null && ` · ${col.metrics.tokens} ${t("tokens")}`}
                {col.metrics.tokens_per_sec != null && ` · ${col.metrics.tokens_per_sec} ${t("tokPerSec")}`}
              </div>
            )}
          </div>
        ))}
      </div>
    </>
  );
}
