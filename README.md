# Murshid

Enterprise Knowledge Copilot — built phase by phase as a learning + portfolio product.

**Current phase: 0 — Skeleton (Alembic-hardened)**

## What Phase 0 delivers

- FastAPI application with clean layers
- Local PostgreSQL (Docker optional)
- Schema managed by **Alembic** (no `create_all` on startup)
- `GET /health` (app + database check)
- Baseline tables: `users`, `workspaces`
- Auto-generated API docs at `/docs`

## Local development (recommended)

### 1) Create database once

```sql
CREATE DATABASE murshid;
```

### 2) Configure `.env`

```env
DATABASE_URL=postgresql+psycopg://postgres:YOUR_PASSWORD@localhost:5432/murshid
```

### 3) Install deps + migrate + run

```powershell
.\.venv\Scripts\activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Then open:

- Health: http://127.0.0.1:8000/health
- Swagger docs: http://127.0.0.1:8000/docs

## Alembic commands (senior workflow)

| Command | Meaning |
|---------|---------|
| `alembic revision --autogenerate -m "msg"` | Generate migration from model changes (review it!) |
| `alembic upgrade head` | Apply all pending migrations |
| `alembic downgrade -1` | Roll back one migration |
| `alembic current` | Show current DB revision |
| `alembic history` | Show migration history |

## Project layout

```text
app/
  api/routes/     # HTTP endpoints (thin)
  core/           # config + database
  models/         # SQLAlchemy tables
  schemas/        # Pydantic request/response
  services/       # business logic (from Phase 1)
  repositories/   # data access (from Phase 1)
alembic/
  versions/       # migration history (commit these)
tests/
```

## Phase roadmap

| Phase | Focus |
|------:|-------|
| 0 | Skeleton + Alembic baseline (you are here) |
| 1 | Auth + Workspaces + RBAC |
| 2 | Document ingestion |
| 3 | Basic RAG chat |
| 4 | Advanced RAG (hybrid + rerank + refusal) |
| 5 | Agents + MCP |
| 6 | Evals + cost + observability |
| 7 | Polish + demo-ready product |

## Docker (optional)

```bash
docker compose up --build
```

Remember: even in Docker, schema should come from Alembic, not app startup.
