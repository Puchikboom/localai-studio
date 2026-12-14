# LocalAI Studio

A local, privacy-first chat studio for LLMs running on [Ollama](https://ollama.com).
Talk to your models, tune generation, keep persistent history in SQLite, compare
models side by side, and measure latency and throughput — **all on your own
machine, with no cloud calls**.

> Independent project by **Daniela Frías** — Software & AI Engineering Lab.
> See [`../../ROADMAP.md`](../../ROADMAP.md) and [`../../HARDWARE.md`](../../HARDWARE.md).

**Repository:** <https://github.com/Puchikboom/localai-studio>

![LocalAI Studio — chat with Markdown](docs/screenshot-chat.png)

## Highlights

- **Adaptive to your hardware.** Detects GPU/VRAM/CPU/RAM at runtime and picks a
  performance profile (`cpu`, 4/8/12/16/24 GB VRAM), so the same build works on a
  4 GB laptop and a 12 GB desktop.
- **Local and remote Ollama.** Talk to a local daemon or a trusted remote one
  (e.g. your desktop GPU over a private Tailscale network) — never exposed publicly.
- **Streaming chat** over Server-Sent Events, with cancellation and partial output kept.
- **Reasoning models** — captures the separate *thinking* channel and can disable it
  (`think: false`) for fast direct answers.
- **Model comparison** — run one prompt across 2–6 models **sequentially**, unloading
  each before the next (low-VRAM friendly).
- **Markdown** rendering with tables, code blocks and syntax highlighting.
- **Light & dark themes**, **ES/EN** interface.
- **Conversation management** — search, rename, delete, export (JSON/Markdown).
- **Generation controls** — temperature, top-p, top-k, repeat penalty, context,
  seed, GPU offload (`num_gpu`), CPU threads, keep-alive.
- **Metrics** — latency, tokens and tokens/second per reply.

| Light theme | Compare view |
|---|---|
| ![Light theme](docs/screenshot-light.png) | ![Compare](docs/screenshot-compare-light.png) |

**Demo video:** [`docs/demo/localai-studio-demo.mp4`](docs/demo/localai-studio-demo.mp4)

## Architecture

```
Browser ──▶ Vite (5173) ──proxy /api──▶ FastAPI (8077) ──▶ Ollama local (11434)
                                              │                    or
                                              │            remote Ollama (Tailscale)
                                              └──▶ SQLite (data/localai.db)
```

- The backend binds to **127.0.0.1 only** and is never exposed publicly.
- Each conversation targets a server (local or a trusted remote).
- Full details: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) · API: [`docs/API.md`](docs/API.md) · Model comparison: [`docs/COMPARISONS.md`](docs/COMPARISONS.md).

## Requirements

- **Python 3.11+** and [`uv`](https://docs.astral.sh/uv/) (or `venv` + `pip`).
- **Node.js 18+** and npm.
- **Ollama** running locally with at least one model installed.

```bash
ollama --version && ollama list
```

## Installation

```bash
# 1. Backend
cd backend
uv venv
uv pip install -e ".[dev]"
uv run uvicorn app.main:app --host 127.0.0.1 --port 8077

# 2. Frontend (second terminal)
cd frontend
npm install
npm run dev
```

Open <http://127.0.0.1:5173>.

### Docker

```bash
docker compose up --build     # UI http://127.0.0.1:8080
```

GPU and remote-Ollama notes: [`docs/DOCKER.md`](docs/DOCKER.md).

## Usage

1. Pick a server (Local or a trusted remote) and a model in the top bar.
2. Write a message and press **Enter**. Watch the answer stream in.
3. Tune parameters or load a system prompt in the right panel.
4. Use **Compare** to run one prompt across several models sequentially.
5. Export a conversation as Markdown or JSON; switch theme/language in the top bar.

### Remote Ollama over Tailscale (no public exposure)

```bash
export LOCALAI_OLLAMA_REMOTE_URLS='["http://desktop.tailnet-name.ts.net:11434"]'
```

The endpoint then appears in the studio's server selector. Only add hosts you
trust and that are reachable solely over your private network.

## Tests

```bash
# Backend: unit + integration (fully offline, Ollama is faked)
cd backend && uv run pytest -q          # 31 tests
uv run ruff check app tests

# Frontend: type-check + build
cd frontend && npm run build

# End-to-end (uses system Chromium, no browser download)
cd frontend && npx playwright test      # 5 tests
```

## Configuration

Backend settings use the `LOCALAI_` env prefix (see `backend/app/config.py`).
Copy `backend/.env.example` to `backend/.env` to override defaults.

## License

MIT — see [`LICENSE`](LICENSE). Dependency and model licenses are respected;
this project ships no model weights and downloads none automatically.

---

Versión en español: [`README.es.md`](README.es.md).
