import { useState } from "react";
import type { GenerationParams, HardwareInfo, SystemPrompt } from "../types";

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
  const [promptName, setPromptName] = useState("");
  const set = (patch: Partial<GenerationParams>) => onParams({ ...params, ...patch });

  return (
    <aside className="settings">
      <div className="section">
        <h3>Prompt de sistema</h3>
        <div className="field">
          <select
            value=""
            onChange={(e) => {
              const p = prompts.find((x) => String(x.id) === e.target.value);
              if (p) onSystemPrompt(p.content);
            }}
          >
            <option value="">— Cargar prompt guardado —</option>
            {prompts.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name}
              </option>
            ))}
          </select>
        </div>
        <div className="field">
          <textarea
            rows={4}
            value={systemPrompt}
            onChange={(e) => onSystemPrompt(e.target.value)}
            placeholder="Instrucciones de sistema para el modelo"
          />
        </div>
        <div className="field" style={{ display: "flex", gap: 6 }}>
          <input placeholder="Nombre del prompt" value={promptName} onChange={(e) => setPromptName(e.target.value)} />
          <button
            disabled={!promptName.trim() || !systemPrompt.trim()}
            onClick={() => {
              onSavePrompt(promptName.trim(), systemPrompt);
              setPromptName("");
            }}
          >
            Guardar
          </button>
        </div>
        {prompts.length > 0 && (
          <div className="hint">
            {prompts.map((p) => (
              <div key={p.id} style={{ display: "flex", justifyContent: "space-between", gap: 6 }}>
                <span>{p.name}</span>
                <button className="ghost danger" onClick={() => onDeletePrompt(p.id)} title="Eliminar">
                  ✕
                </button>
              </div>
            ))}
          </div>
        )}
      </div>

      <div className="section">
        <h3>Parámetros de generación</h3>
        <Slider label="Temperatura" value={params.temperature} min={0} max={2} step={0.05} onChange={(v) => set({ temperature: v })} hint="Creatividad. Bajo = más determinista." />
        <Slider label="Top P" value={params.top_p} min={0} max={1} step={0.05} onChange={(v) => set({ top_p: v })} />
        <Slider label="Top K" value={params.top_k} min={0} max={200} step={1} onChange={(v) => set({ top_k: v })} />
        <Slider label="Repetition penalty" value={params.repeat_penalty} min={0} max={2} step={0.05} onChange={(v) => set({ repeat_penalty: v })} />
        <Slider label="Contexto (num_ctx)" value={params.num_ctx} min={512} max={32768} step={512} onChange={(v) => set({ num_ctx: v })} hint="Más contexto = más VRAM." />
        <div className="field">
          <label>Razonamiento (think)</label>
          <select
            value={params.think === null ? "auto" : String(params.think)}
            onChange={(e) => set({ think: e.target.value === "auto" ? null : e.target.value === "true" })}
          >
            <option value="auto">Auto (según modelo)</option>
            <option value="false">Desactivado (respuesta directa)</option>
            <option value="true">Activado</option>
          </select>
          <div className="hint">Los modelos de razonamiento gastan más tokens pensando.</div>
        </div>
      </div>

      <div className="section">
        <h3>Exportar</h3>
        <div style={{ display: "flex", gap: 6 }}>
          <button disabled={!canExport} onClick={() => onExport("md")}>
            Markdown
          </button>
          <button disabled={!canExport} onClick={() => onExport("json")}>
            JSON
          </button>
        </div>
      </div>

      {hardware && (
        <div className="section">
          <h3>Hardware</h3>
          <div className="hint">
            <div>{hardware.gpu_name ?? "GPU no detectada"}</div>
            {hardware.vram_total_mb != null && (
              <div>
                VRAM: {hardware.vram_total_mb} MB ({hardware.vram_free_mb} MB libres)
              </div>
            )}
            <div>CUDA {hardware.cuda_version ?? "?"} · driver {hardware.driver_version ?? "?"}</div>
            {hardware.recommendations.map((r, i) => (
              <p key={i}>{r}</p>
            ))}
          </div>
        </div>
      )}
    </aside>
  );
}
