"""Multi-model comparison endpoint.

Runs one prompt against several models **sequentially**, unloading each model
before the next so it works on low-VRAM machines. Results stream as SSE events
tagged with the model name.
"""

from __future__ import annotations

import asyncio
import json
import time
from collections.abc import AsyncIterator

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from ..deps import ollama_for
from ..ollama_client import OllamaError
from ..schemas import CompareRequest

router = APIRouter(tags=["compare"])


def _sse(data: dict) -> str:
    return f"data: {json.dumps(data, ensure_ascii=False)}\n\n"


@router.post("/compare")
async def compare(payload: CompareRequest):
    messages: list[dict] = []
    if payload.system_prompt:
        messages.append({"role": "system", "content": payload.system_prompt})
    messages.append({"role": "user", "content": payload.content})
    options = payload.params.to_ollama_options()

    async def event_stream() -> AsyncIterator[str]:
        ollama = ollama_for(None)
        previous: str | None = None
        for model in payload.models:
            if payload.unload_between and previous:
                await ollama.unload(previous)
            previous = model

            yield _sse({"type": "model_start", "model": model})
            started = time.perf_counter()
            collected: list[str] = []
            metrics: dict = {}
            try:
                async for chunk in ollama.chat_stream(
                    model,
                    messages,
                    options,
                    think=payload.params.think,
                    keep_alive="2m",
                ):
                    if chunk.thinking:
                        yield _sse({"type": "thinking", "model": model, "content": chunk.thinking})
                    if chunk.content:
                        collected.append(chunk.content)
                        yield _sse({"type": "token", "model": model, "content": chunk.content})
                    if chunk.done:
                        tokens = chunk.eval_count
                        tps = None
                        if tokens and chunk.eval_duration_ns:
                            tps = round(tokens / (chunk.eval_duration_ns / 1e9), 2)
                        metrics = {
                            "latency_ms": round((time.perf_counter() - started) * 1000, 1),
                            "tokens": tokens,
                            "tokens_per_sec": tps,
                            "total_duration_ms": round((chunk.total_duration_ns or 0) / 1e6, 1)
                            or None,
                        }
            except OllamaError as exc:
                yield _sse({"type": "error", "model": model, "detail": str(exc)})
            except asyncio.CancelledError:
                raise
            yield _sse(
                {
                    "type": "model_done",
                    "model": model,
                    "content": "".join(collected),
                    "metrics": metrics,
                }
            )
        if payload.unload_between and previous:
            await ollama.unload(previous)
        yield _sse({"type": "all_done"})

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
