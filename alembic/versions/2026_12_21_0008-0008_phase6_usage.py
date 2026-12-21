"""phase6: estimated message cost and optional daily workspace budget

Revision ID: 0008_phase6
Revises: 0007_phase5
Create Date: 2026-12-21 00:08:00
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0008_phase6"
down_revision: Union[str, Sequence[str], None] = "0007_phase5"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "messages",
        sa.Column("estimated_cost_usd", sa.Numeric(12, 6), nullable=True),
    )
    op.add_column(
        "workspace_llm_settings",
        sa.Column("daily_budget_usd", sa.Numeric(12, 6), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("workspace_llm_settings", "daily_budget_usd")
    op.drop_column("messages", "estimated_cost_usd")
