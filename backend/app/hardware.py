"""Runtime hardware detection and adaptive recommendations.

The studio adapts its model recommendations to the GPU actually present at
runtime, so the same code works on a 4 GB GTX 1650 or a 12 GB RTX 3060.
Detection is best-effort: if ``nvidia-smi`` is missing we degrade gracefully to
CPU-only.
"""

from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass, field

from .profiles import Profile, estimate_model_vram_mb, profile_for_vram

# Curated, well-known Ollama tags that fit each profile. Names only — the studio
# never downloads anything automatically.
SUGGESTED_MODELS: dict[str, list[str]] = {
    "cpu": ["qwen2.5:1.5b", "llama3.2:1b"],
    "vram-4": ["qwen2.5:3b", "llama3.2:3b", "gemma2:2b", "phi3:mini"],
    "vram-8": ["llama3.1:8b", "qwen2.5:7b", "mistral:7b", "gemma2:9b"],
    "vram-12": ["llama3.1:8b", "qwen2.5:14b", "gemma2:9b", "deepseek-r1:8b"],
    "vram-16": ["qwen2.5:14b", "llama3.1:8b", "codellama:13b"],
    "vram-24": ["qwen2.5:32b", "llama3.3:70b-q4_K_M", "mixtral:8x7b"],
}


@dataclass
class HardwareReport:
    gpu_name: str | None = None
    vram_total_mb: int | None = None
    vram_free_mb: int | None = None
    driver_version: str | None = None
    compute_capability: str | None = None
    cuda_version: str | None = None
    cpu: str | None = None
    cpu_cores: int | None = None
    ram_total_mb: int | None = None
    ram_available_mb: int | None = None
    gpu_count: int = 0
    profile: str = "cpu"
    profile_label: str = "CPU only"
    max_params_b: float = 3.0
    quantizations: list[str] = field(default_factory=list)
    offload_modes: list[str] = field(default_factory=list)
    suggested_models: list[str] = field(default_factory=list)
    recommendations: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def _run(cmd: list[str]) -> str | None:
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=10, check=False)
    except (OSError, subprocess.SubprocessError):
        return None
    return out.stdout.strip() if out.returncode == 0 else None


def _to_int(value: str) -> int | None:
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return None


def _detect_gpu(report: HardwareReport) -> None:
    if not shutil.which("nvidia-smi"):
        return
    fields = "name,memory.total,memory.free,driver_version,compute_cap"
    out = _run(["nvidia-smi", f"--query-gpu={fields}", "--format=csv,noheader,nounits"])
    if not out:
        return
    lines = [ln for ln in out.splitlines() if ln.strip()]
    report.gpu_count = len(lines)
    parts = [p.strip() for p in lines[0].split(",")]
    if len(parts) >= 5:
        report.gpu_name = parts[0]
        report.vram_total_mb = _to_int(parts[1])
        report.vram_free_mb = _to_int(parts[2])
        report.driver_version = parts[3]
        report.compute_capability = parts[4]

    nvcc = _run(["nvcc", "--version"])
    if nvcc:
        for line in nvcc.splitlines():
            if "release" in line.lower():
                after = line.split("release", 1)[1]
                report.cuda_version = after.split(",", 1)[0].strip()
                break


def _detect_cpu_ram(report: HardwareReport) -> None:
    try:
        with open("/proc/cpuinfo") as fh:
            cores = 0
            for line in fh:
                if line.lower().startswith("model name") and report.cpu is None:
                    report.cpu = line.split(":", 1)[1].strip()
                if line.lower().startswith("processor"):
                    cores += 1
            report.cpu_cores = cores or None
    except OSError:
        pass
    try:
        with open("/proc/meminfo") as fh:
            info: dict[str, int | None] = {}
            for line in fh:
                key, _, rest = line.partition(":")
                info[key.strip()] = _to_int(rest.strip().split()[0]) if rest.strip() else None
        report.ram_total_mb = info.get("MemTotal")
        report.ram_available_mb = info.get("MemAvailable")
    except OSError:
        pass


def _apply_profile(report: HardwareReport) -> None:
    profile: Profile = profile_for_vram(report.vram_total_mb)
    report.profile = profile.key
    report.profile_label = profile.label
    report.max_params_b = profile.max_params_b
    report.quantizations = profile.quantizations
    report.offload_modes = profile.offload_modes
    report.suggested_models = SUGGESTED_MODELS.get(profile.key, [])


def _warnings(report: HardwareReport) -> None:
    w: list[str] = []
    if report.vram_total_mb is None:
        w.append("No se detectó GPU NVIDIA: la inferencia usará CPU.")
    if report.ram_available_mb is not None and report.ram_available_mb < 6_000:
        w.append(
            f"RAM disponible baja ({report.ram_available_mb} MB): cierra aplicaciones "
            "antes de cargar modelos grandes o usa offload parcial."
        )
    if report.vram_total_mb is not None and report.vram_free_mb is not None:
        if report.vram_free_mb < report.vram_total_mb * 0.25:
            w.append(
                f"VRAM libre muy baja ({report.vram_free_mb} MB de {report.vram_total_mb} MB): "
                "puede que otro proceso esté usando la GPU."
            )
    report.warnings = w


def _recommend(report: HardwareReport) -> None:
    recs: list[str] = []
    vram = report.vram_total_mb
    if vram is None:
        recs.append("Sin GPU: usa modelos ≤1.5B en Q4 o ejecuta con offload en CPU.")
    else:
        recs.append(
            f"Perfil {report.profile_label}: modelos hasta ~{report.max_params_b:g}B "
            f"en {report.quantizations[0]}."
        )
        if report.suggested_models:
            recs.append("Sugeridos: " + ", ".join(report.suggested_models))
    if report.gpu_count > 1:
        recs.append(f"{report.gpu_count} GPUs detectadas: Ollama repartirá capas entre ellas.")
    report.recommendations = recs


def detect_hardware() -> HardwareReport:
    report = HardwareReport()
    _detect_gpu(report)
    _detect_cpu_ram(report)
    _apply_profile(report)
    _warnings(report)
    _recommend(report)
    return report


def vram_warning(size_bytes: int, vram_mb: int | None, num_ctx: int) -> str | None:
    """Return a warning if a model likely won't fit fully in VRAM."""
    if vram_mb is None:
        return None
    needed = estimate_model_vram_mb(size_bytes, num_ctx)
    if needed > vram_mb:
        return (
            f"El modelo necesita ~{needed} MB (con contexto {num_ctx}) y hay {vram_mb} MB. "
            "Se ejecutará con offload parcial o en CPU (más lento)."
        )
    return None
