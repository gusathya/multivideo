"""Create api_keys and request_logs tables for auth and audit trail.

Revision ID: 0001_create_api_keys_and_request_logs
Revises: None
"""
from typing import List

import sqlalchemy as sa
from alembic import op

revision = "0001_create_api_keys_and_request_logs"
down_revision = None
branch_labels = None
depends_on = None

API_KEY_STATUSES = ("active", "revoked", "expired")
RATE_LIMIT_TIERS = ("free", "standard", "premium", "enterprise")


def validate_api_key_status(status: str) -> str:
    if status not in API_KEY_STATUSES:
        raise ValueError(f"invalid api key status: {status!r}")
    return status


def validate_rate_limit_tier(tier: str) -> str:
    if tier not in RATE_LIMIT_TIERS:
        raise ValueError(f"invalid rate limit tier: {tier!r}")
    return tier


def get_api_keys_columns() -> List[sa.Column]:
    return [
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("key_hash", sa.String(128), nullable=False, unique=True),
        sa.Column("key_prefix", sa.String(12), nullable=False),
        sa.Column("owner_email", sa.String(255), nullable=False),
        sa.Column(
            "status",
            sa.Enum(*API_KEY_STATUSES, name="api_key_status"),
            nullable=False,
            server_default="active",
        ),
        sa.Column(
            "rate_limit_tier",
            sa.Enum(*RATE_LIMIT_TIERS, name="rate_limit_tier"),
            nullable=False,
            server_default="free",
        ),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_used_at", sa.DateTime(timezone=True), nullable=True),
    ]


def get_request_logs_columns() -> List[sa.Column]:
    return [
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("api_key_id", sa.String(64), sa.ForeignKey("api_keys.id"), nullable=False),
        sa.Column("requested_url", sa.String(2048), nullable=False),
        sa.Column("http_method", sa.String(10), nullable=False, server_default="POST"),
        sa.Column("status_code", sa.Integer, nullable=False),
        sa.Column("response_time_ms", sa.Integer, nullable=False),
        sa.Column("risk_label", sa.String(20), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    ]


def upgrade() -> None:
    op.create_table("api_keys", *get_api_keys_columns())
    op.create_index("ix_api_keys_key_hash", "api_keys", ["key_hash"], unique=True)
    op.create_table("request_logs", *get_request_logs_columns())
    op.create_index("ix_request_logs_api_key_id", "request_logs", ["api_key_id"])
    op.create_index("ix_request_logs_created_at", "request_logs", ["created_at"])


def downgrade() -> None:
    op.drop_index("ix_request_logs_created_at", table_name="request_logs")
    op.drop_index("ix_request_logs_api_key_id", table_name="request_logs")
    op.drop_table("request_logs")
    op.drop_index("ix_api_keys_key_hash", table_name="api_keys")
    op.drop_table("api_keys")
    op.execute("DROP TYPE IF EXISTS rate_limit_tier")
    op.execute("DROP TYPE IF EXISTS api_key_status")
