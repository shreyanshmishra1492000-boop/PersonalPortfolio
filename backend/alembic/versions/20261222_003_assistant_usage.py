"""Add aggregate AI assistant rate and usage counters.

Revision ID: 20261222_003
Revises: 20261222_002
Create Date: 2026-12-22
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "20261222_003"
down_revision: Union[str, None] = "20261222_002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "assistant_rate_limits",
        sa.Column("key_hash", sa.String(length=64), primary_key=True),
        sa.Column("window_started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("request_count", sa.Integer(), nullable=False, server_default="0"),
    )
    op.create_index(
        "ix_assistant_rate_limits_window_started_at",
        "assistant_rate_limits",
        ["window_started_at"],
    )
    op.create_table(
        "assistant_daily_usage",
        sa.Column("usage_date", sa.Date(), primary_key=True),
        sa.Column("request_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("prompt_tokens", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("completion_tokens", sa.Integer(), nullable=False, server_default="0"),
    )


def downgrade() -> None:
    op.drop_table("assistant_daily_usage")
    op.drop_index(
        "ix_assistant_rate_limits_window_started_at",
        table_name="assistant_rate_limits",
    )
    op.drop_table("assistant_rate_limits")
