"""Data-access layer for conversations, messages and system prompts."""

from __future__ import annotations

import json
import sqlite3
from typing import Any

from .db import Database, utcnow
from .schemas import GenerationParams


def _row_to_conversation(row: sqlite3.Row, message_count: int = 0) -> dict[str, Any]:
    return {
        "id": row["id"],
        "title": row["title"],
        "model": row["model"],
        "server_url": row["server_url"] if "server_url" in row.keys() else "",
        "system_prompt": row["system_prompt"],
        "params": GenerationParams(**json.loads(row["params_json"])),
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
        "message_count": message_count,
    }


def _row_to_message(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "role": row["role"],
        "content": row["content"],
        "thinking": row["thinking"],
        "model": row["model"],
        "latency_ms": row["latency_ms"],
        "tokens": row["tokens"],
        "tokens_per_sec": row["tokens_per_sec"],
        "created_at": row["created_at"],
    }


class ConversationRepository:
    def __init__(self, db: Database) -> None:
        self.db = db

    # ---- conversations -------------------------------------------------
    def create(
        self,
        model: str,
        title: str,
        system_prompt: str,
        params: GenerationParams,
        server_url: str = "",
    ) -> dict[str, Any]:
        now = utcnow()
        with self.db.connect() as conn:
            cur = conn.execute(
                """INSERT INTO conversations
                   (title, model, server_url, system_prompt, params_json, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (title, model, server_url, system_prompt, params.model_dump_json(), now, now),
            )
            row = conn.execute(
                "SELECT * FROM conversations WHERE id = ?", (cur.lastrowid,)
            ).fetchone()
        return _row_to_conversation(row, 0)

    def list(self, query: str | None = None) -> list[dict[str, Any]]:
        like = f"%{query.strip()}%" if query and query.strip() else None
        with self.db.connect() as conn:
            if like:
                rows = conn.execute(
                    """SELECT c.*, COUNT(m.id) AS message_count
                       FROM conversations c
                       LEFT JOIN messages m ON m.conversation_id = c.id
                       WHERE c.title LIKE ? OR c.model LIKE ?
                          OR EXISTS (SELECT 1 FROM messages mm
                                     WHERE mm.conversation_id = c.id AND mm.content LIKE ?)
                       GROUP BY c.id
                       ORDER BY c.updated_at DESC""",
                    (like, like, like),
                ).fetchall()
            else:
                rows = conn.execute(
                    """SELECT c.*, COUNT(m.id) AS message_count
                       FROM conversations c
                       LEFT JOIN messages m ON m.conversation_id = c.id
                       GROUP BY c.id
                       ORDER BY c.updated_at DESC"""
                ).fetchall()
        return [_row_to_conversation(r, r["message_count"]) for r in rows]

    def get(self, conv_id: int, *, with_messages: bool = False) -> dict[str, Any] | None:
        with self.db.connect() as conn:
            row = conn.execute("SELECT * FROM conversations WHERE id = ?", (conv_id,)).fetchone()
            if row is None:
                return None
            count = conn.execute(
                "SELECT COUNT(*) AS n FROM messages WHERE conversation_id = ?", (conv_id,)
            ).fetchone()["n"]
            result = _row_to_conversation(row, count)
            if with_messages:
                msgs = conn.execute(
                    "SELECT * FROM messages WHERE conversation_id = ? ORDER BY id",
                    (conv_id,),
                ).fetchall()
                result["messages"] = [_row_to_message(m) for m in msgs]
        return result

    def update(self, conv_id: int, **fields: Any) -> dict[str, Any] | None:
        allowed = {"title", "model", "system_prompt", "server_url"}
        sets, values = [], []
        for key, value in fields.items():
            if value is None:
                continue
            if key == "params" and isinstance(value, GenerationParams):
                sets.append("params_json = ?")
                values.append(value.model_dump_json())
            elif key in allowed:
                sets.append(f"{key} = ?")
                values.append(value)
        if not sets:
            return self.get(conv_id)
        sets.append("updated_at = ?")
        values.append(utcnow())
        values.append(conv_id)
        with self.db.connect() as conn:
            conn.execute(f"UPDATE conversations SET {', '.join(sets)} WHERE id = ?", values)
        return self.get(conv_id)

    def touch(self, conv_id: int) -> None:
        with self.db.connect() as conn:
            conn.execute(
                "UPDATE conversations SET updated_at = ? WHERE id = ?", (utcnow(), conv_id)
            )

    def delete(self, conv_id: int) -> bool:
        with self.db.connect() as conn:
            cur = conn.execute("DELETE FROM conversations WHERE id = ?", (conv_id,))
        return cur.rowcount > 0

    # ---- messages ------------------------------------------------------
    def add_message(
        self,
        conv_id: int,
        role: str,
        content: str,
        *,
        thinking: str | None = None,
        model: str | None = None,
        latency_ms: float | None = None,
        tokens: int | None = None,
        tokens_per_sec: float | None = None,
    ) -> dict[str, Any]:
        now = utcnow()
        with self.db.connect() as conn:
            cur = conn.execute(
                """INSERT INTO messages
                   (conversation_id, role, content, thinking, model, latency_ms, tokens,
                    tokens_per_sec, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (conv_id, role, content, thinking, model, latency_ms, tokens, tokens_per_sec, now),
            )
            row = conn.execute("SELECT * FROM messages WHERE id = ?", (cur.lastrowid,)).fetchone()
        return _row_to_message(row)

    def history(self, conv_id: int, limit: int) -> list[dict[str, Any]]:
        """Return the last ``limit`` messages in chronological order."""
        with self.db.connect() as conn:
            rows = conn.execute(
                """SELECT * FROM (
                       SELECT * FROM messages WHERE conversation_id = ?
                       ORDER BY id DESC LIMIT ?
                   ) ORDER BY id ASC""",
                (conv_id, limit),
            ).fetchall()
        return [_row_to_message(r) for r in rows]


class SystemPromptRepository:
    def __init__(self, db: Database) -> None:
        self.db = db

    def list(self) -> list[dict[str, Any]]:
        with self.db.connect() as conn:
            rows = conn.execute("SELECT * FROM system_prompts ORDER BY id").fetchall()
        return [dict(r) for r in rows]

    def create(self, name: str, content: str) -> dict[str, Any]:
        with self.db.connect() as conn:
            cur = conn.execute(
                "INSERT INTO system_prompts (name, content, created_at) VALUES (?, ?, ?)",
                (name, content, utcnow()),
            )
            row = conn.execute(
                "SELECT * FROM system_prompts WHERE id = ?", (cur.lastrowid,)
            ).fetchone()
        return dict(row)

    def delete(self, prompt_id: int) -> bool:
        with self.db.connect() as conn:
            cur = conn.execute("DELETE FROM system_prompts WHERE id = ?", (prompt_id,))
        return cur.rowcount > 0
