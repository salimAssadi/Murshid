"""Conversation + Knowledge Plane ask endpoints."""

import json

from fastapi import APIRouter, Depends, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.chat import (
    AskRequest,
    AskResponse,
    ConversationCreateRequest,
    ConversationResponse,
    MessageResponse,
    RetrievalTraceResponse,
)
from app.services.rag_service import RagService

router = APIRouter(
    prefix="/workspaces/{workspace_id}/conversations",
    tags=["conversations"],
)


@router.post("", response_model=ConversationResponse, status_code=status.HTTP_201_CREATED)
def create_conversation(
    workspace_id: int,
    payload: ConversationCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ConversationResponse:
    return RagService(db).create_conversation(
        current_user,
        workspace_id,
        title=payload.title,
    )


@router.get("", response_model=list[ConversationResponse])
def list_conversations(
    workspace_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ConversationResponse]:
    return RagService(db).list_conversations(current_user, workspace_id)


@router.get("/{conversation_id}/messages", response_model=list[MessageResponse])
def list_messages(
    workspace_id: int,
    conversation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[MessageResponse]:
    return RagService(db).list_messages(current_user, workspace_id, conversation_id)


@router.post(
    "/{conversation_id}/messages",
    response_model=AskResponse,
    status_code=status.HTTP_201_CREATED,
)
def ask_question(
    workspace_id: int,
    conversation_id: int,
    payload: AskRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AskResponse:
    return RagService(db).ask(current_user, workspace_id, conversation_id, payload)


@router.post("/{conversation_id}/messages/stream")
def ask_question_stream(
    workspace_id: int,
    conversation_id: int,
    payload: AskRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StreamingResponse:
    result = RagService(db).ask(current_user, workspace_id, conversation_id, payload)

    def events():
        yield _sse("route", {"route": result.route})
        for item in result.tool_trace:
            yield _sse("tool", item.model_dump())
        if result.pending_approval is not None:
            yield _sse("approval", result.pending_approval.model_dump())
        yield _sse("answer", result.model_dump())

    return StreamingResponse(events(), media_type="text/event-stream")


@router.get(
    "/{conversation_id}/messages/{message_id}/retrieval",
    response_model=RetrievalTraceResponse,
)
def get_retrieval_trace(
    workspace_id: int,
    conversation_id: int,
    message_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RetrievalTraceResponse:
    return RagService(db).get_retrieval_trace(
        current_user,
        workspace_id,
        conversation_id,
        message_id,
    )


def _sse(event: str, payload: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(payload, default=str)}\n\n"
