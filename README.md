# journalctl viewer

Two components: a Python backend that fetches journalctl logs and serves them as
JSON, and a TypeScript frontend that renders them in a table.

## Backend (`backend/`)

FastAPI app. Shells out to `journalctl --output=json` and returns parsed entries.
Requires running on a systemd host with journal read access.

```sh
cd backend
uv sync
uv run uvicorn main:app --port 8000
```

Endpoints:
- `GET /logs?lines=100&since=...&unit=...` — recent journal entries as JSON
- `GET /health`

## Frontend (`frontend/`)

Bun serves `index.html` and bundles `src/main.ts`. Talks to the backend
cross-origin (default `http://localhost:8000`, CORS enabled on the backend).

```sh
cd frontend
PORT=3000 bun run src/server.ts
```

Then open http://localhost:3000.
