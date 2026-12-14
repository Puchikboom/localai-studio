import { useCallback, useEffect, useRef, useState } from "react";
import { api, streamMessage } from "./api";
import { CompareView } from "./components/CompareView";
import { Composer } from "./components/Composer";
import { MessageList } from "./components/MessageList";
import { SettingsPanel } from "./components/SettingsPanel";
import { Sidebar } from "./components/Sidebar";
import { TopBar } from "./components/TopBar";
import { useI18n } from "./i18n";
import { useTheme } from "./theme";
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
  type ServerInfo,
  type StreamEvent,
  type SystemPrompt,
} from "./types";

export default function App() {
  const { t, lang, setLang } = useI18n();
  const { theme, toggle: toggleTheme } = useTheme();

  const [health, setHealth] = useState<HealthInfo | null>(null);
  const [hardware, setHardware] = useState<HardwareInfo | null>(null);
  const [servers, setServers] = useState<ServerInfo[]>([]);
  const [serverUrl, setServerUrl] = useState("");
  const [models, setModels] = useState<ModelInfo[]>([]);
  const [prompts, setPrompts] = useState<SystemPrompt[]>([]);
  const [chats, setChats] = useState<ConversationSummary[]>([]);
  const [search, setSearch] = useState("");
  const [active, setActive] = useState<ConversationDetail | null>(null);

  const [draftParams, setDraftParams] = useState<GenerationParams>(DEFAULT_PARAMS);
  const [draftSystem, setDraftSystem] = useState("");
  const [settingsOpen, setSettingsOpen] = useState(true);
  const [compareOpen, setCompareOpen] = useState(false);

  const [streaming, setStreaming] = useState(false);
  const [streamText, setStreamText] = useState("");
  const [streamThinking, setStreamThinking] = useState("");
  const [metrics, setMetrics] = useState<Metrics | null>(null);
  const [error, setError] = useState<string | null>(null);

  const abortRef = useRef<AbortController | null>(null);

  const refreshChats = useCallback(async (q = search) => {
    setChats(await api.listChats(q || undefined));
  }, [search]);

  const reloadModels = useCallback(async (url: string) => {
    setModels(await api.models(url || undefined));
  }, []);

  const reload = useCallback(async () => {
    setError(null);
    try {
      const [h, hw, srv, p] = await Promise.all([
        api.health(),
        api.hardware(),
        api.servers(),
        api.listPrompts(),
      ]);
      setHealth(h);
      setHardware(hw);
      setServers(srv);
      setPrompts(p);
      await reloadModels(serverUrl);
      await refreshChats("");
    } catch (e) {
      setError(`${t("connectionError")}: ${(e as Error).message}`);
    }
  }, [reloadModels, refreshChats, serverUrl, t]);

  useEffect(() => {
    reload();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    const id = setTimeout(() => {
      refreshChats(search).catch(() => undefined);
    }, 200);
    return () => clearTimeout(id);
  }, [search, refreshChats]);

  useEffect(() => {
    reloadModels(serverUrl).catch(() => undefined);
  }, [serverUrl, reloadModels]);

  const openChat = useCallback(async (id: number) => {
    setError(null);
    try {
      const detail = await api.getChat(id);
      setActive(detail);
      setDraftParams(detail.params);
      setDraftSystem(detail.system_prompt);
      if (detail.server_url !== serverUrl) setServerUrl(detail.server_url);
    } catch (e) {
      setError((e as Error).message);
    }
  }, [serverUrl]);

  const newChat = useCallback(async () => {
    setError(null);
    const model = models[0]?.name;
    if (!model) {
      setError(t("noModels"));
      return;
    }
    try {
      const conv = await api.createChat({
        model,
        title: t("newChatTitle"),
        server_url: serverUrl,
        system_prompt: draftSystem,
        params: draftParams,
      });
      await refreshChats("");
      await openChat(conv.id);
    } catch (e) {
      setError((e as Error).message);
    }
  }, [models, serverUrl, draftSystem, draftParams, refreshChats, openChat, t]);

  const deleteChat = useCallback(
    async (id: number) => {
      if (!confirm(t("deleteConfirm"))) return;
      try {
        await api.deleteChat(id);
        if (active?.id === id) setActive(null);
        await refreshChats("");
      } catch (e) {
        setError((e as Error).message);
      }
    },
    [active, refreshChats, t],
  );

  const renameChat = useCallback(
    async (id: number, title: string) => {
      try {
        const updated = await api.updateChat(id, { title });
        if (active?.id === id) setActive(updated);
        await refreshChats(search);
      } catch (e) {
        setError((e as Error).message);
      }
    },
    [active, refreshChats, search],
  );

  const persistSettings = useCallback(
    async (patch: Partial<{ model: string; server_url: string; params: GenerationParams; system_prompt: string }>) => {
      if (!active) return;
      try {
        const updated = await api.updateChat(active.id, patch);
        setActive(updated);
      } catch (e) {
        setError((e as Error).message);
      }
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
        await persistSettings({
          model: active.model,
          server_url: active.server_url,
          params: draftParams,
          system_prompt: draftSystem,
        });
        await streamMessage(
          active.id,
          text,
          draftParams,
          (event: StreamEvent) => {
            if (event.type === "token") setStreamText((v) => v + event.content);
            else if (event.type === "thinking") setStreamThinking((v) => v + event.content);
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
        await refreshChats("");
      }
    },
    [active, draftParams, draftSystem, persistSettings, openChat, refreshChats],
  );

  const cancel = useCallback(() => abortRef.current?.abort(), []);

  return (
    <div className={`app ${settingsOpen ? "" : "no-settings"}`}>
      <Sidebar
        chats={chats}
        activeId={active?.id ?? null}
        healthOk={health?.ollama_reachable ?? false}
        search={search}
        onSearch={setSearch}
        onSelect={openChat}
        onNew={newChat}
        onDelete={deleteChat}
        onRename={renameChat}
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
          servers={servers}
          serverUrl={serverUrl}
          onServerChange={setServerUrl}
          health={health}
          hardware={hardware}
          settingsOpen={settingsOpen}
          onToggleSettings={() => setSettingsOpen((s) => !s)}
          compareOpen={compareOpen}
          onToggleCompare={() => setCompareOpen((s) => !s)}
          theme={theme}
          onToggleTheme={toggleTheme}
          onToggleLang={() => setLang(lang === "es" ? "en" : "es")}
          busy={streaming}
        />

        {compareOpen ? (
          <CompareView models={models} params={draftParams} systemPrompt={draftSystem} hardware={hardware} />
        ) : active ? (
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
              <h2>{t("emptyTitle")}</h2>
              <p>
                {t("emptySubtitle")} {models.length} {t("modelsDetected")}.
              </p>
              {error && <div className="error">{error}</div>}
              <button className="primary" onClick={newChat} disabled={streaming}>
                {t("createChat")}
              </button>
            </div>
          </div>
        )}
      </main>

      {settingsOpen && (
        <SettingsPanel
          params={draftParams}
          onParams={setDraftParams}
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
            try {
              await api.deletePrompt(id);
              setPrompts((prev) => prev.filter((p) => p.id !== id));
            } catch (e) {
              setError((e as Error).message);
            }
          }}
          hardware={hardware}
          onExport={(fmt) => active && window.open(api.exportUrl(active.id, fmt), "_blank")}
          canExport={!!active && !streaming}
        />
      )}
    </div>
  );
}
