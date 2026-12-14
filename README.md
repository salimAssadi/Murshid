# Murshid

Enterprise Knowledge Copilot — built phase by phase as a learning + portfolio product.

**Current phase: 0 — Skeleton**

## What Phase 0 delivers

- FastAPI application with clean layers
- PostgreSQL via Docker Compose
- `GET /health` (app + database check)
- Initial tables: `users`, `workspaces`
- Auto-generated API docs at `/docs`

## Quick start

```bash
docker compose up --build
```

Then open:

- Health: http://localhost:8000/health
- Swagger docs: http://localhost:8000/docs

## Project layout

```text
app/
  api/routes/     # HTTP endpoints (thin)
  core/           # config + database
  models/         # SQLAlchemy tables
  schemas/        # Pydantic request/response
  services/       # business logic (from Phase 1)
  repositories/   # data access (from Phase 1)
tests/
```

## Phase roadmap

| Phase | Focus |
|------:|-------|
| 0 | Skeleton (you are here) |
| 1 | Auth + Workspaces + RBAC |
| 2 | Document ingestion |
| 3 | Basic RAG chat |
| 4 | Advanced RAG (hybrid + rerank + refusal) |
| 5 | Agents + MCP |
| 6 | Evals + cost + observability |
| 7 | Polish + demo-ready product |

## Local Python (optional)

```bash
py -3.14 -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
```

Use a host database URL in `.env` if the API runs outside Docker:

```env
DATABASE_URL=postgresql+psycopg://murshid:murshid@localhost:5432/murshid
```
