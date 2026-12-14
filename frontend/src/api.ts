// Typed API client. All requests go to the local backend via the /api proxy.

import type {
  CompareEvent,
  ConversationDetail,
  ConversationSummary,
  GenerationParams,
  HardwareInfo,
  HealthInfo,
  ModelInfo,
  ServerInfo,
  StreamEvent,
  SystemPrompt,
} from "./types";

const BASE = "/api";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const resp = await fetch(`${BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!resp.ok) {
    let detail = `${resp.status} ${resp.statusText}`;
    try {
      const body = await resp.json();
      if (body?.detail)
        detail = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
    } catch {
      /* keep default */
    }
    throw new Error(detail);
  }
  if (resp.status === 204) return undefined as T;
  return (await resp.json()) as T;
}

export const api = {
  health: () => request<HealthInfo>("/health"),
  hardware: () => request<HardwareInfo>("/hardware"),
  servers: () => request<ServerInfo[]>("/servers"),
  models: (server?: string, numCtx?: number) => {
    const params = new URLSearchParams();
    if (server) params.set("server", server);
    if (numCtx) params.set("num_ctx", String(numCtx));
    const qs = params.toString();
    return request<ModelInfo[]>(`/models${qs ? `?${qs}` : ""}`);
  },

  listChats: (q?: string) =>
    request<ConversationSummary[]>(`/chats${q ? `?q=${encodeURIComponent(q)}` : ""}`),
  getChat: (id: number) => request<ConversationDetail>(`/chats/${id}`),
  createChat: (payload: {
    model: string;
    title?: string;
    server_url?: string;
    system_prompt?: string;
    params?: GenerationParams;
  }) => request<ConversationDetail>("/chats", { method: "POST", body: JSON.stringify(payload) }),
  updateChat: (
    id: number,
    payload: Partial<{
      title: string;
      model: string;
      server_url: string;
      system_prompt: string;
      params: GenerationParams;
    }>,
  ) => request<ConversationDetail>(`/chats/${id}`, { method: "PATCH", body: JSON.stringify(payload) }),
  deleteChat: (id: number) => request<void>(`/chats/${id}`, { method: "DELETE" }),

  listPrompts: () => request<SystemPrompt[]>("/prompts"),
  createPrompt: (name: string, content: string) =>
    request<SystemPrompt>("/prompts", { method: "POST", body: JSON.stringify({ name, content }) }),
  deletePrompt: (id: number) => request<void>(`/prompts/${id}`, { method: "DELETE" }),

  exportUrl: (id: number, format: "json" | "md") => `${BASE}/chats/${id}/export?format=${format}`,
};

/** Parse a text/event-stream body, invoking `onEvent` for each frame. */
async function readSSE<T>(body: ReadableStream<Uint8Array>, onEvent: (e: T) => void): Promise<void> {
  const reader = body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const parts = buffer.split("\n\n");
    buffer = parts.pop() ?? "";
    for (const part of parts) {
      const line = part.trim();
      if (!line.startsWith("data:")) continue;
      const json = line.slice(5).trim();
      if (!json) continue;
      try {
        onEvent(JSON.parse(json) as T);
      } catch {
        /* ignore malformed frame */
      }
    }
  }
}

export async function streamMessage(
  chatId: number,
  content: string,
  params: GenerationParams | null,
  onEvent: (event: StreamEvent) => void,
  signal: AbortSignal,
): Promise<void> {
  const resp = await fetch(`${BASE}/chats/${chatId}/messages`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ content, params }),
    signal,
  });
  if (!resp.ok || !resp.body) {
    throw new Error(`No se pudo iniciar la generación (${resp.status})`);
  }
  await readSSE<StreamEvent>(resp.body, onEvent);
}

export async function streamCompare(
  payload: {
    models: string[];
    content: string;
    system_prompt: string;
    params: GenerationParams;
    unload_between: boolean;
  },
  onEvent: (event: CompareEvent) => void,
  signal: AbortSignal,
): Promise<void> {
  const resp = await fetch(`${BASE}/compare`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
    signal,
  });
  if (!resp.ok || !resp.body) {
    throw new Error(`No se pudo iniciar la comparación (${resp.status})`);
  }
  await readSSE<CompareEvent>(resp.body, onEvent);
}
