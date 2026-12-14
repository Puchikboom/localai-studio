"""Pydantic schemas: request/response contracts and validation."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

Role = Literal["system", "user", "assistant"]


class GenerationParams(BaseModel):
    """Sampling / generation parameters forwarded to Ollama."""

    temperature: float = Field(0.7, ge=0.0, le=2.0)
    top_p: float = Field(0.9, ge=0.0, le=1.0)
    top_k: int = Field(40, ge=0, le=1000)
    num_ctx: int = Field(4096, ge=128, le=131072)
    repeat_penalty: float = Field(1.1, ge=0.0, le=4.0)
    seed: int | None = Field(None, ge=0)
    think: bool | None = Field(
        None, description="Enable/disable model reasoning. None = model default."
    )

    def to_ollama_options(self) -> dict:
        opts = {
            "temperature": self.temperature,
            "top_p": self.top_p,
            "top_k": self.top_k,
            "num_ctx": self.num_ctx,
            "repeat_penalty": self.repeat_penalty,
        }
        if self.seed is not None:
            opts["seed"] = self.seed
        return opts


class MessageOut(BaseModel):
    id: int
    role: Role
    content: str
    thinking: str | None = None
    model: str | None = None
    latency_ms: float | None = None
    tokens: int | None = None
    tokens_per_sec: float | None = None
    created_at: datetime


class ConversationCreate(BaseModel):
    title: str | None = Field(None, max_length=200)
    model: str = Field(..., min_length=1, max_length=200)
    system_prompt: str = Field("", max_length=8000)
    params: GenerationParams = Field(default_factory=GenerationParams)


class ConversationUpdate(BaseModel):
    title: str | None = Field(None, max_length=200)
    model: str | None = Field(None, min_length=1, max_length=200)
    system_prompt: str | None = Field(None, max_length=8000)
    params: GenerationParams | None = None


class ConversationSummary(BaseModel):
    id: int
    title: str
    model: str
    system_prompt: str
    params: GenerationParams
    created_at: datetime
    updated_at: datetime
    message_count: int


class ConversationDetail(ConversationSummary):
    messages: list[MessageOut]


class ChatRequest(BaseModel):
    """Body for sending a user turn and streaming the assistant reply."""

    content: str = Field(..., min_length=1, max_length=20000)
    params: GenerationParams | None = None  # per-message override

    @field_validator("content")
    @classmethod
    def not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("content must not be blank")
        return v


class SystemPromptIn(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    content: str = Field(..., min_length=1, max_length=8000)


class SystemPromptOut(BaseModel):
    id: int
    name: str
    content: str
    created_at: datetime


class ModelInfo(BaseModel):
    name: str
    size: int
    family: str | None = None
    parameter_size: str | None = None
    quantization: str | None = None
    modified_at: str | None = None
    fits_vram: bool | None = None


class HardwareInfo(BaseModel):
    gpu_name: str | None = None
    vram_total_mb: int | None = None
    vram_free_mb: int | None = None
    cuda_version: str | None = None
    driver_version: str | None = None
    compute_capability: str | None = None
    cpu: str | None = None
    ram_total_mb: int | None = None
    ram_available_mb: int | None = None
    recommendations: list[str] = []


class HealthOut(BaseModel):
    status: Literal["ok", "degraded"]
    version: str
    ollama_reachable: bool
    ollama_url: str
    models_count: int
