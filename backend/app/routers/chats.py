"""Conversation endpoints, including streaming chat over SSE."""

from __future__ import annotations

import asyncio
import json
import time
from collections.abc import AsyncIterator

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import PlainTextResponse, StreamingResponse

from ..config import Settings
from ..deps import get_conversations, get_settings, ollama_for
from ..ollama_client import OllamaError
from ..repository import ConversationRepository
from ..schemas import (
    ChatRequest,
    ConversationCreate,
    ConversationDetail,
    ConversationSummary,
    ConversationUpdate,
)

router = APIRouter(prefix="/chats", tags=["chats"])


def _default_title(content: str) -> str:
    title = content.strip().splitlines()[0][:60]
    return title or "Nueva conversación"


@router.get("", response_model=list[ConversationSummary])
def list_conversations(
    q: str | None = Query(None, max_length=200, description="Search title, model or content"),
    repo: ConversationRepository = Depends(get_conversations),
):
    return repo.list(query=q)


@router.post("", response_model=ConversationDetail, status_code=201)
def create_conversation(
    payload: ConversationCreate,
    repo: ConversationRepository = Depends(get_conversations),
):
    conv = repo.create(
        model=payload.model,
        title=payload.title or "Nueva conversación",
        system_prompt=payload.system_prompt,
        params=payload.params,
        server_url=payload.server_url,
    )
    return repo.get(conv["id"], with_messages=True)


@router.get("/{conv_id}", response_model=ConversationDetail)
def get_conversation(conv_id: int, repo: ConversationRepository = Depends(get_conversations)):
    conv = repo.get(conv_id, with_messages=True)
    if conv is None:
        raise HTTPException(status_code=404, detail="Conversación no encontrada")
    return conv


@router.patch("/{conv_id}", response_model=ConversationDetail)
def update_conversation(
    conv_id: int,
    payload: ConversationUpdate,
    repo: ConversationRepository = Depends(get_conversations),
):
    if repo.get(conv_id) is None:
        raise HTTPException(status_code=404, detail="Conversación no encontrada")
    updated = repo.update(
        conv_id,
        title=payload.title,
        model=payload.model,
        server_url=payload.server_url,
        system_prompt=payload.system_prompt,
        params=payload.params,
    )
    return repo.get(updated["id"], with_messages=True)


@router.delete("/{conv_id}", status_code=204)
def delete_conversation(conv_id: int, repo: ConversationRepository = Depends(get_conversations)):
    if not repo.delete(conv_id):
        raise HTTPException(status_code=404, detail="Conversación no encontrada")


@router.get("/{conv_id}/export")
def export_conversation(
    conv_id: int,
    format: str = "json",
    repo: ConversationRepository = Depends(get_conversations),
):
    conv = repo.get(conv_id, with_messages=True)
    if conv is None:
        raise HTTPException(status_code=404, detail="Conversación no encontrada")
    if format == "md":
        return PlainTextResponse(_to_markdown(conv), media_type="text/markdown; charset=utf-8")
    return conv


def _to_markdown(conv: dict) -> str:
    lines = [f"# {conv['title']}", "", f"- **Modelo:** `{conv['model']}`", ""]
    if conv.get("system_prompt"):
        lines += ["## System prompt", "", conv["system_prompt"], ""]
    for msg in conv.get("messages", []):
        role = {"user": "Usuario", "assistant": "Asistente", "system": "Sistema"}.get(
            msg["role"], msg["role"]
        )
        lines += [f"## {role}", ""]
        if msg.get("thinking"):
            lines += ["> **Razonamiento**", ""]
            lines += [f"> {ln}" for ln in msg["thinking"].splitlines() or [""]]
            lines += [""]
        lines += [msg["content"], ""]
    return "\n".join(lines)


@router.post("/{conv_id}/messages")
async def send_message(
    conv_id: int,
    payload: ChatRequest,
    repo: ConversationRepository = Depends(get_conversations),
    settings: Settings = Depends(get_settings),
):
    conv = repo.get(conv_id)
    if conv is None:
        raise HTTPException(status_code=404, detail="Conversación no encontrada")

    ollama = ollama_for(conv.get("server_url"))
    params = payload.params or conv["params"]
    repo.add_message(conv_id, "user", payload.content)
    repo.touch(conv_id)

    history = repo.history(conv_id, settings.max_context_messages)
    messages = []
    if conv["system_prompt"]:
        messages.append({"role": "system", "content": conv["system_prompt"]})
    messages += [{"role": m["role"], "content": m["content"]} for m in history]

    async def event_stream() -> AsyncIterator[str]:
        started = time.perf_counter()
        collected: list[str] = []
        thinking_parts: list[str] = []
        metrics: dict = {}
        error: str | None = None
        cancelled = False
        try:
            async for chunk in ollama.chat_stream(
                conv["model"],
                messages,
                params.to_ollama_options(),
                think=params.think,
                keep_alive=params.keep_alive or "5m",
            ):
                if chunk.thinking:
                    thinking_parts.append(chunk.thinking)
                    yield _sse({"type": "thinking", "content": chunk.thinking})
                if chunk.content:
                    collected.append(chunk.content)
                    yield _sse({"type": "token", "content": chunk.content})
                if chunk.done:
                    metrics = _metrics(chunk, started)
        except OllamaError as exc:
            error = str(exc)
        except asyncio.CancelledError:
            # Client disconnected: persist whatever was generated, then stop.
            cancelled = True
        finally:
            _persist(repo, conv_id, conv["model"], collected, thinking_parts, metrics)

        if error is not None:
            yield _sse({"type": "error", "detail": error})
        elif not cancelled:
            yield _sse({"type": "done", "metrics": metrics})

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


def _persist(
    repo: ConversationRepository,
    conv_id: int,
    model: str,
    collected: list[str],
    thinking_parts: list[str],
    metrics: dict,
) -> None:
    """Persist the assistant turn (including partial output) and bump the conversation."""
    text = "".join(collected)
    thinking = "".join(thinking_parts)
    if not text and not thinking:
        return
    repo.add_message(
        conv_id,
        "assistant",
        text,
        thinking=thinking or None,
        model=model,
        latency_ms=metrics.get("latency_ms"),
        tokens=metrics.get("tokens"),
        tokens_per_sec=metrics.get("tokens_per_sec"),
    )
    repo.touch(conv_id)


def _metrics(chunk, started: float) -> dict:
    latency_ms = round((time.perf_counter() - started) * 1000, 1)
    tokens = chunk.eval_count
    tps = None
    if tokens and chunk.eval_duration_ns:
        tps = round(tokens / (chunk.eval_duration_ns / 1e9), 2)
    return {
        "latency_ms": latency_ms,
        "tokens": tokens,
        "tokens_per_sec": tps,
        "total_duration_ms": round((chunk.total_duration_ns or 0) / 1e6, 1) or None,
        "prompt_tokens": chunk.prompt_eval_count,
    }


def _sse(data: dict) -> str:
    return f"data: {json.dumps(data, ensure_ascii=False)}\n\n"
