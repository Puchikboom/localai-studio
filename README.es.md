# LocalAI Studio

Estudio de chat **local y privado** para modelos LLM que corren en
[Ollama](https://ollama.com). Conversa con tus modelos, ajusta los parámetros de
generación, conserva el historial en SQLite y mide latencia y rendimiento —
**todo en tu propia máquina, sin llamadas a la nube**.

> Proyecto independiente de **Daniela Frías** — Software & AI Engineering Lab.
> Ver [`../../ROADMAP.md`](../../ROADMAP.md) y [`../../HARDWARE.md`](../../HARDWARE.md).

![LocalAI Studio](docs/screenshot-chat.png)

## Funcionalidades

- **Detección de modelos** — lista todos los modelos instalados en Ollama.
- **Chat con streaming** — respuestas token a token mediante Server-Sent Events.
- **Modelos de razonamiento** — captura el canal *thinking* y permite desactivarlo
  (`think: false`) para respuestas directas y rápidas.
- **Historial persistente** — conversaciones y mensajes guardados en SQLite.
- **Control de generación** — temperatura, top-p, top-k, penalización de repetición, contexto y semilla.
- **Biblioteca de prompts de sistema** — prompts reutilizables, guardados y seleccionables.
- **Métricas** — latencia, número de tokens y tokens/segundo por respuesta.
- **Exportación** — descarga una conversación en JSON o Markdown.
- **Manejo de errores y cancelación** — detén una generación a mitad; se conserva lo parcial.
- **Consciente del hardware** — detecta la GPU en tiempo de ejecución y recomienda modelos que caben en la VRAM.

## Arquitectura

```
┌────────────────────────┐        /api (proxy, mismo origen)       ┌────────────────────────┐
│  Frontend              │ ──────────────────────────────────────▶ │  Backend               │
│  React + TypeScript    │        stream SSE (text/event-stream)   │  FastAPI (Python)      │
│  Vite dev server :5173 │ ◀────────────────────────────────────── │  :8077 (127.0.0.1)     │
└────────────────────────┘                                         └───────────┬────────────┘
                                                                               │ HTTP
                                                                               ▼
                                                                   ┌────────────────────────┐
                                                                   │  Daemon Ollama         │
                                                                   │  127.0.0.1:11434       │
                                                                   └────────────────────────┘
                                                                               │
                                                                   ┌────────────────────────┐
                                                                   │  SQLite (localai.db)   │
                                                                   └────────────────────────┘
```

- El backend escucha **solo en 127.0.0.1** y nunca se expone públicamente.
- El frontend habla con el backend a través del proxy de Vite (un solo origen).
- Ollama permanece en su puerto local por defecto.

Detalle completo: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

## Requisitos

- **Python 3.11+** y [`uv`](https://docs.astral.sh/uv/) (o `venv` + `pip`).
- **Node.js 18+** y npm.
- **Ollama** corriendo localmente con al menos un modelo instalado.

Comprueba tu entorno:

```bash
ollama --version
ollama list
```

## Instalación

```bash
# 1. Backend
cd backend
uv venv
uv pip install -e ".[dev]"
uv run uvicorn app.main:app --host 127.0.0.1 --port 8077

# 2. Frontend (en otra terminal)
cd frontend
npm install
npm run dev
```

Abre <http://127.0.0.1:5173>.

## Uso

1. Elige un modelo en la barra superior.
2. Escribe un mensaje y pulsa **Enter**.
3. Mira cómo llega la respuesta en streaming. Abajo verás latencia, tokens y tokens/segundo.
4. Usa el panel derecho para ajustar parámetros o cargar un prompt de sistema.
5. Exporta la conversación en Markdown o JSON.

### API (local)

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/api/health` | Estado del servicio y de Ollama |
| GET | `/api/hardware` | Detección de GPU/VRAM/CPU + recomendaciones |
| GET | `/api/models` | Modelos instalados en Ollama |
| GET/POST | `/api/chats` | Listar / crear conversaciones |
| GET/PATCH/DELETE | `/api/chats/{id}` | Leer / actualizar / eliminar |
| POST | `/api/chats/{id}/messages` | Enviar un turno (stream SSE) |
| GET | `/api/chats/{id}/export?format=json\|md` | Exportar |
| GET/POST/DELETE | `/api/prompts` | Biblioteca de prompts de sistema |

Documentación interactiva en <http://127.0.0.1:8077/docs>.

## Pruebas

```bash
cd backend
uv run pytest -q      # 22 pruebas, totalmente offline (Ollama simulado)
uv run ruff check app tests
```

```bash
cd frontend
npm run build         # verificación de tipos + build de producción
```

## Configuración

El backend usa el prefijo `LOCALAI_` para variables de entorno (ver `backend/app/config.py`).
Copia `backend/.env.example` a `backend/.env` para sobrescribir valores por defecto.

## Nota sobre hardware

El estudio se adapta a la GPU presente en tiempo de ejecución. En una GPU de
**4 GB** recomienda modelos Q4 de hasta ~3B; en una de **12 GB** caben cómodamente
modelos de 7B–13B. Ver [`../../HARDWARE.md`](../../HARDWARE.md).

## Licencia

MIT — ver [`LICENSE`](LICENSE).

---

English version: [`README.md`](README.md).
