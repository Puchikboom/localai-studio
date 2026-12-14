# LocalAI Studio v1.0.0

First public release of **LocalAI Studio** — a local, privacy-first chat studio
for LLMs running on [Ollama](https://ollama.com).

## Highlights

- **Hardware-adaptive** — detects GPU/VRAM/CPU/RAM at runtime and selects a
  performance profile (cpu, 4/8/12/16/24 GB VRAM). Same build on a 4 GB laptop
  and a 12 GB desktop.
- **Local and remote Ollama** — a local daemon or a trusted remote endpoint
  (e.g. over a private Tailscale network). Never exposed publicly.
- **Streaming chat** (SSE) with cancellation and partial-output recovery.
- **Reasoning models** — separate `thinking` channel, `think` on/off/auto.
- **Model comparison** — run one prompt across 2–6 models **sequentially**,
  unloading each before the next (low-VRAM friendly).
- **Markdown** rendering (tables, code with syntax highlighting).
- **Light/dark themes** and **ES/EN** interface.
- **Conversation management** — search, rename, delete, export (JSON/Markdown).
- **Generation controls** — temperature, top-p, top-k, repeat penalty, context,
  seed, GPU offload (`num_gpu`), CPU threads, keep-alive.
- **Metrics** — latency, tokens and tokens/second per reply.

## Stack

React 19 + TypeScript + Vite · Python + FastAPI · SQLite · Ollama · Docker.

## Quality

- **31 backend tests** (fully offline, fake Ollama client) + **5 E2E tests**
  (browser, real streaming generation).
- `ruff` clean; frontend build runs a TypeScript type-check.
- GitHub Actions CI (backend tests + frontend build).

## Documentation

- `README.md` / `README.es.md` — bilingual overview and installation.
- `docs/ARCHITECTURE.md`, `docs/API.md`, `docs/DOCKER.md`, `docs/CASE-STUDY.md`.
- Demo video: `docs/demo/localai-studio-demo.mp4`.

## Install

```bash
cd backend && uv venv && uv pip install -e ".[dev]"
uv run uvicorn app.main:app --host 127.0.0.1 --port 8077

cd frontend && npm install && npm run dev   # http://127.0.0.1:5173
```

Requires Ollama running locally with at least one model installed.

## Security

The API binds to `127.0.0.1` only and is never exposed publicly. No secrets are
stored in the repository. No model weights are bundled or downloaded
automatically.

## License

MIT.
