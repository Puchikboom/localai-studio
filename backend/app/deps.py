"""Shared FastAPI dependencies."""

from __future__ import annotations

from functools import lru_cache

from .config import Settings, get_settings
from .db import Database
from .ollama_client import OllamaClient
from .repository import ConversationRepository, SystemPromptRepository


@lru_cache
def get_db() -> Database:
    db = Database(get_settings().db_path)
    db.init_schema()
    return db


@lru_cache
def get_ollama() -> OllamaClient:
    return OllamaClient(get_settings())


def ollama_for(server_url: str | None) -> OllamaClient:
    """Return a client for the given server URL (falls back to the local daemon)."""
    settings = get_settings()
    if not server_url or server_url.rstrip("/") == settings.ollama_url.rstrip("/"):
        return get_ollama()
    return OllamaClient(settings, base_url=server_url)


def get_conversations() -> ConversationRepository:
    return ConversationRepository(get_db())


def get_prompts() -> SystemPromptRepository:
    return SystemPromptRepository(get_db())


__all__ = [
    "Settings",
    "get_settings",
    "get_db",
    "get_ollama",
    "ollama_for",
    "get_conversations",
    "get_prompts",
]
