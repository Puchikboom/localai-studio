// Shared types mirroring the backend Pydantic schemas.

export type Role = "system" | "user" | "assistant";

export interface GenerationParams {
  temperature: number;
  top_p: number;
  top_k: number;
  num_ctx: number;
  repeat_penalty: number;
  seed: number | null;
  think: boolean | null;
}

export const DEFAULT_PARAMS: GenerationParams = {
  temperature: 0.7,
  top_p: 0.9,
  top_k: 40,
  num_ctx: 4096,
  repeat_penalty: 1.1,
  seed: null,
  think: null,
};

export interface Message {
  id: number;
  role: Role;
  content: string;
  thinking: string | null;
  model: string | null;
  latency_ms: number | null;
  tokens: number | null;
  tokens_per_sec: number | null;
  created_at: string;
}

export interface ConversationSummary {
  id: number;
  title: string;
  model: string;
  system_prompt: string;
  params: GenerationParams;
  created_at: string;
  updated_at: string;
  message_count: number;
}

export interface ConversationDetail extends ConversationSummary {
  messages: Message[];
}

export interface ModelInfo {
  name: string;
  size: number;
  family: string | null;
  parameter_size: string | null;
  quantization: string | null;
  modified_at: string | null;
  fits_vram: boolean | null;
}

export interface HardwareInfo {
  gpu_name: string | null;
  vram_total_mb: number | null;
  vram_free_mb: number | null;
  cuda_version: string | null;
  driver_version: string | null;
  compute_capability: string | null;
  cpu: string | null;
  ram_total_mb: number | null;
  ram_available_mb: number | null;
  recommendations: string[];
}

export interface SystemPrompt {
  id: number;
  name: string;
  content: string;
  created_at: string;
}

export interface HealthInfo {
  status: "ok" | "degraded";
  version: string;
  ollama_reachable: boolean;
  ollama_url: string;
  models_count: number;
}

export interface Metrics {
  latency_ms?: number;
  tokens?: number;
  tokens_per_sec?: number;
  total_duration_ms?: number;
  prompt_tokens?: number;
}

export type StreamEvent =
  | { type: "token"; content: string }
  | { type: "thinking"; content: string }
  | { type: "done"; metrics: Metrics }
  | { type: "error"; detail: string };
