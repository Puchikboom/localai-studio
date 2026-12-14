# Arquitectura — LocalAI Studio

## Vista general

LocalAI Studio es una aplicación de dos procesos más uno o más daemons Ollama:

| Componente | Tecnología | Puerto | Rol |
|---|---|---|---|
| Frontend | React 19 + TypeScript + Vite | 5173 (dev) | Interfaz de usuario |
| Backend | Python + FastAPI + SQLite | 8077 (127.0.0.1) | API, persistencia, orquestación |
| Motor de inferencia | Ollama (local o remoto de confianza) | 11434 | Ejecuta los modelos |

```
Browser ──▶ Vite (5173) ──proxy /api──▶ FastAPI (8077) ──▶ Ollama local (11434)
                                              │                    o
                                              │            Ollama remoto (Tailscale)
                                              └──▶ SQLite (data/localai.db)
```

El navegador solo conoce un origen (`http://127.0.0.1:5173`). Vite hace de proxy
de `/api` hacia el backend, lo que evita CORS y mantiene todo local.

## Arquitectura adaptativa

El mismo binario funciona en la laptop (GTX 1650, 4 GB) y en el PC (RTX 3060, 12 GB):

- `hardware.py` detecta **GPU, VRAM total/libre, número de GPUs, CUDA, driver,
  CPU y RAM** en tiempo de ejecución (vía `nvidia-smi` y `/proc`).
- `profiles.py` asigna un **perfil** (`cpu`, `vram-4`, `vram-8`, `vram-12`,
  `vram-16`, `vram-24`) con el tamaño máximo cómodo de parámetros, las
  cuantizaciones recomendadas y los modos de offload disponibles.
- La API expone perfil, recomendaciones, modelos sugeridos y **avisos** (RAM
  baja, VRAM libre insuficiente).
- El offload es configurable por conversación: `num_gpu` (`null`=auto, `0`=CPU,
  `-1`=todas las capas) y `num_thread`.

## Ollama local y remoto

- `config.servers()` combina el daemon local con una lista de **remotos de
  confianza** (`LOCALAI_OLLAMA_REMOTE_URLS`), pensados para una red privada
  como Tailscale.
- Cada conversación guarda su `server_url`; el backend crea un cliente por
  servidor (`deps.ollama_for`).
- El endpoint `/api/servers` reporta alcance, versión y número de modelos.
- **Nunca** se expone Ollama públicamente: solo hosts de la red privada.

## Comparación de modelos

`POST /api/compare` ejecuta un prompt contra 2–6 modelos **en secuencia**,
descargando cada modelo (`keep_alive=0`) antes del siguiente. Así es viable en
equipos con poca VRAM. Los resultados llegan como SSE etiquetados por modelo.

## Backend

```
backend/app/
├── main.py           App FastAPI, CORS, routers
├── config.py         Configuración (pydantic-settings, prefijo LOCALAI_) + lista de servidores
├── deps.py           Dependencias: DB, cliente Ollama, ollama_for(), repositorios
├── db.py             Esquema SQLite + migraciones idempotentes
├── repository.py     Acceso a datos (conversaciones, mensajes, prompts, búsqueda)
├── schemas.py        Contratos Pydantic (validación)
├── ollama_client.py  Cliente HTTP async (chat, tags, ps, unload, version)
├── hardware.py       Detección de hardware + recomendaciones + avisos
├── profiles.py       Perfiles de VRAM y estimador de memoria
└── routers/
    ├── system.py     /health, /hardware, /servers, /models
    ├── chats.py      CRUD + streaming SSE + export
    ├── prompts.py    Biblioteca de prompts
    └── compare.py    Comparación multi-modelo secuencial
```

### Decisiones de diseño

- **Sin ORM.** `sqlite3` de la stdlib con SQL explícito: menos dependencias.
- **Streaming SSE.** Eventos `token`, `thinking`, `done`, `error`.
- **Cancelación.** El cierre del cliente provoca `CancelledError`; el bloque
  `finally` persiste la salida parcial.
- **Modelos de razonamiento.** Se separa `content` de `thinking`; `think`
  (auto/on/off) se reenvía a Ollama.
- **Validación.** Pydantic en toda frontera: rangos, longitudes, roles.
- **Seguridad.** Bind a `127.0.0.1`; sin autenticación porque no se expone.

### Persistencia

Tablas `conversations` (incluye `server_url`), `messages` (incluye `thinking`) y
`system_prompts`. Migraciones idempotentes en `db.init_schema()`.

## Frontend

```
frontend/src/
├── main.tsx           Punto de entrada (I18nProvider)
├── App.tsx            Estado global y flujos
├── api.ts             Cliente tipado (fetch + parseo SSE)
├── types.ts           Tipos espejo del backend
├── i18n.tsx           Internacionalización ES/EN (sin librerías)
├── theme.ts           Tema claro/oscuro persistente
├── styles.css         Tema propio, sin degradados, bordes finos
└── components/
    ├── Sidebar.tsx        Búsqueda, renombrado, eliminación
    ├── TopBar.tsx         Servidor, modelo, tema, idioma, comparar
    ├── MessageList.tsx    Markdown, razonamiento, métricas, copiar
    ├── Markdown.tsx       react-markdown + GFM + resaltado
    ├── Composer.tsx       Entrada y detener
    ├── SettingsPanel.tsx  Prompts, parámetros, offload, hardware, export
    └── CompareView.tsx    Comparación secuencial multi-modelo
```

## Pruebas

- **Unitarias / integración (backend):** `pytest`, totalmente offline con un
  cliente Ollama falso (`FakeOllama`). Cubre hardware/perfiles, conversaciones,
  búsqueda, streaming, razonamiento, export, prompts, comparación y el cliente
  HTTP (con `httpx.MockTransport`).
- **E2E (frontend):** Playwright sobre Chromium del sistema (sin descargas):
  carga, idioma, tema, búsqueda y una generación real con streaming.
- **Tipos:** `tsc -b` como parte del build.

## Límites conocidos (honestidad técnica)

- Sin autenticación: app de un solo usuario en localhost.
- El estimador de VRAM es heurístico (pesos + KV aproximada); se usa solo para avisos.
- La comparación es secuencial por diseño; no paraleliza para no agotar la VRAM.
- Los modelos de razonamiento pueden agotar el contexto pensando si `num_ctx` es
  pequeño; usa `think: false` o sube `num_ctx`.
