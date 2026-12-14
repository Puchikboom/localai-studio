import { useState } from "react";
import type { GenerationParams, HardwareInfo, SystemPrompt } from "../types";
import { useI18n } from "../i18n";

interface Props {
  params: GenerationParams;
  onParams: (p: GenerationParams) => void;
  systemPrompt: string;
  onSystemPrompt: (s: string) => void;
  prompts: SystemPrompt[];
  onSavePrompt: (name: string, content: string) => void;
  onDeletePrompt: (id: number) => void;
  hardware: HardwareInfo | null;
  onExport: (format: "json" | "md") => void;
  canExport: boolean;
}

function Slider({
  label,
  value,
  min,
  max,
  step,
  onChange,
  hint,
}: {
  label: string;
  value: number;
  min: number;
  max: number;
  step: number;
  onChange: (v: number) => void;
  hint?: string;
}) {
  return (
    <div className="field">
      <label>
        {label}
        <span className="val">{value}</span>
      </label>
      <input
        type="range"
        min={min}
        max={max}
        step={step}
        value={value}
        onChange={(e) => onChange(Number(e.target.value))}
      />
      {hint && <div className="hint">{hint}</div>}
    </div>
  );
}

export function SettingsPanel({
  params,
  onParams,
  systemPrompt,
  onSystemPrompt,
  prompts,
  onSavePrompt,
  onDeletePrompt,
  hardware,
  onExport,
  canExport,
}: Props) {
  const { t } = useI18n();
  const [promptName, setPromptName] = useState("");
  const set = (patch: Partial<GenerationParams>) => onParams({ ...params, ...patch });

  return (
    <aside className="settings">
      <div className="section">
        <h3>{t("systemPrompt")}</h3>
        <div className="field">
          <select
            value=""
            onChange={(e) => {
              const p = prompts.find((x) => String(x.id) === e.target.value);
              if (p) onSystemPrompt(p.content);
            }}
          >
            <option value="">{t("loadPrompt")}</option>
            {prompts.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name}
              </option>
            ))}
          </select>
        </div>
        <div className="field">
          <textarea rows={4} value={systemPrompt} onChange={(e) => onSystemPrompt(e.target.value)} />
        </div>
        <div className="field" style={{ display: "flex", gap: 6 }}>
          <input
            placeholder={t("promptName")}
            value={promptName}
            onChange={(e) => setPromptName(e.target.value)}
          />
          <button
            disabled={!promptName.trim() || !systemPrompt.trim()}
            onClick={() => {
              onSavePrompt(promptName.trim(), systemPrompt);
              setPromptName("");
            }}
          >
            {t("save")}
          </button>
        </div>
        {prompts.length > 0 && (
          <div className="hint">
            {prompts.map((p) => (
              <div key={p.id} style={{ display: "flex", justifyContent: "space-between", gap: 6 }}>
                <span>{p.name}</span>
                <button className="ghost danger" onClick={() => onDeletePrompt(p.id)}>
                  ✕
                </button>
              </div>
            ))}
          </div>
        )}
      </div>

      <div className="section">
        <h3>{t("generation")}</h3>
        <Slider
          label={t("temperature")}
          value={params.temperature}
          min={0}
          max={2}
          step={0.05}
          onChange={(v) => set({ temperature: v })}
          hint={t("temperatureHint")}
        />
        <Slider label={t("topP")} value={params.top_p} min={0} max={1} step={0.05} onChange={(v) => set({ top_p: v })} />
        <Slider label={t("topK")} value={params.top_k} min={0} max={200} step={1} onChange={(v) => set({ top_k: v })} />
        <Slider
          label={t("repeatPenalty")}
          value={params.repeat_penalty}
          min={0}
          max={2}
          step={0.05}
          onChange={(v) => set({ repeat_penalty: v })}
        />
        <Slider
          label={t("numCtx")}
          value={params.num_ctx}
          min={512}
          max={32768}
          step={512}
          onChange={(v) => set({ num_ctx: v })}
          hint={t("numCtxHint")}
        />
        <div className="field">
          <label>{t("reasoning")}</label>
          <select
            value={params.think === null ? "auto" : String(params.think)}
            onChange={(e) => set({ think: e.target.value === "auto" ? null : e.target.value === "true" })}
          >
            <option value="auto">{t("thinkAuto")}</option>
            <option value="false">{t("thinkOff")}</option>
            <option value="true">{t("thinkOn")}</option>
          </select>
          <div className="hint">{t("reasoningHint")}</div>
        </div>
        <div className="field">
          <label>{t("offload")}</label>
          <select
            value={params.num_gpu === null ? "auto" : String(params.num_gpu)}
            onChange={(e) => set({ num_gpu: e.target.value === "auto" ? null : Number(e.target.value) })}
          >
            <option value="auto">{t("offloadAuto")}</option>
            <option value="0">{t("offloadCpu")}</option>
            <option value="-1">{t("offloadAll")}</option>
          </select>
        </div>
        <div className="field">
          <label>{t("keepAlive")}</label>
          <select
            value={params.keep_alive ?? "5m"}
            onChange={(e) => set({ keep_alive: e.target.value })}
          >
            <option value="5m">5m</option>
            <option value="30m">30m</option>
            <option value="-1">∞</option>
            <option value="0">0</option>
          </select>
        </div>
        <div className="field">
          <label>{t("seed")}</label>
          <input
            type="number"
            min={0}
            placeholder="auto"
            value={params.seed ?? ""}
            onChange={(e) => set({ seed: e.target.value === "" ? null : Number(e.target.value) })}
          />
        </div>
      </div>

      <div className="section">
        <h3>{t("export")}</h3>
        <div style={{ display: "flex", gap: 6 }}>
          <button disabled={!canExport} onClick={() => onExport("md")}>
            {t("exportMd")}
          </button>
          <button disabled={!canExport} onClick={() => onExport("json")}>
            {t("exportJson")}
          </button>
        </div>
      </div>

      {hardware && (
        <div className="section">
          <h3>{t("hardware")}</h3>
          <div className="hint">
            <div>
              <strong>{t("profile")}:</strong> {hardware.profile_label}
            </div>
            <div>{hardware.gpu_name ?? "—"}</div>
            {hardware.vram_total_mb != null && (
              <div>
                {t("vram")}: {hardware.vram_total_mb} MB ({hardware.vram_free_mb} MB {t("free")})
              </div>
            )}
            <div>
              CUDA {hardware.cuda_version ?? "?"} · driver {hardware.driver_version ?? "?"} ·{" "}
              {hardware.cpu_cores ?? "?"} cores
            </div>
            {hardware.quantizations.length > 0 && (
              <div>
                {hardware.quantizations.join(", ")}
              </div>
            )}
            {hardware.suggested_models.length > 0 && (
              <div>
                <strong>{t("suggested")}:</strong> {hardware.suggested_models.join(", ")}
              </div>
            )}
            {hardware.recommendations.map((r, i) => (
              <p key={i}>{r}</p>
            ))}
            {hardware.warnings.map((w, i) => (
              <p key={`w${i}`} style={{ color: "var(--warn)" }}>
                ⚠ {w}
              </p>
            ))}
          </div>
        </div>
      )}
    </aside>
  );
}
