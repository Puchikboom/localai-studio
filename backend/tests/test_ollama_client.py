"""Unit tests for the Ollama client using a mocked transport."""

from __future__ import annotations

import httpx
import pytest

from app.config import Settings
from app.ollama_client import OllamaClient, OllamaError


@pytest.fixture
def settings() -> Settings:
    return Settings(ollama_url="http://test.local")


def _patch_transport(client: OllamaClient, monkeypatch, transport: httpx.MockTransport) -> None:
    def factory(timeout: float) -> httpx.AsyncClient:
        return httpx.AsyncClient(base_url="http://test.local", transport=transport)

    monkeypatch.setattr(client, "_client", factory)


async def _collect(client: OllamaClient, **kwargs) -> list:
    return [c async for c in client.chat_stream("m", [{"role": "user", "content": "hi"}], **kwargs)]


async def test_chat_stream_parses_ndjson(settings, monkeypatch):
    body = (
        '{"message":{"role":"assistant","content":"Ho"},"done":false}\n'
        '{"message":{"role":"assistant","content":"la"},"done":false}\n'
        '{"message":{"role":"assistant","content":""},"done":true,'
        '"eval_count":2,"eval_duration":1000000000,"total_duration":2000000000}\n'
    )

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/api/chat"
        return httpx.Response(200, text=body)

    client = OllamaClient(settings)
    _patch_transport(client, monkeypatch, httpx.MockTransport(handler))

    chunks = await _collect(client)
    assert "".join(c.content for c in chunks) == "Hola"
    assert chunks[-1].done is True
    assert chunks[-1].eval_count == 2


async def test_chat_stream_raises_on_error_field(settings, monkeypatch):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text='{"error":"model not found"}\n')

    client = OllamaClient(settings)
    _patch_transport(client, monkeypatch, httpx.MockTransport(handler))

    with pytest.raises(OllamaError):
        await _collect(client)


async def test_is_reachable_false_on_connection_error(settings, monkeypatch):
    client = OllamaClient(settings)

    class FakeCtx:
        async def __aenter__(self):
            raise httpx.ConnectError("refused")

        async def __aexit__(self, *a):
            return False

    monkeypatch.setattr(client, "_client", lambda timeout: FakeCtx())
    assert await client.is_reachable() is False


async def test_think_flag_is_forwarded(settings, monkeypatch):
    captured: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        import json as _json

        captured.update(_json.loads(request.content))
        return httpx.Response(200, text='{"message":{"content":"ok"},"done":true}\n')

    client = OllamaClient(settings)
    _patch_transport(client, monkeypatch, httpx.MockTransport(handler))
    await _collect(client, think=False)
    assert captured.get("think") is False


async def test_thinking_field_is_parsed(settings, monkeypatch):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            text='{"message":{"content":"","thinking":"paso 1"},"done":false}\n'
            '{"message":{"content":"listo"},"done":true}\n',
        )

    client = OllamaClient(settings)
    _patch_transport(client, monkeypatch, httpx.MockTransport(handler))
    chunks = await _collect(client)
    assert chunks[0].thinking == "paso 1"
    assert chunks[-1].content == "listo"
