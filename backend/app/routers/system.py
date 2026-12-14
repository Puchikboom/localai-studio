"""System endpoints: health, hardware, servers and installed-model discovery."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from .. import __version__
from ..config import Settings
from ..deps import get_ollama, get_settings, ollama_for
from ..hardware import detect_hardware, vram_warning
from ..ollama_client import OllamaClient, OllamaError
from ..schemas import HardwareInfo, HealthOut, ModelInfo, ServerInfo

router = APIRouter(tags=["system"])


@router.get("/health", response_model=HealthOut)
async def health(
    settings: Settings = Depends(get_settings),
    ollama: OllamaClient = Depends(get_ollama),
) -> HealthOut:
    reachable = await ollama.is_reachable()
    count = 0
    if reachable:
        try:
            count = len(await ollama.list_models())
        except OllamaError:
            reachable = False
    return HealthOut(
        status="ok" if reachable else "degraded",
        version=__version__,
        ollama_reachable=reachable,
        ollama_url=settings.ollama_url,
        models_count=count,
    )


@router.get("/hardware", response_model=HardwareInfo)
async def hardware() -> HardwareInfo:
    r = detect_hardware()
    return HardwareInfo(
        gpu_name=r.gpu_name,
        vram_total_mb=r.vram_total_mb,
        vram_free_mb=r.vram_free_mb,
        cuda_version=r.cuda_version,
        driver_version=r.driver_version,
        compute_capability=r.compute_capability,
        gpu_count=r.gpu_count,
        cpu=r.cpu,
        cpu_cores=r.cpu_cores,
        ram_total_mb=r.ram_total_mb,
        ram_available_mb=r.ram_available_mb,
        profile=r.profile,
        profile_label=r.profile_label,
        max_params_b=r.max_params_b,
        quantizations=r.quantizations,
        offload_modes=r.offload_modes,
        suggested_models=r.suggested_models,
        recommendations=r.recommendations,
        warnings=r.warnings,
    )


@router.get("/servers", response_model=list[ServerInfo])
async def servers(settings: Settings = Depends(get_settings)) -> list[ServerInfo]:
    result: list[ServerInfo] = []
    for entry in settings.servers():
        client = ollama_for(entry["url"])
        reachable = await client.is_reachable()
        version = await client.version() if reachable else None
        count = 0
        if reachable:
            try:
                count = len(await client.list_models())
            except OllamaError:
                count = 0
        result.append(
            ServerInfo(
                name=entry["name"],
                url=entry["url"],
                kind=entry["kind"],
                reachable=reachable,
                version=version,
                models_count=count,
            )
        )
    return result


@router.get("/models", response_model=list[ModelInfo])
async def list_models(
    server: str | None = Query(None, description="Ollama base URL; omit for local"),
    num_ctx: int = Query(4096, ge=128, le=131072),
) -> list[ModelInfo]:
    client = ollama_for(server)
    try:
        raw = await client.list_models()
    except OllamaError:
        return []
    hw = detect_hardware()
    vram = hw.vram_total_mb
    models: list[ModelInfo] = []
    for m in raw:
        details = m.get("details") or {}
        size = int(m.get("size", 0))
        fits = None if vram is None else size <= vram * 1024 * 1024 * 0.95
        models.append(
            ModelInfo(
                name=m.get("name") or m.get("model", "unknown"),
                size=size,
                family=details.get("family"),
                parameter_size=details.get("parameter_size"),
                quantization=details.get("quantization_level"),
                modified_at=m.get("modified_at"),
                fits_vram=fits,
                warning=vram_warning(size, vram, num_ctx),
            )
        )
    return models
