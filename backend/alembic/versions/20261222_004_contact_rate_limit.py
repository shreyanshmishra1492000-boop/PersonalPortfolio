"""Add database-backed contact submission rate limits.

Revision ID: 20261222_004
Revises: 20261222_003
Create Date: 2026-12-22
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "20261222_004"
down_revision: Union[str, None] = "20261222_003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "contact_rate_limits",
        sa.Column("key_hash", sa.String(length=64), primary_key=True),
        sa.Column("window_started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("request_count", sa.Integer(), nullable=False, server_default="0"),
    )
    op.create_index(
        "ix_contact_rate_limits_window_started_at",
        "contact_rate_limits",
        ["window_started_at"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_contact_rate_limits_window_started_at",
        table_name="contact_rate_limits",
    )
    op.drop_table("contact_rate_limits")
