import { useCallback, useEffect, useRef, useState } from "react";
import { api, streamMessage } from "./api";
import { Composer } from "./components/Composer";
import { MessageList } from "./components/MessageList";
import { SettingsPanel } from "./components/SettingsPanel";
import { Sidebar } from "./components/Sidebar";
import { TopBar } from "./components/TopBar";
import {
  DEFAULT_PARAMS,
  type ConversationDetail,
  type ConversationSummary,
  type GenerationParams,
  type HardwareInfo,
  type HealthInfo,
  type Message,
  type Metrics,
  type ModelInfo,
  type StreamEvent,
  type SystemPrompt,
} from "./types";

export default function App() {
  const [health, setHealth] = useState<HealthInfo | null>(null);
  const [hardware, setHardware] = useState<HardwareInfo | null>(null);
  const [models, setModels] = useState<ModelInfo[]>([]);
  const [prompts, setPrompts] = useState<SystemPrompt[]>([]);
  const [chats, setChats] = useState<ConversationSummary[]>([]);
  const [active, setActive] = useState<ConversationDetail | null>(null);

  const [draftParams, setDraftParams] = useState<GenerationParams>(DEFAULT_PARAMS);
  const [draftSystem, setDraftSystem] = useState("");
  const [settingsOpen, setSettingsOpen] = useState(true);

  const [streaming, setStreaming] = useState(false);
  const [streamText, setStreamText] = useState("");
  const [streamThinking, setStreamThinking] = useState("");
  const [metrics, setMetrics] = useState<Metrics | null>(null);
  const [error, setError] = useState<string | null>(null);

  const abortRef = useRef<AbortController | null>(null);

  const refreshChats = useCallback(async () => {
    setChats(await api.listChats());
  }, []);

  useEffect(() => {
    (async () => {
      try {
        const [h, hw, m, p] = await Promise.all([
          api.health(),
          api.hardware(),
          api.models(),
          api.listPrompts(),
        ]);
        setHealth(h);
        setHardware(hw);
        setModels(m);
        setPrompts(p);
        await refreshChats();
      } catch (e) {
        setError(`No se pudo conectar con el backend: ${(e as Error).message}`);
      }
    })();
  }, [refreshChats]);

  const openChat = useCallback(async (id: number) => {
    setError(null);
    const detail = await api.getChat(id);
    setActive(detail);
    setDraftParams(detail.params);
    setDraftSystem(detail.system_prompt);
  }, []);

  const newChat = useCallback(async () => {
    setError(null);
    const model = models[0]?.name;
    if (!model) {
      setError("No hay modelos instalados en Ollama. Instala uno con `ollama pull <modelo>`.");
      return;
    }
    const conv = await api.createChat({
      model,
      title: "Nueva conversación",
      system_prompt: draftSystem,
      params: draftParams,
    });
    await refreshChats();
    await openChat(conv.id);
  }, [models, draftSystem, draftParams, refreshChats, openChat]);

  const deleteChat = useCallback(
    async (id: number) => {
      if (!confirm("¿Eliminar esta conversación?")) return;
      await api.deleteChat(id);
      if (active?.id === id) setActive(null);
      await refreshChats();
    },
    [active, refreshChats],
  );

  const persistSettings = useCallback(
    async (patch: Partial<{ model: string; params: GenerationParams; system_prompt: string }>) => {
      if (!active) return;
      const updated = await api.updateChat(active.id, patch);
      setActive(updated);
    },
    [active],
  );

  const send = useCallback(
    async (text: string) => {
      if (!active) return;
      setError(null);
      setStreaming(true);
      setStreamText("");
      setStreamThinking("");
      setMetrics(null);

      // Optimistic user bubble.
      const optimistic: Message = {
        id: -Date.now(),
        role: "user",
        content: text,
        thinking: null,
        model: null,
        latency_ms: null,
        tokens: null,
        tokens_per_sec: null,
        created_at: new Date().toISOString(),
      };
      setActive((a) => (a ? { ...a, messages: [...a.messages, optimistic] } : a));

      const controller = new AbortController();
      abortRef.current = controller;

      try {
        // Keep the conversation row in sync so history/export are correct.
        await persistSettings({
          model: active.model,
          params: draftParams,
          system_prompt: draftSystem,
        });
        await streamMessage(
          active.id,
          text,
          draftParams,
          (event: StreamEvent) => {
            if (event.type === "token") setStreamText((t) => t + event.content);
            else if (event.type === "thinking") setStreamThinking((t) => t + event.content);
            else if (event.type === "done") setMetrics(event.metrics);
            else if (event.type === "error") setError(event.detail);
          },
          controller.signal,
        );
      } catch (e) {
        if ((e as Error).name !== "AbortError") setError((e as Error).message);
      } finally {
        abortRef.current = null;
        setStreaming(false);
        setStreamText("");
        setStreamThinking("");
        await openChat(active.id);
        await refreshChats();
      }
    },
    [active, draftParams, draftSystem, persistSettings, openChat, refreshChats],
  );

  const cancel = useCallback(() => abortRef.current?.abort(), []);

  const canExport = !!active && !streaming;

  return (
    <div className={`app ${settingsOpen ? "" : "no-settings"}`}>
      <Sidebar
        chats={chats}
        activeId={active?.id ?? null}
        healthOk={health?.ollama_reachable ?? false}
        onSelect={openChat}
        onNew={newChat}
        onDelete={deleteChat}
        busy={streaming}
      />

      <main className="main">
        <TopBar
          models={models}
          model={active?.model ?? models[0]?.name ?? ""}
          onModelChange={(name) => {
            if (!active) return;
            setActive({ ...active, model: name });
            persistSettings({ model: name });
          }}
          health={health}
          hardware={hardware}
          settingsOpen={settingsOpen}
          onToggleSettings={() => setSettingsOpen((s) => !s)}
          busy={streaming}
        />

        {active ? (
          <>
            <MessageList
              messages={active.messages}
              streamText={streamText}
              streamThinking={streamThinking}
              metrics={metrics}
              streaming={streaming}
              error={error}
            />
            <Composer onSend={send} onCancel={cancel} streaming={streaming} disabled={false} />
          </>
        ) : (
          <div className="empty">
            <div>
              <h2>LocalAI Studio</h2>
              <p>
                Conversa con modelos locales vía Ollama. {models.length} modelo(s) detectado(s).
              </p>
              {error && <div className="error">{error}</div>}
              <button className="primary" onClick={newChat} disabled={streaming}>
                Crear conversación
              </button>
            </div>
          </div>
        )}
      </main>

      {settingsOpen && (
        <SettingsPanel
          params={draftParams}
          onParams={(p) => setDraftParams(p)}
          systemPrompt={draftSystem}
          onSystemPrompt={setDraftSystem}
          prompts={prompts}
          onSavePrompt={async (name, content) => {
            try {
              const p = await api.createPrompt(name, content);
              setPrompts((prev) => [...prev, p]);
            } catch (e) {
              setError((e as Error).message);
            }
          }}
          onDeletePrompt={async (id) => {
            await api.deletePrompt(id);
            setPrompts((prev) => prev.filter((p) => p.id !== id));
          }}
          hardware={hardware}
          onExport={(fmt) => active && window.open(api.exportUrl(active.id, fmt), "_blank")}
          canExport={canExport}
        />
      )}
    </div>
  );
}
