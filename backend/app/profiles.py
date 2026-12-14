"""VRAM/RAM performance profiles.

A profile describes what kinds of models a machine can run comfortably. The
studio picks a profile from the *detected* VRAM at runtime, so the same build
behaves correctly on a 4 GB laptop and a 12 GB desktop.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Profile:
    key: str
    label: str
    vram_min_mb: int  # inclusive lower bound
    vram_max_mb: int | None  # exclusive upper bound, None = open
    max_params_b: float  # largest parameter count comfortable at Q4
    quantizations: list[str]
    offload_modes: list[str]
    notes: list[str] = field(default_factory=list)


# Ordered from smallest to largest. Bounds are inclusive-exclusive in MiB.
PROFILES: list[Profile] = [
    Profile(
        key="cpu",
        label="CPU only",
        vram_min_mb=0,
        vram_max_mb=1,
        max_params_b=3.0,
        quantizations=["Q4_K_M", "Q4_0"],
        offload_modes=["cpu"],
        notes=["Sin GPU utilizable: la inferencia corre en CPU (más lenta)."],
    ),
    Profile(
        key="vram-4",
        label="4 GB VRAM",
        vram_min_mb=1,
        vram_max_mb=6144,
        max_params_b=3.0,
        quantizations=["Q4_K_M", "Q4_0", "Q4_K_S"],
        offload_modes=["full-gpu", "partial", "cpu"],
        notes=[
            "Modelos hasta ~3B en Q4 caben completos en GPU.",
            "Un 7B en Q4 (~4.5 GB) requiere offload parcial (más lento).",
        ],
    ),
    Profile(
        key="vram-8",
        label="8 GB VRAM",
        vram_min_mb=6144,
        vram_max_mb=10240,
        max_params_b=7.0,
        quantizations=["Q4_K_M", "Q5_K_M", "Q4_0"],
        offload_modes=["full-gpu", "partial", "cpu"],
        notes=["Modelos 7B en Q4/Q5 caben con contexto moderado."],
    ),
    Profile(
        key="vram-12",
        label="12 GB VRAM",
        vram_min_mb=10240,
        vram_max_mb=14336,
        max_params_b=13.0,
        quantizations=["Q4_K_M", "Q5_K_M", "Q6_K", "Q8_0"],
        offload_modes=["full-gpu", "partial", "cpu"],
        notes=["Modelos 7B–13B en Q4/Q5/Q6 con contexto amplio."],
    ),
    Profile(
        key="vram-16",
        label="16 GB VRAM",
        vram_min_mb=14336,
        vram_max_mb=20480,
        max_params_b=13.0,
        quantizations=["Q5_K_M", "Q6_K", "Q8_0", "Q4_K_M"],
        offload_modes=["full-gpu", "partial", "cpu"],
        notes=["13B en Q6/Q8 o 7B en Q8 caben con contexto amplio."],
    ),
    Profile(
        key="vram-24",
        label="24 GB VRAM",
        vram_min_mb=20480,
        vram_max_mb=None,
        max_params_b=34.0,
        quantizations=["Q4_K_M", "Q5_K_M", "Q6_K", "Q8_0"],
        offload_modes=["full-gpu", "partial", "cpu"],
        notes=["Modelos hasta ~34B en Q4 o 13B–20B en Q5/Q6."],
    ),
]


def profile_for_vram(vram_mb: int | None) -> Profile:
    """Return the profile matching the detected VRAM.

    ``None`` means no usable GPU was detected -> CPU profile.
    """
    if vram_mb is None or vram_mb <= 0:
        return PROFILES[0]
    for profile in PROFILES[1:]:
        if profile.vram_max_mb is None or vram_mb < profile.vram_max_mb:
            return profile
    return PROFILES[-1]


def estimate_model_vram_mb(size_bytes: int, num_ctx: int = 4096) -> int:
    """Rough VRAM estimate for a model file plus its KV cache.

    Weights dominate; the KV cache adds a modest overhead that grows with
    context. This is intentionally approximate and used only for warnings.
    """
    weights_mb = size_bytes / (1024 * 1024)
    kv_overhead_mb = (num_ctx / 4096) * 300  # heuristic
    return int(weights_mb + kv_overhead_mb)
