# LocalAI Studio backend — FastAPI + SQLite.
# The backend never touches the GPU directly: it talks to Ollama over HTTP.
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY pyproject.toml README.md ./
COPY app ./app

RUN pip install --no-cache-dir .

# Persisted SQLite database lives here; mount a volume to keep it.
RUN mkdir -p /app/data
VOLUME ["/app/data"]

EXPOSE 8077

# Binds to 0.0.0.0 *inside* the container only. Publish it to 127.0.0.1
# on the host (see docker-compose.yml) so it is never exposed publicly.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8077"]
