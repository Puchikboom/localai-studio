# Caso de estudio — LocalAI Studio

> Material para el portafolio. Diferenciar siempre **experiencia profesional**
> de **desarrollo independiente**.

## Clasificación

- **Tipo:** Desarrollo independiente (Software & AI Engineering Lab).
- **Rol:** Diseño, arquitectura, backend, frontend, pruebas y documentación.
- **Estado:** MVP funcional, verificado en hardware real.

## Problema

Muchas herramientas de chat con LLM dependen de servicios en la nube: cuestan
dinero por uso, envían los datos a terceros y no funcionan sin conexión. Para
trabajo sensible o con presupuesto cero hace falta una alternativa **local,
privada y medible**.

## Solución

**LocalAI Studio** es una aplicación de escritorio-web que conversa con modelos
que ya corren localmente en Ollama. No envía nada a Internet, persiste el
historial en el propio equipo y expone métricas reales de rendimiento.

## Qué demuestra técnicamente

| Área | Evidencia |
|---|---|
| Backend | FastAPI, endpoints REST, validación con Pydantic, manejo de errores |
| Streaming | Server-Sent Events token a token, con cancelación |
| Base de datos | SQLite con SQL explícito, migraciones idempotentes |
| Frontend | React + TypeScript estricto, estado, componentes, tema propio |
| IA aplicada | Integración con Ollama, parámetros de muestreo, canal de razonamiento |
| Calidad | 22 pruebas offline, ruff limpio, build con type-check |
| DevOps | `uv`, Vite, Makefile, documentación bilingüe |

## Decisiones y compromisos

- **Sin ORM:** SQL explícito para reducir dependencias y ser transparente.
- **Local por diseño:** el backend escucha solo en `127.0.0.1`; sin autenticación
  porque no se expone a la red (documentado como límite conocido).
- **Adaptación al hardware:** el brief asumía una RTX 3060 de 12 GB; la máquina
  real es una **GTX 1650 de 4 GB**. La app detecta la VRAM en tiempo de ejecución
  y recomienda modelos que caben, en lugar de asumir una GPU fija.
- **Modelos de razonamiento:** se detectó que `qwen3.5:4b` emite `thinking`
  separado del `content`; se implementó un canal propio y la opción `think`.

## Resultado medible (en la máquina auditada)

- GTX 1650 (4 GB), `qwen3.5:4b-q4_K_M`:
  - Respuesta directa (`think: false`): ~30 tok/s, latencia sub-segundo.
  - Con razonamiento: ~14 tok/s, incluye traza de pensamiento.

## Qué mejoraría con más tiempo

- Empaquetado con Docker y/o Tauri para distribución de escritorio.
- Pruebas end-to-end automatizadas en el navegador (Playwright).
- Comparador de modelos (enlaza con el producto **ModelBench**).
