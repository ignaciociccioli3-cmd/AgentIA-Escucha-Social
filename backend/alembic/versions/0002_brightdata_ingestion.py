"""brightdata ingestion metadata

Revision ID: 0002_brightdata
Revises: 0001_initial
Create Date: 2026-05-26
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Optional, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0002_brightdata"
down_revision: Optional[str] = "0001_initial"
branch_labels: Optional[Union[str, Sequence[str]]] = None
depends_on: Optional[Union[str, Sequence[str]]] = None


def upgrade() -> None:
    op.create_table(
        "raw_snapshots",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("provider", sa.String(length=80), nullable=False),
        sa.Column("dataset_id", sa.String(length=120), nullable=False),
        sa.Column("snapshot_id", sa.String(length=180), nullable=False, unique=True),
        sa.Column("status", sa.String(length=80), nullable=False),
        sa.Column("requested_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("input_json", sa.JSON(), nullable=False),
        sa.Column("result_path", sa.Text(), nullable=True),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.add_column("posts", sa.Column("raw_provider", sa.String(length=80), nullable=True))
    op.add_column("posts", sa.Column("raw_snapshot_id", sa.String(length=160), nullable=True))
    op.add_column(
        "posts",
        sa.Column("selected_for_comment_collection", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.add_column("posts", sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("comments", sa.Column("parent_comment_id_hash", sa.String(length=96), nullable=True))
    op.add_column("comments", sa.Column("stance", sa.Text(), nullable=True))
    op.add_column("comments", sa.Column("likes_count", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("comments", sa.Column("replies_count", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("comments", sa.Column("raw_provider", sa.String(length=80), nullable=True))
    op.add_column("comments", sa.Column("raw_snapshot_id", sa.String(length=160), nullable=True))
    op.add_column("comments", sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True))
    op.create_index("ix_raw_snapshots_snapshot_id", "raw_snapshots", ["snapshot_id"])
    op.create_index("ix_posts_raw_snapshot_id", "posts", ["raw_snapshot_id"])
    op.create_index("ix_comments_raw_snapshot_id", "comments", ["raw_snapshot_id"])


def downgrade() -> None:
    op.drop_index("ix_comments_raw_snapshot_id", table_name="comments")
    op.drop_index("ix_posts_raw_snapshot_id", table_name="posts")
    op.drop_index("ix_raw_snapshots_snapshot_id", table_name="raw_snapshots")
    op.drop_column("comments", "updated_at")
    op.drop_column("comments", "raw_snapshot_id")
    op.drop_column("comments", "raw_provider")
    op.drop_column("comments", "replies_count")
    op.drop_column("comments", "likes_count")
    op.drop_column("comments", "stance")
    op.drop_column("comments", "parent_comment_id_hash")
    op.drop_column("posts", "updated_at")
    op.drop_column("posts", "selected_for_comment_collection")
    op.drop_column("posts", "raw_snapshot_id")
    op.drop_column("posts", "raw_provider")
    op.drop_table("raw_snapshots")
