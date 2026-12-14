"""Application configuration.

All values can be overridden with environment variables prefixed with
``LOCALAI_`` (e.g. ``LOCALAI_OLLAMA_URL``). The API binds to localhost by
default and is never exposed publicly.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# Repository root: backend/app/config.py -> backend/
BACKEND_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = BACKEND_DIR / "data" / "localai.db"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="LOCALAI_", env_file=".env", extra="ignore")

    # Server
    host: str = "127.0.0.1"  # local only — never bind to 0.0.0.0 without explicit approval
    port: int = 8077
    debug: bool = False

    # CORS: the Vite dev server origins only
    allowed_origins: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]

    # Ollama
    ollama_url: str = "http://127.0.0.1:11434"
    # Trusted remote Ollama endpoints (e.g. over a private Tailscale network).
    # Never expose Ollama publicly; only reachable hosts belong here.
    ollama_remote_urls: list[str] = []
    ollama_timeout: float = 300.0  # seconds for a full generation
    ollama_connect_timeout: float = 5.0

    # Persistence
    db_path: Path = DEFAULT_DB_PATH

    # Generation defaults
    default_temperature: float = 0.7
    default_top_p: float = 0.9
    default_top_k: int = 40
    default_num_ctx: int = 4096
    default_system_prompt: str = "You are a helpful, precise assistant."

    # Safety limits
    max_message_chars: int = 20_000
    max_context_messages: int = 40

    def servers(self) -> list[dict[str, str]]:
        """All configured Ollama endpoints: the local daemon plus trusted remotes."""
        result = [{"name": "Local", "url": self.ollama_url.rstrip("/"), "kind": "local"}]
        for i, url in enumerate(self.ollama_remote_urls, start=1):
            result.append(
                {"name": f"Remote {i}", "url": url.rstrip("/"), "kind": "remote"}
            )
        return result


@lru_cache
def get_settings() -> Settings:
    return Settings()
