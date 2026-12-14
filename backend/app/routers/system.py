"""System endpoints: health, hardware and installed-model discovery."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from .. import __version__
from ..config import Settings
from ..deps import get_ollama, get_settings
from ..hardware import detect_hardware
from ..ollama_client import OllamaClient, OllamaError
from ..schemas import HardwareInfo, HealthOut, ModelInfo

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
    report = detect_hardware()
    return HardwareInfo(
        gpu_name=report.gpu_name,
        vram_total_mb=report.vram_total_mb,
        vram_free_mb=report.vram_free_mb,
        cuda_version=report.cuda_version,
        driver_version=report.driver_version,
        compute_capability=report.compute_capability,
        cpu=report.cpu,
        ram_total_mb=report.ram_total_mb,
        ram_available_mb=report.ram_available_mb,
        recommendations=report.recommendations,
    )


@router.get("/models", response_model=list[ModelInfo])
async def list_models(
    ollama: OllamaClient = Depends(get_ollama),
) -> list[ModelInfo]:
    try:
        raw = await ollama.list_models()
    except OllamaError:
        return []
    vram = detect_hardware().vram_total_mb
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
            )
        )
    return models
