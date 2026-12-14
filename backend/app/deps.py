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


def get_conversations() -> ConversationRepository:
    return ConversationRepository(get_db())


def get_prompts() -> SystemPromptRepository:
    return SystemPromptRepository(get_db())


__all__ = [
    "Settings",
    "get_settings",
    "get_db",
    "get_ollama",
    "get_conversations",
    "get_prompts",
]
