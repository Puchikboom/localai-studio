# LocalAI Studio

A local, privacy-first chat studio for LLMs running on [Ollama](https://ollama.com).
Talk to your models, tune generation parameters, keep persistent history in SQLite,
and measure latency and throughput — **all on your own machine, with no cloud calls**.

> Independent project by **Daniela Frías** — Software & AI Engineering Lab.
> See [`../../ROADMAP.md`](../../ROADMAP.md) and [`../../HARDWARE.md`](../../HARDWARE.md).

![LocalAI Studio chat](docs/screenshot-chat.png)

## Features

- **Model discovery** — lists every model installed in Ollama.
- **Streaming chat** — token-by-token answers over Server-Sent Events.
- **Reasoning models** — captures the model's separate *thinking* channel and can
  disable it (`think: false`) for fast direct answers.
- **Persistent history** — conversations and messages stored in SQLite.
- **Generation controls** — temperature, top-p, top-k, repeat penalty, context size, seed.
- **System prompt library** — reusable prompts, saved and selectable.
- **Metrics** — latency, token count and tokens/second per reply.
- **Export** — download a conversation as JSON or Markdown.
- **Error handling & cancellation** — stop a generation mid-stream; partial output is kept.
- **Hardware-aware** — detects the GPU at runtime and recommends models that fit VRAM.

## Architecture

```
┌────────────────────────┐        /api (proxy, same origin)        ┌────────────────────────┐
│  Frontend              │ ──────────────────────────────────────▶ │  Backend               │
│  React + TypeScript    │        SSE stream (text/event-stream)   │  FastAPI (Python)      │
│  Vite dev server :5173 │ ◀────────────────────────────────────── │  :8077 (127.0.0.1)     │
└────────────────────────┘                                         └───────────┬────────────┘
                                                                               │ HTTP
                                                                               ▼
                                                                   ┌────────────────────────┐
                                                                   │  Ollama daemon         │
                                                                   │  127.0.0.1:11434       │
                                                                   └────────────────────────┘
                                                                               │
                                                                   ┌────────────────────────┐
                                                                   │  SQLite (localai.db)   │
                                                                   └────────────────────────┘
```

- The backend binds to **127.0.0.1 only** and is never exposed publicly.
- The frontend talks to the backend through the Vite proxy, so the browser uses one origin.
- Ollama stays on its default localhost port.

Full details: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

## Requirements

- **Python 3.11+** and [`uv`](https://docs.astral.sh/uv/) (or plain `venv` + `pip`).
- **Node.js 18+** and npm.
- **Ollama** running locally with at least one model installed.

Check your setup:

```bash
ollama --version
ollama list
```

## Installation

```bash
# 1. Backend
cd backend
uv venv
uv pip install -e ".[dev]"
uv run uvicorn app.main:app --host 127.0.0.1 --port 8077

# 2. Frontend (in a second terminal)
cd frontend
npm install
npm run dev
```

Open <http://127.0.0.1:5173>.

## Usage

1. Pick a model in the top bar.
2. Write a message and press **Enter**.
3. Watch the answer stream in. The footer shows latency, tokens and tokens/second.
4. Use the right panel to tune parameters or load a system prompt.
5. Export the conversation as Markdown or JSON.

### API (local)

| Method | Path | Description |
|---|---|---|
| GET | `/api/health` | Service and Ollama status |
| GET | `/api/hardware` | GPU/VRAM/CPU detection + recommendations |
| GET | `/api/models` | Installed Ollama models |
| GET/POST | `/api/chats` | List / create conversations |
| GET/PATCH/DELETE | `/api/chats/{id}` | Read / update / delete |
| POST | `/api/chats/{id}/messages` | Send a turn (SSE stream) |
| GET | `/api/chats/{id}/export?format=json\|md` | Export |
| GET/POST/DELETE | `/api/prompts` | System prompt library |

Interactive docs at <http://127.0.0.1:8077/docs>.

## Tests

```bash
cd backend
uv run pytest -q      # 22 tests, fully offline (Ollama is faked)
uv run ruff check app tests
```

```bash
cd frontend
npm run build         # type-check + production build
```

## Configuration

Backend settings use the `LOCALAI_` env prefix (see `backend/app/config.py`).
Copy `backend/.env.example` to `backend/.env` to override defaults.

## Hardware note

The studio adapts to the GPU present at runtime. On a **4 GB** GPU it recommends
Q4 models up to ~3B; on a **12 GB** GPU, 7B–13B models fit comfortably.
See [`../../HARDWARE.md`](../../HARDWARE.md) for the audited reference machine.

## License

MIT — see [`LICENSE`](LICENSE).

---

Versión en español: [`README.es.md`](README.es.md).
