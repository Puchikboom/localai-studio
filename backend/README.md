# LocalAI Studio — Backend

FastAPI service that talks to a local Ollama daemon and persists conversations
in SQLite. See the project root `README.md` / `README.es.md` for full docs.

```bash
uv venv && uv pip install -e ".[dev]"
uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8077
uv run pytest
```
