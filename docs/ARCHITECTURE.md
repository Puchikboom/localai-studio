# Arquitectura — LocalAI Studio

## Vista general

LocalAI Studio es una aplicación de dos procesos más un daemon externo:

| Componente | Tecnología | Puerto | Rol |
|---|---|---|---|
| Frontend | React 19 + TypeScript + Vite | 5173 | Interfaz de usuario |
| Backend | Python + FastAPI + SQLite | 8077 (127.0.0.1) | API, persistencia, orquestación |
| Motor de inferencia | Ollama | 11434 (127.0.0.1) | Ejecuta los modelos locales |

```
Browser ──▶ Vite (5173) ──proxy /api──▶ FastAPI (8077) ──▶ Ollama (11434)
                                              │
                                              └──▶ SQLite (data/localai.db)
```

El navegador solo conoce un origen (`http://127.0.0.1:5173`). Vite hace de proxy
de `/api` hacia el backend, lo que evita CORS en desarrollo y mantiene todo local.

## Backend

Organización por capas:

```
backend/app/
├── main.py           Creación de la app FastAPI y CORS
├── config.py         Configuración (pydantic-settings, prefijo LOCALAI_)
├── deps.py           Dependencias compartidas (DB, cliente Ollama, repositorios)
├── db.py             Esquema SQLite y migraciones idempotentes
├── repository.py     Acceso a datos (conversaciones, mensajes, prompts)
├── schemas.py        Contratos Pydantic (validación de entrada/salida)
├── ollama_client.py  Cliente HTTP async para Ollama
├── hardware.py       Detección de GPU/VRAM/CPU
└── routers/
    ├── system.py     /health, /hardware, /models
    ├── chats.py      CRUD de conversaciones + streaming SSE
    └── prompts.py    Biblioteca de prompts de sistema
```

### Decisiones de diseño

- **Sin ORM.** Se usa `sqlite3` de la librería estándar con SQL explícito:
  menos dependencias, arranque más rápido y control total del esquema.
- **Streaming con SSE.** El endpoint `POST /chats/{id}/messages` devuelve
  `text/event-stream`. Cada evento es `data: {"type": ..., ...}\n\n`.
  Tipos de evento: `token`, `thinking`, `done`, `error`.
- **Cancelación.** Si el cliente cierra la conexión, el generador recibe
  `asyncio.CancelledError`; el bloque `finally` persiste lo generado hasta ese
  momento para no perder la respuesta parcial.
- **Modelos de razonamiento.** Se separa `content` de `thinking`. La opción
  `think` (auto / on / off) se reenvía a Ollama cuando aplica.
- **Validación.** Todos los cuerpos se validan con Pydantic: rangos de
  parámetros, longitud de mensajes, roles permitidos (a nivel de SQLite).
- **Seguridad.** El backend se ata a `127.0.0.1`. No hay autenticación porque
  no se expone a la red; cualquier exposición requeriría un cambio explícito.

### Persistencia

Tablas: `conversations`, `messages`, `system_prompts`.
Las migraciones se aplican de forma idempotente en `db.init_schema()`
(por ejemplo, `ALTER TABLE messages ADD COLUMN thinking`).

## Frontend

```
frontend/src/
├── main.tsx           Punto de entrada
├── App.tsx            Estado global y flujo de la aplicación
├── api.ts             Cliente tipado (fetch + parseo de SSE)
├── types.ts           Tipos que reflejan los esquemas del backend
├── styles.css         Tema oscuro propio (sin frameworks CSS)
└── components/
    ├── Sidebar.tsx        Lista de conversaciones
    ├── TopBar.tsx         Selector de modelo + estado de hardware
    ├── MessageList.tsx    Mensajes, razonamiento y métricas
    ├── Composer.tsx       Entrada de texto y botón de detener
    └── SettingsPanel.tsx  Prompts, parámetros, exportación, hardware
```

El streaming se consume con `fetch` + `ReadableStream`, dividiendo el buffer por
`\n\n` y parseando cada línea `data:`. La cancelación usa `AbortController`.

## Pruebas

- **Backend:** 22 pruebas con `pytest`. Un cliente Ollama falso (`FakeOllama`)
  permite ejecutar todo el flujo —incluido el streaming— sin daemon ni modelos.
- **Frontend:** `tsc -b` como verificación de tipos en el build.

## Límites conocidos (honestidad técnica)

- No hay autenticación: es una app de un solo usuario en localhost.
- La métrica de tokens/segundo depende de los tiempos reportados por Ollama.
- Los modelos de razonamiento pueden agotar el contexto pensando si `num_ctx`
  es pequeño; se recomienda subirlo o usar `think: false`.
