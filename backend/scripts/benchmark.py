#!/usr/bin/env python3
"""Model comparison harness for LocalAI Studio.

Runs a fixed set of tasks against several Ollama models **sequentially** and
records real performance metrics plus a documented, deterministic quality score.

Design notes
------------
- Sequential execution with model unload between runs (safe on 4 GB VRAM).
- Quality is scored with deterministic checks (no LLM judge), documented per task
  in ``TASKS``. This keeps results reproducible and honest.
- Metrics come from Ollama's own timings (``eval_count`` / ``eval_duration`` ...).
- VRAM usage is sampled with ``nvidia-smi`` while the model is loaded.

Usage:
    cd backend && uv run python scripts/benchmark.py [modelA modelB ...]
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import time
from dataclasses import dataclass, field

import httpx

OLLAMA = "http://127.0.0.1:11434"
OPTIONS = {"temperature": 0.2, "top_p": 0.9, "num_ctx": 4096}
THINK = False  # direct answers, comparable across models


@dataclass
class Check:
    """A deterministic quality check returning a score in [0, 1] and a note."""

    name: str
    fn: "callable"


@dataclass
class Task:
    id: str
    category: str
    lang: str
    prompt: str
    checks: list[Check] = field(default_factory=list)

    def score(self, text: str) -> tuple[float, list[str]]:
        if not self.checks:
            return 1.0, []
        scores, notes = [], []
        for c in self.checks:
            s, n = c.fn(text)
            scores.append(s)
            notes.append(f"{c.name}:{s:.2f}" + (f" ({n})" if n else ""))
        return sum(scores) / len(scores), notes


# ---- checks ----------------------------------------------------------------

SPANISH = (" el ", " la ", " los ", " que ", " es ", " una ", " con ", " para ")
ENGLISH = (" the ", " is ", " a ", " of ", " and ", " to ", " with ")


def _has_code_fence(text: str) -> tuple[float, str]:
    return (1.0 if re.search(r"```(?:python)?", text, re.I) else 0.0, "")


def _has_def_is_prime(text: str) -> tuple[float, str]:
    return (1.0 if re.search(r"def\s+is_prime\s*\(", text) else 0.0, "")


def _has_return(text: str) -> tuple[float, str]:
    return (1.0 if re.search(r"\breturn\b", text) else 0.0, "")


def _exactly_three_lines(text: str) -> tuple[float, str]:
    lines = [ln.strip() for ln in text.strip().splitlines() if ln.strip()]
    return (1.0 if len(lines) == 3 else 0.0, f"{len(lines)} líneas")


def _no_digits(text: str) -> tuple[float, str]:
    return (1.0 if not re.search(r"\d", text) else 0.0, "")


def _is_spanish(text: str) -> tuple[float, str]:
    low = f" {text.lower()} "
    hits = sum(1 for w in SPANISH if w in low)
    return (1.0 if hits >= 2 else 0.0, f"{hits} marcadores ES")


def _is_english(text: str) -> tuple[float, str]:
    low = f" {text.lower()} "
    hits = sum(1 for w in ENGLISH if w in low)
    return (1.0 if hits >= 2 else 0.0, f"{hits} marcadores EN")


def _json_with_keys(text: str) -> tuple[float, str]:
    candidate = text.strip()
    m = re.search(r"\{.*\}", candidate, re.S)
    if not m:
        return 0.0, "sin objeto JSON"
    try:
        data = json.loads(m.group(0))
    except json.JSONDecodeError:
        return 0.0, "JSON inválido"
    keys = {"name", "age"}
    return (1.0 if keys.issubset(data.keys()) else 0.5, f"claves {sorted(data.keys())}")


def _contains_391(text: str) -> tuple[float, str]:
    return (1.0 if "391" in text else 0.0, "")


TASKS: list[Task] = [
    Task(
        id="code_python",
        category="Generación de código",
        lang="en",
        prompt=(
            "Write a Python function `is_prime(n)` that returns True if n is prime. "
            "Reply with a single ```python code block only."
        ),
        checks=[Check("fence", _has_code_fence), Check("def", _has_def_is_prime), Check("return", _has_return)],
    ),
    Task(
        id="instruction_3lines",
        category="Comprensión de instrucciones",
        lang="en",
        prompt=(
            "List exactly 3 primary colors, one per line, no numbering and no extra text."
        ),
        checks=[Check("exactly3", _exactly_three_lines), Check("nodigits", _no_digits)],
    ),
    Task(
        id="spanish",
        category="Respuesta en español",
        lang="es",
        prompt="Explica en dos frases qué es una base de datos relacional.",
        checks=[Check("spanish", _is_spanish)],
    ),
    Task(
        id="english",
        category="Respuesta en inglés",
        lang="en",
        prompt="Explain in two sentences what a relational database is.",
        checks=[Check("english", _is_english)],
    ),
    Task(
        id="json_output",
        category="Salida estructurada (JSON)",
        lang="en",
        prompt='Return a JSON object with exactly the keys "name" and "age". No prose.',
        checks=[Check("json", _json_with_keys)],
    ),
    Task(
        id="math",
        category="Precisión (aritmética)",
        lang="en",
        prompt="What is 17 * 23? Answer with the number only.",
        checks=[Check("391", _contains_391)],
    ),
]


# ---- Ollama helpers --------------------------------------------------------

def gpu_used_mb() -> int | None:
    if not shutil.which("nvidia-smi"):
        return None
    try:
        out = subprocess.run(
            ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=10, check=False,
        ).stdout.strip().splitlines()
        return int(out[0]) if out else None
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def unload(model: str) -> None:
    try:
        httpx.post(f"{OLLAMA}/api/generate", json={"model": model, "keep_alive": 0, "prompt": ""}, timeout=30)
    except httpx.HTTPError:
        pass


def chat(model: str, prompt: str) -> tuple[str, dict, float]:
    """Return (content, metrics, wall_ms)."""
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
        "options": OPTIONS,
        "think": THINK,
        "keep_alive": "2m",
    }
    t0 = time.perf_counter()
    resp = httpx.post(f"{OLLAMA}/api/chat", json=payload, timeout=600)
    wall_ms = (time.perf_counter() - t0) * 1000
    resp.raise_for_status()
    data = resp.json()
    content = (data.get("message") or {}).get("content", "")
    metrics = {
        "total_ms": round(data.get("total_duration", 0) / 1e6, 1),
        "load_ms": round(data.get("load_duration", 0) / 1e6, 1),
        "prompt_tokens": data.get("prompt_eval_count"),
        "tokens": data.get("eval_count"),
        "tok_s": round(data["eval_count"] / (data["eval_duration"] / 1e9), 2)
        if data.get("eval_count") and data.get("eval_duration")
        else None,
    }
    return content, metrics, wall_ms


def model_size_gb(model: str) -> float | None:
    try:
        tags = httpx.get(f"{OLLAMA}/api/tags", timeout=15).json().get("models", [])
    except httpx.HTTPError:
        return None
    for m in tags:
        if m.get("name") == model:
            return round(m.get("size", 0) / 1e9, 2)
    return None


# ---- runner ----------------------------------------------------------------

def run(models: list[str]) -> str:
    results: dict[str, dict] = {}
    for model in models:
        print(f"\n=== {model} ===", flush=True)
        base_vram = gpu_used_mb()
        rows = []
        for task in TASKS:
            try:
                content, metrics, wall_ms = chat(model, task.prompt)
                score, notes = task.score(content)
                vram = gpu_used_mb()
                vram_peak = (vram - base_vram) if (vram is not None and base_vram is not None) else None
                rows.append(
                    {
                        "task": task,
                        "content": content,
                        "metrics": metrics,
                        "wall_ms": round(wall_ms, 1),
                        "score": score,
                        "notes": notes,
                        "vram_delta_mb": vram_peak,
                    }
                )
                print(
                    f"  {task.id:18} score={score:.2f}  {metrics['tokens']} tok  "
                    f"{metrics['tok_s']} tok/s  {metrics['total_ms']} ms",
                    flush=True,
                )
            except httpx.HTTPError as exc:
                rows.append({"task": task, "content": f"ERROR: {exc}", "metrics": {}, "wall_ms": 0, "score": 0.0, "notes": ["error"], "vram_delta_mb": None})
                print(f"  {task.id:18} ERROR {exc}", flush=True)
        unload(model)
        results[model] = {"rows": rows, "size_gb": model_size_gb(model)}
    return render(models, results)


def render(models: list[str], results: dict) -> str:
    out = ["# Comparación de modelos — LocalAI Studio", ""]
    out.append(f"Fecha: {time.strftime('%Y-%m-%d %H:%M')} · tarea secuencial, `think=false`, "
               f"temperature={OPTIONS['temperature']}, num_ctx={OPTIONS['num_ctx']}.")
    out.append("")
    out.append("## Puntuación media por modelo")
    out.append("")
    out.append("| Modelo | Tamaño (GB) | Calidad media | Latencia media (ms) | tok/s medio |")
    out.append("|---|---|---|---|---|")
    for m in models:
        rows = results[m]["rows"]
        q = sum(r["score"] for r in rows) / len(rows)
        lat = sum(r["metrics"].get("total_ms", 0) for r in rows) / len(rows)
        tps = [r["metrics"].get("tok_s") for r in rows if r["metrics"].get("tok_s")]
        out.append(f"| `{m}` | {results[m]['size_gb']} | {q:.2f} | {lat:.0f} | "
                   f"{(sum(tps)/len(tps)):.2f} |" if tps else
                   f"| `{m}` | {results[m]['size_gb']} | {q:.2f} | {lat:.0f} | n/a |")
    out.append("")
    out.append("## Detalle por tarea")
    out.append("")
    for m in models:
        out.append(f"### `{m}`")
        out.append("")
        out.append("| Tarea | Categoría | Calidad | tok | tok/s | ms | VRAM (MB) | Notas |")
        out.append("|---|---|---|---|---|---|---|---|")
        for r in results[m]["rows"]:
            mt = r["metrics"]
            out.append(
                f"| {r['task'].id} | {r['task'].category} | {r['score']:.2f} | "
                f"{mt.get('tokens','-')} | {mt.get('tok_s','-')} | {mt.get('total_ms','-')} | "
                f"{r['vram_delta_mb'] if r['vram_delta_mb'] is not None else '-'} | "
                f"{', '.join(r['notes']) or '-'} |"
            )
        out.append("")
    out.append("## Respuestas (recortadas a 600 caracteres)")
    out.append("")
    for m in models:
        out.append(f"### `{m}`")
        for r in results[m]["rows"]:
            text = r["content"].strip().replace("\n", " ")[:600]
            out.append(f"- **{r['task'].id}** ({r['score']:.2f}): {text}")
        out.append("")
    return "\n".join(out)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("models", nargs="*")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    models = args.models
    if not models:
        tags = httpx.get(f"{OLLAMA}/api/tags", timeout=15).json().get("models", [])
        models = [m["name"] for m in tags]
    report = run(models)
    if args.out:
        with open(args.out, "w") as fh:
            fh.write(report)
        print(f"\nInforme escrito en {args.out}")
    else:
        print(report)


if __name__ == "__main__":
    main()
