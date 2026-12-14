import type { HardwareInfo, HealthInfo, ModelInfo, ServerInfo } from "../types";
import { useI18n } from "../i18n";

interface Props {
  models: ModelInfo[];
  model: string;
  onModelChange: (name: string) => void;
  servers: ServerInfo[];
  serverUrl: string;
  onServerChange: (url: string) => void;
  health: HealthInfo | null;
  hardware: HardwareInfo | null;
  settingsOpen: boolean;
  onToggleSettings: () => void;
  compareOpen: boolean;
  onToggleCompare: () => void;
  theme: "light" | "dark";
  onToggleTheme: () => void;
  onToggleLang: () => void;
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
  servers,
  serverUrl,
  onServerChange,
  health,
  hardware,
  settingsOpen,
  onToggleSettings,
  compareOpen,
  onToggleCompare,
  theme,
  onToggleTheme,
  onToggleLang,
  busy,
}: Props) {
  const { t, lang } = useI18n();
  const current = model || models[0]?.name || "";

  return (
    <div className="topbar">
      <select
        value={serverUrl}
        onChange={(e) => onServerChange(e.target.value)}
        disabled={busy}
        style={{ maxWidth: 180 }}
        title={t("server")}
      >
        <option value="">{t("local")}</option>
        {servers
          .filter((s) => s.kind === "remote")
          .map((s) => (
            <option key={s.url} value={s.url}>
              {s.name} {s.reachable ? "●" : "○"}
            </option>
          ))}
      </select>

      <select
        value={current}
        onChange={(e) => onModelChange(e.target.value)}
        disabled={busy}
        style={{ maxWidth: 300 }}
        title={t("model")}
      >
        {models.length === 0 && <option value={current}>{current || "—"}</option>}
        {models.map((m) => (
          <option key={m.name} value={m.name}>
            {m.name}
            {m.parameter_size ? ` (${m.parameter_size})` : ""}
            {m.fits_vram === false ? ` — ${t("warnings")}` : ""}
          </option>
        ))}
      </select>

      <span className="grow" />

      {hardware?.gpu_name && (
        <span className="badge" title={`${t("profile")}: ${hardware.profile_label}`}>
          {hardware.gpu_name} · {fmtMB(hardware.vram_total_mb)} · {hardware.profile_label}
        </span>
      )}
      {health && (
        <span className={`badge ${health.ollama_reachable ? "" : "warn"}`}>
          {health.ollama_reachable ? t("ollamaOk") : t("ollamaDown")}
        </span>
      )}

      <div className="seg">
        <button className={compareOpen ? "on" : ""} onClick={onToggleCompare} title={t("compare")}>
          ⇄ {t("compare")}
        </button>
        <button className={settingsOpen ? "on" : ""} onClick={onToggleSettings} title={t("settings")}>
          ⚙
        </button>
      </div>
      <div className="seg">
        <button onClick={onToggleTheme} title={t("theme")}>
          {theme === "dark" ? "☾" : "☀"}
        </button>
        <button onClick={onToggleLang} title={t("lang")}>
          {lang.toUpperCase()}
        </button>
      </div>
    </div>
  );
}
