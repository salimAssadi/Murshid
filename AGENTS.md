# AGENTS.md — Murshid

Project guide for coding agents. Read this before changing code.

Murshid is an enterprise knowledge copilot: FastAPI + LangGraph backend at the repo root, Next.js BFF/dashboard in `frontend/`.

## Read first

- [`README.md`](./README.md) — setup, ports, current phase
- [`PHASES.md`](./PHASES.md) — product roadmap and definition of done
- [`frontend/AGENTS.md`](./frontend/AGENTS.md) — frontend stack, folder layout, and UI conventions
- [`frontend/CLAUDE.md`](./frontend/CLAUDE.md) — short frontend rules

## Layout

```text
app/                 FastAPI backend (api/v1, services, repositories, LangGraph)
frontend/            Next.js dashboard and BFF
.agents/skills/      Backend / LangChain skills
frontend/.agents/skills/  Frontend skills, scoped to frontend/
```

Backend layers: routes → services → repositories. Keep HTTP handlers thin. Do not put business logic in route modules.

## Skills

Canonical skill folders contain `SKILL.md`. Agents discover them automatically. Do not copy skill text into this file.

| Area | Location | Skills |
| --- | --- | --- |
| Backend | `.agents/skills/` | `langchain-build-agent`, `langchain-agent-tracing`, `langchain-agent-experiments`, `langchain-agent-monitoring`, `langchain-eval-engineering`, `langchain-managed-agents` |
| Frontend | `frontend/.agents/skills/` | `kiranism-shadcn-dashboard`, `next-best-practices`, `shadcn`, `tanstack-query`, `tanstack-form`, `vercel-react-best-practices`, `vercel-composition-patterns`, `web-design-guidelines` |

Edit skills only under `.agents/skills/` and `frontend/.agents/skills/`. Do not keep a second copy in `.claude/skills/`.

Lockfiles: `skills-lock.json` (backend), `frontend/skills-lock.json` (frontend).

When working on backend Python, LangGraph, RAG, tracing, or evals, use the backend skills. When working on the dashboard, forms, tables, or Next.js UI, use the frontend skills.

## Safety

- Never commit `.env` or secrets
- Keep workspace isolation on every data path
- Add or update tests with behavior changes
