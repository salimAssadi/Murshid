"""phase5: store-backed agent artifacts, approvals, tickets, and message traces

Revision ID: 0007_phase5
Revises: 0006_phase4
Create Date: 2026-12-20 00:36:00
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0007_phase5"
down_revision: Union[str, Sequence[str], None] = "0006_phase4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("messages", sa.Column("route", sa.String(length=32), nullable=True))
    op.add_column("messages", sa.Column("tool_trace", postgresql.JSONB(), nullable=True))
    op.add_column(
        "messages",
        sa.Column("pending_approval", postgresql.JSONB(), nullable=True),
    )
    op.add_column(
        "messages",
        sa.Column(
            "step_limit_reached",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
    )

    op.create_table(
        "tool_approvals",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("workspace_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("conversation_id", sa.Integer(), nullable=False),
        sa.Column("thread_id", sa.String(length=255), nullable=False),
        sa.Column("tool_name", sa.String(length=120), nullable=False),
        sa.Column("payload", postgresql.JSONB(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["conversation_id"], ["conversations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["workspace_id"], ["workspaces.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_tool_approvals_workspace_id", "tool_approvals", ["workspace_id"])
    op.create_index("ix_tool_approvals_user_id", "tool_approvals", ["user_id"])
    op.create_index("ix_tool_approvals_conversation_id", "tool_approvals", ["conversation_id"])
    op.create_index("ix_tool_approvals_thread_id", "tool_approvals", ["thread_id"])
    op.create_index("ix_tool_approvals_status", "tool_approvals", ["status"])

    op.create_table(
        "internal_tickets",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("workspace_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("conversation_id", sa.Integer(), nullable=True),
        sa.Column("approval_id", sa.Integer(), nullable=True),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["approval_id"], ["tool_approvals.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["conversation_id"], ["conversations.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["workspace_id"], ["workspaces.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("approval_id", name="uq_internal_tickets_approval_id"),
    )
    op.create_index("ix_internal_tickets_workspace_id", "internal_tickets", ["workspace_id"])
    op.create_index("ix_internal_tickets_user_id", "internal_tickets", ["user_id"])

    op.create_table(
        "tool_audit_logs",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("workspace_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("conversation_id", sa.Integer(), nullable=True),
        sa.Column("tool_name", sa.String(length=120), nullable=False),
        sa.Column("arguments", postgresql.JSONB(), nullable=True),
        sa.Column("result", postgresql.JSONB(), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["conversation_id"], ["conversations.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["workspace_id"], ["workspaces.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_tool_audit_logs_workspace_id", "tool_audit_logs", ["workspace_id"])
    op.create_index("ix_tool_audit_logs_user_id", "tool_audit_logs", ["user_id"])
    op.create_index("ix_tool_audit_logs_tool_name", "tool_audit_logs", ["tool_name"])


def downgrade() -> None:
    op.drop_index("ix_tool_audit_logs_tool_name", table_name="tool_audit_logs")
    op.drop_index("ix_tool_audit_logs_user_id", table_name="tool_audit_logs")
    op.drop_index("ix_tool_audit_logs_workspace_id", table_name="tool_audit_logs")
    op.drop_table("tool_audit_logs")
    op.drop_index("ix_internal_tickets_user_id", table_name="internal_tickets")
    op.drop_index("ix_internal_tickets_workspace_id", table_name="internal_tickets")
    op.drop_table("internal_tickets")
    op.drop_index("ix_tool_approvals_status", table_name="tool_approvals")
    op.drop_index("ix_tool_approvals_thread_id", table_name="tool_approvals")
    op.drop_index("ix_tool_approvals_conversation_id", table_name="tool_approvals")
    op.drop_index("ix_tool_approvals_user_id", table_name="tool_approvals")
    op.drop_index("ix_tool_approvals_workspace_id", table_name="tool_approvals")
    op.drop_table("tool_approvals")
    op.drop_column("messages", "step_limit_reached")
    op.drop_column("messages", "pending_approval")
    op.drop_column("messages", "tool_trace")
    op.drop_column("messages", "route")
