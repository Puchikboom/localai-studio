"""Thin async client for the Ollama HTTP API.

Only the endpoints LocalAI Studio needs are implemented. All calls go to the
local Ollama daemon (``http://127.0.0.1:11434`` by default) and never leave the
machine.
"""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from dataclasses import dataclass

import httpx

from .config import Settings


class OllamaError(RuntimeError):
    """Raised when Ollama cannot be reached or returns an error."""


@dataclass
class StreamChunk:
    """A single parsed chunk from Ollama's NDJSON chat stream."""

    content: str = ""
    thinking: str = ""
    done: bool = False
    # final-message metrics (only present when done is True)
    total_duration_ns: int | None = None
    eval_count: int | None = None
    eval_duration_ns: int | None = None
    prompt_eval_count: int | None = None


class OllamaClient:
    def __init__(self, settings: Settings, base_url: str | None = None) -> None:
        self.settings = settings
        self.base_url = (base_url or settings.ollama_url).rstrip("/")

    def _client(self, timeout: float) -> httpx.AsyncClient:
        return httpx.AsyncClient(
            base_url=self.base_url,
            timeout=httpx.Timeout(timeout, connect=self.settings.ollama_connect_timeout),
        )

    async def is_reachable(self) -> bool:
        try:
            async with self._client(3.0) as client:
                resp = await client.get("/api/tags")
                return resp.status_code == 200
        except httpx.HTTPError:
            return False

    async def version(self) -> str | None:
        try:
            async with self._client(3.0) as client:
                resp = await client.get("/api/version")
                if resp.status_code == 200:
                    return resp.json().get("version")
        except httpx.HTTPError:
            return None
        return None

    async def list_models(self) -> list[dict]:
        try:
            async with self._client(10.0) as client:
                resp = await client.get("/api/tags")
                resp.raise_for_status()
                return resp.json().get("models", [])
        except httpx.HTTPError as exc:  # pragma: no cover - network dependent
            raise OllamaError(f"No se pudo consultar Ollama: {exc}") from exc

    async def running_models(self) -> list[dict]:
        """Models currently loaded in memory (GET /api/ps)."""
        try:
            async with self._client(5.0) as client:
                resp = await client.get("/api/ps")
                resp.raise_for_status()
                return resp.json().get("models", [])
        except httpx.HTTPError:
            return []

    async def chat_stream(
        self,
        model: str,
        messages: list[dict],
        options: dict | None = None,
        *,
        think: bool | None = None,
        keep_alive: str = "5m",
    ) -> AsyncIterator[StreamChunk]:
        """Yield chunks of an assistant reply as they are generated."""
        payload = {
            "model": model,
            "messages": messages,
            "stream": True,
            "options": options or {},
            "keep_alive": keep_alive,
        }
        if think is not None:
            payload["think"] = think
        try:
            async with self._client(self.settings.ollama_timeout) as client:
                async with client.stream("POST", "/api/chat", json=payload) as resp:
                    if resp.status_code >= 400:
                        body = await resp.aread()
                        detail = body.decode(errors="replace")[:500]
                        raise OllamaError(f"Ollama respondió {resp.status_code}: {detail}")
                    async for line in resp.aiter_lines():
                        line = line.strip()
                        if not line:
                            continue
                        try:
                            data = json.loads(line)
                        except json.JSONDecodeError:
                            continue
                        if "error" in data:
                            raise OllamaError(str(data["error"]))
                        msg = data.get("message") or {}
                        yield StreamChunk(
                            content=msg.get("content", ""),
                            thinking=msg.get("thinking", "") or "",
                            done=bool(data.get("done", False)),
                            total_duration_ns=data.get("total_duration"),
                            eval_count=data.get("eval_count"),
                            eval_duration_ns=data.get("eval_duration"),
                            prompt_eval_count=data.get("prompt_eval_count"),
                        )
        except httpx.HTTPError as exc:
            raise OllamaError(f"Error de conexión con Ollama: {exc}") from exc

    async def unload(self, model: str) -> None:
        """Ask Ollama to unload a model from memory (keep_alive=0)."""
        try:
            async with self._client(10.0) as client:
                await client.post(
                    "/api/generate",
                    json={"model": model, "keep_alive": 0, "prompt": ""},
                )
        except httpx.HTTPError:
            pass
