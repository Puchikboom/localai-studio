import type { HealthInfo, HardwareInfo, ModelInfo } from "../types";

interface Props {
  models: ModelInfo[];
  model: string;
  onModelChange: (name: string) => void;
  health: HealthInfo | null;
  hardware: HardwareInfo | null;
  settingsOpen: boolean;
  onToggleSettings: () => void;
  busy: boolean;
}

function fmtMB(mb: number | null): string {
  if (mb == null) return "?";
  return mb >= 1024 ? `${(mb / 1024).toFixed(1)} GB` : `${mb} MB`;
}

export function TopBar({
  models,
  model,
  onModelChange,
  health,
  hardware,
  settingsOpen,
  onToggleSettings,
  busy,
}: Props) {
  return (
    <div className="topbar">
      <select
        value={model}
        onChange={(e) => onModelChange(e.target.value)}
        disabled={busy}
        style={{ maxWidth: 320 }}
        title="Modelo instalado"
      >
        {models.length === 0 && <option value={model}>{model || "sin modelos"}</option>}
        {models.map((m) => (
          <option key={m.name} value={m.name}>
            {m.name} {m.parameter_size ? `(${m.parameter_size})` : ""}
            {m.fits_vram === false ? " — no cabe en VRAM" : ""}
          </option>
        ))}
      </select>
      <span className="grow" />
      {hardware?.gpu_name && (
        <span className="badge" title={`VRAM libre ${fmtMB(hardware.vram_free_mb)}`}>
          {hardware.gpu_name} · {fmtMB(hardware.vram_total_mb)}
        </span>
      )}
      {health && (
        <span className={`badge ${health.ollama_reachable ? "" : "warn"}`}>
          {health.ollama_reachable ? "Ollama OK" : "Ollama sin conexión"}
        </span>
      )}
      <button onClick={onToggleSettings} title="Parámetros y prompt de sistema">
        {settingsOpen ? "▸ Parámetros" : "⚙ Parámetros"}
      </button>
    </div>
  );
}
