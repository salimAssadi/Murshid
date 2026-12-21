"""Aggregate v1 routers.

Public paths stay unprefixed (`/auth`, `/workspaces`, `/health`) so the
Next.js BFF contract does not change. The folder layout matches a versioned
FastAPI agent backend.
"""

from fastapi import APIRouter

from app.api.v1 import (
    agent,
    auth,
    conversations,
    documents,
    health,
    llm_settings,
    mcp,
    usage,
    workspaces,
)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(workspaces.router)
api_router.include_router(documents.router)
api_router.include_router(conversations.router)
api_router.include_router(llm_settings.router)
api_router.include_router(agent.router)
api_router.include_router(mcp.router)
api_router.include_router(usage.router)
