"""SQLite persistence layer.

Uses the standard library ``sqlite3`` (no ORM) to keep the dependency
footprint small and the SQL explicit. A single connection-per-call model is
used with a short busy timeout, which is safe for the low concurrency of a
local single-user studio.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS conversations (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    title         TEXT NOT NULL,
    model         TEXT NOT NULL,
    server_url    TEXT NOT NULL DEFAULT '',
    system_prompt TEXT NOT NULL DEFAULT '',
    params_json   TEXT NOT NULL DEFAULT '{}',
    created_at    TEXT NOT NULL,
    updated_at    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS messages (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id INTEGER NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    role            TEXT NOT NULL CHECK (role IN ('system','user','assistant')),
    content         TEXT NOT NULL,
    thinking        TEXT,
    model           TEXT,
    latency_ms      REAL,
    tokens          INTEGER,
    tokens_per_sec  REAL,
    created_at      TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_messages_conversation
    ON messages(conversation_id, id);

CREATE TABLE IF NOT EXISTS system_prompts (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT NOT NULL UNIQUE,
    content    TEXT NOT NULL,
    created_at TEXT NOT NULL
);
"""


def utcnow() -> str:
    return datetime.now(UTC).isoformat()


def _migrate(conn: sqlite3.Connection) -> None:
    """Add columns introduced after the first release, idempotently."""
    msg_cols = {row["name"] for row in conn.execute("PRAGMA table_info(messages)")}
    if "thinking" not in msg_cols:
        conn.execute("ALTER TABLE messages ADD COLUMN thinking TEXT")
    conv_cols = {row["name"] for row in conn.execute("PRAGMA table_info(conversations)")}
    if "server_url" not in conv_cols:
        conn.execute("ALTER TABLE conversations ADD COLUMN server_url TEXT NOT NULL DEFAULT ''")


class Database:
    def __init__(self, path: Path) -> None:
        self.path = path

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.path, timeout=10.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def init_schema(self) -> None:
        with self.connect() as conn:
            conn.executescript(SCHEMA)
            _migrate(conn)
            # Seed a couple of starter system prompts once.
            count = conn.execute("SELECT COUNT(*) AS n FROM system_prompts").fetchone()["n"]
            if count == 0:
                now = utcnow()
                conn.executemany(
                    "INSERT INTO system_prompts (name, content, created_at) VALUES (?, ?, ?)",
                    [
                        ("Default assistant", "You are a helpful, precise assistant.", now),
                        (
                            "Senior engineer",
                            "You are a senior software engineer. Answer with precise, "
                            "production-ready code and explain trade-offs briefly.",
                            now,
                        ),
                        (
                            "Español",
                            "Eres un asistente útil. Responde siempre en español, de forma "
                            "clara y concisa.",
                            now,
                        ),
                    ],
                )
