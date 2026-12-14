// Minimal i18n: a typed dictionary and a React context. No external library.

import { createContext, useCallback, useContext, useMemo, useState, type ReactNode } from "react";

export type Lang = "es" | "en";

const dict = {
  es: {
    appName: "LocalAI Studio",
    newChat: "Nueva conversación",
    newChatTitle: "Nueva conversación",
    noChats: "Sin conversaciones todavía.",
    search: "Buscar conversaciones…",
    rename: "Renombrar",
    delete: "Eliminar",
    deleteConfirm: "¿Eliminar esta conversación?",
    export: "Exportar",
    exportMd: "Markdown",
    exportJson: "JSON",
    model: "Modelo",
    server: "Servidor",
    local: "Local",
    remote: "Remoto",
    settings: "Parámetros",
    systemPrompt: "Prompt de sistema",
    loadPrompt: "— Cargar prompt guardado —",
    promptName: "Nombre del prompt",
    save: "Guardar",
    generation: "Parámetros de generación",
    temperature: "Temperatura",
    temperatureHint: "Creatividad. Bajo = más determinista.",
    topP: "Top P",
    topK: "Top K",
    repeatPenalty: "Penalización de repetición",
    numCtx: "Contexto (num_ctx)",
    numCtxHint: "Más contexto = más VRAM.",
    seed: "Semilla",
    reasoning: "Razonamiento (think)",
    thinkAuto: "Auto (según modelo)",
    thinkOff: "Desactivado (respuesta directa)",
    thinkOn: "Activado",
    reasoningHint: "Los modelos de razonamiento gastan más tokens pensando.",
    offload: "Offload GPU (capas)",
    offloadAuto: "Auto",
    offloadCpu: "CPU (0 capas)",
    offloadAll: "Todas (-1)",
    keepAlive: "Mantener cargado",
    hardware: "Hardware",
    profile: "Perfil",
    vram: "VRAM",
    free: "libres",
    suggested: "Modelos sugeridos",
    warnings: "Avisos",
    composerPlaceholder: "Escribe un mensaje…  (Enter envía · Shift+Enter salto de línea)",
    send: "Enviar",
    stop: "Detener",
    reasoningToggle: "Razonamiento del modelo",
    you: "Tú",
    assistant: "IA",
    emptyTitle: "LocalAI Studio",
    emptySubtitle: "Conversa con modelos locales vía Ollama.",
    modelsDetected: "modelo(s) detectado(s)",
    createChat: "Crear conversación",
    noModels: "No hay modelos instalados en Ollama. Instala uno con `ollama pull <modelo>`.",
    compare: "Comparar",
    compareTitle: "Comparar modelos",
    compareSubtitle: "Ejecuta el mismo prompt en varios modelos, en secuencia (ideal para poca VRAM).",
    selectModels: "Selecciona 2–6 modelos",
    runCompare: "Ejecutar comparación",
    unloadBetween: "Descargar cada modelo antes del siguiente",
    theme: "Tema",
    light: "Claro",
    dark: "Oscuro",
    lang: "Idioma",
    latency: "Latencia",
    tokens: "tokens",
    tokPerSec: "tok/s",
    connectionError: "No se pudo conectar con el backend",
    ollamaOk: "Ollama OK",
    ollamaDown: "Ollama sin conexión",
    error: "Error",
    cancel: "Cancelar",
    thinkingLabel: "Pensando…",
    copy: "Copiar",
    copied: "Copiado",
  },
  en: {
    appName: "LocalAI Studio",
    newChat: "New conversation",
    newChatTitle: "New conversation",
    noChats: "No conversations yet.",
    search: "Search conversations…",
    rename: "Rename",
    delete: "Delete",
    deleteConfirm: "Delete this conversation?",
    export: "Export",
    exportMd: "Markdown",
    exportJson: "JSON",
    model: "Model",
    server: "Server",
    local: "Local",
    remote: "Remote",
    settings: "Settings",
    systemPrompt: "System prompt",
    loadPrompt: "— Load saved prompt —",
    promptName: "Prompt name",
    save: "Save",
    generation: "Generation parameters",
    temperature: "Temperature",
    temperatureHint: "Creativity. Low = more deterministic.",
    topP: "Top P",
    topK: "Top K",
    repeatPenalty: "Repetition penalty",
    numCtx: "Context (num_ctx)",
    numCtxHint: "More context = more VRAM.",
    seed: "Seed",
    reasoning: "Reasoning (think)",
    thinkAuto: "Auto (model default)",
    thinkOff: "Off (direct answer)",
    thinkOn: "On",
    reasoningHint: "Reasoning models spend more tokens thinking.",
    offload: "GPU offload (layers)",
    offloadAuto: "Auto",
    offloadCpu: "CPU (0 layers)",
    offloadAll: "All (-1)",
    keepAlive: "Keep loaded",
    hardware: "Hardware",
    profile: "Profile",
    vram: "VRAM",
    free: "free",
    suggested: "Suggested models",
    warnings: "Warnings",
    composerPlaceholder: "Type a message…  (Enter sends · Shift+Enter newline)",
    send: "Send",
    stop: "Stop",
    reasoningToggle: "Model reasoning",
    you: "You",
    assistant: "AI",
    emptyTitle: "LocalAI Studio",
    emptySubtitle: "Chat with local models via Ollama.",
    modelsDetected: "model(s) detected",
    createChat: "Create conversation",
    noModels: "No models installed in Ollama. Install one with `ollama pull <model>`.",
    compare: "Compare",
    compareTitle: "Compare models",
    compareSubtitle: "Run the same prompt across several models, sequentially (great for low VRAM).",
    selectModels: "Select 2–6 models",
    runCompare: "Run comparison",
    unloadBetween: "Unload each model before the next",
    theme: "Theme",
    light: "Light",
    dark: "Dark",
    lang: "Language",
    latency: "Latency",
    tokens: "tokens",
    tokPerSec: "tok/s",
    connectionError: "Could not connect to the backend",
    ollamaOk: "Ollama OK",
    ollamaDown: "Ollama offline",
    error: "Error",
    cancel: "Cancel",
    thinkingLabel: "Thinking…",
    copy: "Copy",
    copied: "Copied",
  },
} as const;

export type TKey = keyof (typeof dict)["es"];

interface I18nCtx {
  lang: Lang;
  setLang: (l: Lang) => void;
  t: (key: TKey) => string;
}

const Ctx = createContext<I18nCtx | null>(null);

export function I18nProvider({ children }: { children: ReactNode }) {
  const [lang, setLangState] = useState<Lang>(() => {
    const saved = localStorage.getItem("localai.lang");
    return saved === "en" ? "en" : "es";
  });

  const setLang = useCallback((l: Lang) => {
    localStorage.setItem("localai.lang", l);
    setLangState(l);
  }, []);

  const t = useCallback((key: TKey) => dict[lang][key], [lang]);
  const value = useMemo(() => ({ lang, setLang, t }), [lang, setLang, t]);
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useI18n(): I18nCtx {
  const ctx = useContext(Ctx);
  if (!ctx) throw new Error("useI18n must be used within I18nProvider");
  return ctx;
}
