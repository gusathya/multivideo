"""Initial schema: api_keys, links, click_events.

This Alembic revision creates the core Snapp URL Shortener tables and the
indexes required for fast slug lookups and foreign-key joins. It is executed
automatically on container startup via the entrypoint script that runs
`alembic upgrade head` before launching Uvicorn/Gunicorn.

Revision ID: 0001_initial_schema
Revises: 
Create Date: 2024-01-01 00:00:00.000000
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "api_keys",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("key_hash", sa.String(length=128), nullable=False, unique=True),
        sa.Column("owner_name", sa.String(length=255), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
    )

    op.create_table(
        "links",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("slug", sa.String(length=64), nullable=False),
        sa.Column("long_url", sa.Text(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "api_key_id",
            sa.Integer(),
            sa.ForeignKey("api_keys.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
    )
    op.create_index("ix_links_slug", "links", ["slug"], unique=True)
    op.create_index("ix_links_api_key_id", "links", ["api_key_id"], unique=False)

    op.create_table(
        "click_events",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "link_id",
            sa.Integer(),
            sa.ForeignKey("links.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "clicked_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("referrer", sa.Text(), nullable=True),
        sa.Column("user_agent", sa.Text(), nullable=True),
        sa.Column("ip_hash", sa.String(length=128), nullable=True),
    )
    op.create_index("ix_click_events_link_id", "click_events", ["link_id"], unique=False)
    op.create_index(
        "ix_click_events_clicked_at", "click_events", ["clicked_at"], unique=False
    )


def downgrade() -> None:
    op.drop_index("ix_click_events_clicked_at", table_name="click_events")
    op.drop_index("ix_click_events_link_id", table_name="click_events")
    op.drop_table("click_events")

    op.drop_index("ix_links_api_key_id", table_name="links")
    op.drop_index("ix_links_slug", table_name="links")
    op.drop_table("links")

    op.drop_table("api_keys")
