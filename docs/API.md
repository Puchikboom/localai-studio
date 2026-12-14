# API reference — LocalAI Studio

Base URL: `http://127.0.0.1:8077` (local only). Interactive docs at `/docs`.
All request/response bodies are JSON unless noted.

## System

### `GET /api/health`
Service and Ollama status.
```json
{ "status": "ok", "version": "0.1.0", "ollama_reachable": true,
  "ollama_url": "http://127.0.0.1:11434", "models_count": 1 }
```

### `GET /api/hardware`
Adaptive hardware detection and recommendations.
```json
{
  "gpu_name": "NVIDIA GeForce GTX 1650", "vram_total_mb": 4096, "vram_free_mb": 3727,
  "cuda_version": "13.4", "driver_version": "615.78.08", "compute_capability": "7.5",
  "gpu_count": 1, "cpu": "Intel(R) Core(TM) i5-10300H", "cpu_cores": 8,
  "ram_total_mb": 16133292, "ram_available_mb": 5798708,
  "profile": "vram-4", "profile_label": "4 GB VRAM", "max_params_b": 3.0,
  "quantizations": ["Q4_K_M", "Q4_0", "Q4_K_S"],
  "offload_modes": ["full-gpu", "partial", "cpu"],
  "suggested_models": ["qwen2.5:3b", "llama3.2:3b"],
  "recommendations": ["Perfil 4 GB VRAM: modelos hasta ~3B en Q4_K_M."],
  "warnings": []
}
```
Profiles: `cpu`, `vram-4`, `vram-8`, `vram-12`, `vram-16`, `vram-24`.

### `GET /api/servers`
Configured Ollama endpoints (local + trusted remotes) with reachability.
```json
[{ "name": "Local", "url": "http://127.0.0.1:11434", "kind": "local",
   "reachable": true, "version": "0.40.7", "models_count": 1 }]
```

### `GET /api/models?server=<url>&num_ctx=<int>`
Installed models on a server, with a VRAM-fit flag and an optional warning.

## Conversations

### `GET /api/chats?q=<search>`
List conversations. `q` matches title, model or message content.

### `POST /api/chats`
```json
{ "model": "qwen3:4b", "title": "…", "server_url": "", "system_prompt": "…",
  "params": { "temperature": 0.7, "top_p": 0.9, "top_k": 40, "num_ctx": 4096,
              "repeat_penalty": 1.1, "seed": null, "think": null,
              "num_gpu": null, "num_thread": null, "keep_alive": null } }
```

### `GET /api/chats/{id}` · `PATCH /api/chats/{id}` · `DELETE /api/chats/{id}`
Read / update (title, model, server_url, system_prompt, params) / delete.

### `POST /api/chats/{id}/messages` → `text/event-stream`
Body: `{ "content": "…", "params": <optional override> }`.
Events (`data: {…}\n\n`):

| `type` | Fields |
|---|---|
| `token` | `content` |
| `thinking` | `content` |
| `done` | `metrics: { latency_ms, tokens, tokens_per_sec, total_duration_ms, prompt_tokens }` |
| `error` | `detail` |

Cancelling the request (client abort) persists any partial output.

### `GET /api/chats/{id}/export?format=json|md`
Export a conversation. `md` returns `text/markdown`.

## System prompts

`GET /api/prompts` · `POST /api/prompts` `{name, content}` · `DELETE /api/prompts/{id}`.

## Comparison

### `POST /api/compare` → `text/event-stream`
Runs one prompt across 2–6 models **sequentially**, unloading each before the next.
```json
{ "models": ["m1", "m2"], "content": "…", "system_prompt": "…",
  "params": { … }, "unload_between": true }
```
Events: `model_start`, `token`, `thinking`, `model_done` (with `content` + `metrics`),
`error` (with `model`), `all_done`.

## Errors

Validation errors return `422` with a Pydantic detail. Missing resources return
`404`. Duplicate prompt names return `409`. Ollama failures surface as `error`
events on the stream, not HTTP errors.
