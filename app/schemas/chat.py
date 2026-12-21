"""Chat / RAG API contracts."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ConversationCreateRequest(BaseModel):
    title: str = Field(default="New conversation", max_length=255)


class ConversationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    workspace_id: int
    user_id: int
    title: str
    created_at: datetime
    updated_at: datetime


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=4000)


class CitationResponse(BaseModel):
    chunk_id: int
    document_id: int
    filename: str
    page_number: int | None = None
    snippet: str
    score: float | None = None
    dense_score: float | None = None
    sparse_score: float | None = None


class RetrievalCandidate(BaseModel):
    chunk_id: int
    document_id: int
    filename: str
    page_number: int | None = None
    snippet: str
    dense_score: float | None = None
    sparse_score: float | None = None
    rrf_score: float
    rerank_score: float
    lexical_overlap: float


class RetrievalTraceResponse(BaseModel):
    original_query: str
    rewritten_query: str
    decision: str
    candidates: list[RetrievalCandidate]


class MessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    conversation_id: int
    role: str
    content: str
    citations: list[dict[str, Any]] | None = None
    refused: bool = False
    retrieval_trace: dict[str, Any] | None = None
    route: str | None = None
    tool_trace: list[dict[str, Any]] | None = None
    pending_approval: dict[str, Any] | None = None
    step_limit_reached: bool = False
    model: str | None = None
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    total_tokens: int | None = None
    latency_ms: int | None = None
    estimated_cost_usd: float | None = None
    created_at: datetime


class ToolTraceItem(BaseModel):
    name: str
    arguments: dict[str, Any] | None = None
    workspace_id: int | None = None
    ok: bool | None = None
    content: str | None = None


class PendingApprovalResponse(BaseModel):
    id: int
    tool_name: str
    status: str = "pending"
    payload: dict[str, Any] | None = None


class AskResponse(BaseModel):
    conversation_id: int
    message: MessageResponse
    citations: list[CitationResponse]
    refused: bool = False
    retrieval: RetrievalTraceResponse | None = None
    route: str | None = None
    tool_trace: list[ToolTraceItem] = []
    pending_approval: PendingApprovalResponse | None = None
    step_limit_reached: bool = False


class TicketResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    workspace_id: int
    user_id: int
    conversation_id: int | None = None
    approval_id: int | None = None
    title: str
    body: str
    status: str
    created_at: datetime


class ApprovalDecisionResponse(BaseModel):
    id: int
    status: str
    tool_name: str
    ticket: TicketResponse | None = None
    message: MessageResponse | None = None

