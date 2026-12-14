# Docker — LocalAI Studio

Two containers plus your Ollama daemon:

| Service | Image | Purpose | Port (host) |
|---|---|---|---|
| `frontend` | nginx + built React | UI, proxies `/api` | `127.0.0.1:8080` |
| `backend` | python:3.13-slim | FastAPI + SQLite | `127.0.0.1:8077` |
| `ollama` (optional) | ollama/ollama | Model server | `127.0.0.1:11434` |

All published ports bind to **127.0.0.1 only** — nothing is exposed publicly.

## Quick start

```bash
# Uses an Ollama daemon already running on the host.
docker compose up --build
# UI:  http://127.0.0.1:8080
# API: http://127.0.0.1:8077/docs
```

## GPU notes

- **The app containers do not use the GPU.** Only Ollama does. This is why the
  studio works the same on a 4 GB laptop and a 12 GB desktop: the GPU lives
  wherever Ollama runs.
- **Recommended (laptops):** run Ollama natively on the host. Compose reaches it
  via `host.docker.internal` (configured with `extra_hosts`).
- **Running Ollama in Docker with GPU:** install the
  [NVIDIA Container Toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html),
  then:

  ```bash
  docker compose --profile ollama up
  OLLAMA_URL=http://ollama:11434 docker compose up
  ```

  The `ollama` service requests GPU access with
  `deploy.resources.reservations.devices: driver: nvidia`.

- Verify GPU access inside the container:

  ```bash
  docker compose --profile ollama exec ollama nvidia-smi
  ```

## Remote Ollama over a private network (Tailscale)

To use your desktop's GPU from the laptop, point the studio at the desktop's
Ollama over your private Tailscale network. **Never expose Ollama publicly.**

```yaml
# in compose, or via a .env file
LOCALAI_OLLAMA_REMOTE_URLS: '["http://desktop.tailnet-name.ts.net:11434"]'
```

The endpoint appears in the studio's server selector. Only add hosts you trust
and that are reachable solely over your private network.

## Data

The SQLite database is stored in the `localai-data` volume
(`/app/data/localai.db`). Remove it with `docker compose down -v`.
