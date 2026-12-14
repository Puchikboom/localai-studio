# LocalAI Studio — developer shortcuts
# Requires: uv, npm, and Ollama running locally.

.PHONY: help install backend frontend test lint build clean

help:
	@echo "make install   - install backend + frontend deps"
	@echo "make backend   - run FastAPI on 127.0.0.1:8077"
	@echo "make frontend  - run Vite dev server on 127.0.0.1:5173"
	@echo "make test      - run backend tests"
	@echo "make lint      - ruff + tsc type-check"
	@echo "make build     - production build of the frontend"

install:
	cd backend && uv venv && uv pip install -e ".[dev]"
	cd frontend && npm install

backend:
	cd backend && uv run uvicorn app.main:app --host 127.0.0.1 --port 8077 --reload

frontend:
	cd frontend && npm run dev

test:
	cd backend && uv run pytest -q

lint:
	cd backend && uv run ruff check app tests
	cd frontend && npm run typecheck

build:
	cd frontend && npm run build

clean:
	rm -rf backend/.venv backend/data frontend/node_modules frontend/dist
