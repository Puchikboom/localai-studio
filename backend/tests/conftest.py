"""Shared pytest fixtures.

Tests run fully offline: a fake Ollama client is injected, so no daemon or
model is required.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import deps
from app.config import get_settings
from app.main import create_app
from app.ollama_client import OllamaError, StreamChunk


class FakeOllama:
    """Deterministic stand-in for :class:`OllamaClient`."""

    def __init__(
        self,
        models: list[dict] | None = None,
        reachable: bool = True,
        tokens=None,
        thinking=None,
    ):
        self._models = models if models is not None else [self._default_model()]
        self._reachable = reachable
        self._tokens = tokens if tokens is not None else ["Hola", ", ", "mundo", "."]
        self._thinking = thinking or []

    @staticmethod
    def _default_model() -> dict:
        return {
            "name": "fake:3b-q4_K_M",
            "size": 2_000_000_000,
            "details": {
                "family": "llama",
                "parameter_size": "3B",
                "quantization_level": "Q4_K_M",
            },
            "modified_at": "2026-01-01T00:00:00Z",
        }

    async def is_reachable(self) -> bool:
        return self._reachable

    async def list_models(self) -> list[dict]:
        return self._models

    async def chat_stream(self, model, messages, options=None, *, think=None, keep_alive="5m"):
        for tok in self._thinking:
            yield StreamChunk(thinking=tok, done=False)
        for tok in self._tokens:
            yield StreamChunk(content=tok, done=False)
        yield StreamChunk(
            content="",
            done=True,
            total_duration_ns=1_000_000_000,
            eval_count=len(self._tokens),
            eval_duration_ns=500_000_000,
            prompt_eval_count=7,
        )


class FailingOllama(FakeOllama):
    async def chat_stream(self, model, messages, options=None, *, think=None, keep_alive="5m"):
        raise OllamaError("modelo no disponible")
        yield  # pragma: no cover  (makes this an async generator)


@pytest.fixture
def app_env(tmp_path, monkeypatch):
    db_path = tmp_path / "test.db"
    monkeypatch.setenv("LOCALAI_DB_PATH", str(db_path))
    get_settings.cache_clear()
    deps.get_db.cache_clear()
    deps.get_ollama.cache_clear()
    yield
    get_settings.cache_clear()
    deps.get_db.cache_clear()
    deps.get_ollama.cache_clear()


@pytest.fixture
def client(app_env):
    app = create_app()
    app.dependency_overrides[deps.get_ollama] = lambda: FakeOllama()
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
