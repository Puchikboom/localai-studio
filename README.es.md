# LocalAI Studio

Estudio de chat **local y privado** para modelos LLM que corren en
[Ollama](https://ollama.com). Conversa con tus modelos, ajusta la generación,
conserva el historial en SQLite, compara modelos y mide latencia y rendimiento —
**todo en tu propia máquina, sin llamadas a la nube**.

> Proyecto independiente de **Daniela Frías** — Software & AI Engineering Lab.
> Ver [`../../ROADMAP.md`](../../ROADMAP.md) y [`../../HARDWARE.md`](../../HARDWARE.md).

**Repositorio:** <https://github.com/Puchikboom/localai-studio>

![LocalAI Studio — chat con Markdown](docs/screenshot-chat.png)

## Puntos destacados

- **Adaptativo a tu hardware.** Detecta GPU/VRAM/CPU/RAM en tiempo de ejecución y
  elige un perfil de rendimiento (`cpu`, 4/8/12/16/24 GB de VRAM), así el mismo
  binario funciona en una laptop de 4 GB y en un PC de 12 GB.
- **Ollama local y remoto.** Habla con un daemon local o con uno remoto de
  confianza (p. ej. la GPU de tu PC por una red privada Tailscale), sin exponerlo.
- **Chat con streaming** por Server-Sent Events, con cancelación y salida parcial.
- **Modelos de razonamiento** — captura el canal *thinking* y permite desactivarlo
  (`think: false`) para respuestas directas.
- **Comparación de modelos** — ejecuta un prompt en 2–6 modelos **en secuencia**,
  descargando cada uno antes del siguiente (ideal para poca VRAM).
- **Markdown** con tablas, bloques de código y resaltado de sintaxis.
- **Temas claro y oscuro**, interfaz **ES/EN**.
- **Gestión de conversaciones** — búsqueda, renombrado, eliminación, exportación.
- **Control de generación** — temperatura, top-p, top-k, penalización, contexto,
  semilla, offload GPU (`num_gpu`), hilos de CPU, keep-alive.
- **Métricas** — latencia, tokens y tokens/segundo por respuesta.

| Tema claro | Vista de comparación |
|---|---|
| ![Tema claro](docs/screenshot-light.png) | ![Comparar](docs/screenshot-compare-light.png) |

**Vídeo de demostración:** [`docs/demo/localai-studio-demo.mp4`](docs/demo/localai-studio-demo.mp4)

## Arquitectura

```
Navegador ──▶ Vite (5173) ──proxy /api──▶ FastAPI (8077) ──▶ Ollama local (11434)
                                                 │                 o
                                                 │         Ollama remoto (Tailscale)
                                                 └──▶ SQLite (data/localai.db)
```

- El backend escucha **solo en 127.0.0.1** y nunca se expone públicamente.
- Cada conversación apunta a un servidor (local o remoto de confianza).
- Detalle: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) · API: [`docs/API.md`](docs/API.md) · Comparación de modelos: [`docs/COMPARISONS.md`](docs/COMPARISONS.md).

## Requisitos

- **Python 3.11+** y [`uv`](https://docs.astral.sh/uv/) (o `venv` + `pip`).
- **Node.js 18+** y npm.
- **Ollama** corriendo localmente con al menos un modelo instalado.

```bash
ollama --version && ollama list
```

## Instalación

```bash
# 1. Backend
cd backend
uv venv
uv pip install -e ".[dev]"
uv run uvicorn app.main:app --host 127.0.0.1 --port 8077

# 2. Frontend (segunda terminal)
cd frontend
npm install
npm run dev
```

Abre <http://127.0.0.1:5173>.

### Docker

```bash
docker compose up --build     # UI http://127.0.0.1:8080
```

Notas de GPU y Ollama remoto: [`docs/DOCKER.md`](docs/DOCKER.md).

## Uso

1. Elige servidor (Local o remoto de confianza) y modelo en la barra superior.
2. Escribe un mensaje y pulsa **Enter**. Mira la respuesta en streaming.
3. Ajusta parámetros o carga un prompt de sistema en el panel derecho.
4. Usa **Comparar** para ejecutar un prompt en varios modelos en secuencia.
5. Exporta la conversación en Markdown o JSON; cambia tema/idioma en la barra.

### Ollama remoto por Tailscale (sin exposición pública)

```bash
export LOCALAI_OLLAMA_REMOTE_URLS='["http://desktop.tailnet-name.ts.net:11434"]'
```

El endpoint aparece en el selector de servidores del estudio. Añade solo hosts de
confianza y alcanzables únicamente por tu red privada.

## Pruebas

```bash
# Backend: unitarias + integración (totalmente offline, Ollama simulado)
cd backend && uv run pytest -q          # 31 pruebas
uv run ruff check app tests

# Frontend: tipos + build
cd frontend && npm run build

# End-to-end (usa Chromium del sistema, sin descargar navegadores)
cd frontend && npx playwright test      # 5 pruebas
```

## Configuración

El backend usa el prefijo `LOCALAI_` (ver `backend/app/config.py`). Copia
`backend/.env.example` a `backend/.env` para sobrescribir valores por defecto.

## Licencia

MIT — ver [`LICENSE`](LICENSE). Se respetan las licencias de dependencias y
modelos; este proyecto no incluye pesos de modelos ni descarga ninguno automáticamente.

---

English version: [`README.md`](README.md).
