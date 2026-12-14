"""FastAPI application entry point."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import __version__
from .config import get_settings
from .deps import get_db
from .routers import chats, compare, prompts, system


@asynccontextmanager
async def lifespan(app: FastAPI):
    get_db().init_schema()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="LocalAI Studio API",
        version=__version__,
        description="Local LLM chat studio powered by Ollama. Local-only.",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(system.router, prefix="/api")
    app.include_router(chats.router, prefix="/api")
    app.include_router(prompts.router, prefix="/api")
    app.include_router(compare.router, prefix="/api")
    return app


app = create_app()
