# Caso de estudio — LocalAI Studio

> Material para el portafolio. Diferenciar siempre **experiencia profesional**
> de **desarrollo independiente**.

## Clasificación

- **Tipo:** Desarrollo independiente (Software & AI Engineering Lab).
- **Rol:** Diseño, arquitectura, backend, frontend, pruebas, documentación y demo.
- **Estado:** Producto funcional, verificado en hardware real.

## Problema

Las herramientas de chat con LLM suelen depender de la nube: cuestan por uso,
envían datos a terceros y no funcionan sin conexión. Para trabajo sensible o con
presupuesto cero hace falta una alternativa **local, privada, medible y adaptable
al equipo disponible**.

## Solución

**LocalAI Studio** conversa con modelos que corren en Ollama (local o remoto de
confianza), sin enviar nada a Internet, persiste el historial en el propio equipo
y expone métricas reales. Se adapta automáticamente al hardware: el mismo binario
sirve en una laptop de 4 GB y en un PC de 12 GB.

## Funcionalidades verificadas

- Detección adaptativa de GPU/VRAM/CPU/RAM y perfiles de 4/8/12/16/24 GB.
- Chat con streaming, cancelación y conservación de salida parcial.
- Modelos de razonamiento: canal `thinking` + opción `think` (auto/on/off).
- Comparación secuencial de 2–6 modelos con descarga entre ejecuciones.
- Ollama local y remoto de confianza (Tailscale), sin exposición pública.
- Historial en SQLite, búsqueda, renombrado, eliminación y exportación (JSON/MD).
- Parámetros de generación, offload (`num_gpu`), hilos de CPU, keep-alive.
- Markdown (tablas, código con resaltado), temas claro/oscuro, interfaz ES/EN.
- Métricas de latencia, tokens y tokens/segundo.

## Qué demuestra técnicamente

| Área | Evidencia |
|---|---|
| Backend | FastAPI, REST, validación Pydantic, manejo de errores, SSE |
| Streaming | SSE token a token, cancelación con `asyncio.CancelledError` |
| Base de datos | SQLite con SQL explícito, búsqueda, migraciones idempotentes |
| Frontend | React 19 + TypeScript estricto, i18n propio, temas, Markdown |
| IA aplicada | Ollama, parámetros de muestreo, razonamiento, comparación de modelos |
| Adaptativo | Perfiles por VRAM, offload, avisos de memoria |
| Redes | Ollama local/remoto de confianza sobre red privada |
| Calidad | 31 pruebas backend + 5 E2E, ruff limpio, build con type-check |
| DevOps | Docker/Compose con notas de GPU, Makefile, documentación bilingüe |

## Decisiones y compromisos

- **Sin ORM:** SQL explícito para reducir dependencias y ser transparente.
- **Local por diseño:** el backend escucha solo en `127.0.0.1`; sin autenticación
  porque no se expone (documentado como límite conocido).
- **Adaptación al hardware:** el brief asumía una RTX 3060 de 12 GB; la máquina de
  desarrollo es una **GTX 1650 de 4 GB**. La app detecta la VRAM en tiempo de
  ejecución y recomienda modelos que caben, en lugar de asumir una GPU fija.
- **Modelos de razonamiento:** se detectó que `qwen3.5:4b` emite `thinking`
  separado del `content`; se implementó un canal propio y la opción `think`.
- **Comparación secuencial:** se descarga cada modelo antes del siguiente para que
  sea viable en equipos con poca VRAM.

## Resultados medibles (máquina auditada)

- **GTX 1650 (4 GB)**, `qwen3.5:4b-q4_K_M`, perfil `vram-4`:
  - Respuesta directa (`think: false`): **~30 tok/s**, latencia sub-segundo.
  - Con razonamiento: **~14 tok/s**, con traza de pensamiento persistida.
  - Comparación secuencial: 2 ejecuciones con descarga entre ellas (~8–9 s c/u).
- **Comparación Qwen vs Llama** (`docs/COMPARISONS.md`, 6 tareas deterministas):
  - `llama3.2:3b` (2.0 GB): **~69 tok/s** medio, calidad 1.00.
  - `qwen3.5:4b` (3.3 GB): **~16 tok/s** medio, calidad 1.00.
  - Llama es ~4× más rápido; en una pasada Qwen resolvió una tarea de instrucciones
    de forma distinta (variación real entre ejecuciones, documentada).
- **Pruebas:** 31 backend (offline) + 5 E2E (generación real) en verde.

## Qué mejoraría con más tiempo

- Empaquetado de escritorio con Tauri.
- Comparación con métricas agregadas y exportación de resultados.
- Pruebas E2E adicionales sobre el flujo de comparación con 2 modelos reales.
- Enlazar con **ModelBench** (evaluación sistemática de modelos).

## Enlace

Repositorio público: <https://github.com/Puchikboom/localai-studio>
