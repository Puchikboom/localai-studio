"""Runtime hardware detection.

The studio adapts its model recommendations to the GPU actually present at
runtime, so the same code works on a 4 GB GTX 1650 or a 12 GB RTX 3060.
Detection is best-effort: if ``nvidia-smi`` is missing we degrade gracefully.
"""

from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass, field


@dataclass
class HardwareReport:
    gpu_name: str | None = None
    vram_total_mb: int | None = None
    vram_free_mb: int | None = None
    driver_version: str | None = None
    compute_capability: str | None = None
    cuda_version: str | None = None
    cpu: str | None = None
    ram_total_mb: int | None = None
    ram_available_mb: int | None = None
    recommendations: list[str] = field(default_factory=list)


def _run(cmd: list[str]) -> str | None:
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=10, check=False)
    except (OSError, subprocess.SubprocessError):
        return None
    return out.stdout.strip() if out.returncode == 0 else None


def _detect_gpu(report: HardwareReport) -> None:
    if not shutil.which("nvidia-smi"):
        return
    fields = "name,memory.total,memory.free,driver_version,compute_cap"
    out = _run(["nvidia-smi", f"--query-gpu={fields}", "--format=csv,noheader,nounits"])
    if not out:
        return
    first = out.splitlines()[0]
    parts = [p.strip() for p in first.split(",")]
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
                # e.g. "Cuda compilation tools, release 13.4, V13.4.92"
                after = line.split("release", 1)[1]
                report.cuda_version = after.split(",", 1)[0].strip()
                break


def _to_int(value: str) -> int | None:
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return None


def _detect_cpu_ram(report: HardwareReport) -> None:
    try:
        with open("/proc/cpuinfo") as fh:
            for line in fh:
                if line.lower().startswith("model name"):
                    report.cpu = line.split(":", 1)[1].strip()
                    break
    except OSError:
        pass
    try:
        with open("/proc/meminfo") as fh:
            info = {}
            for line in fh:
                key, _, rest = line.partition(":")
                info[key.strip()] = _to_int(rest.strip().split()[0]) if rest.strip() else None
        report.ram_total_mb = info.get("MemTotal")
        report.ram_available_mb = info.get("MemAvailable")
    except OSError:
        pass


def _recommend(report: HardwareReport) -> None:
    recs: list[str] = []
    vram = report.vram_total_mb
    if vram is None:
        recs.append("GPU no detectada: los modelos se ejecutarán en CPU (más lento).")
    elif vram <= 4600:
        recs.append(
            f"VRAM ~{vram} MB: usa modelos cuantizados Q4 de hasta ~3B (p.ej. qwen2.5:3b, "
            "llama3.2:3b). Los 7B en Q4 (~4.5 GB) no caben cómodamente."
        )
    elif vram <= 8500:
        recs.append(f"VRAM ~{vram} MB: modelos hasta ~7B en Q4 caben con contexto moderado.")
    else:
        recs.append(f"VRAM ~{vram} MB: modelos 7B–13B en Q4/Q5 con contexto amplio.")
    if report.ram_available_mb is not None and report.ram_available_mb < 6_000:
        recs.append("RAM disponible baja: cierra aplicaciones antes de cargar modelos grandes.")
    report.recommendations = recs


def detect_hardware() -> HardwareReport:
    report = HardwareReport()
    _detect_gpu(report)
    _detect_cpu_ram(report)
    _recommend(report)
    return report
