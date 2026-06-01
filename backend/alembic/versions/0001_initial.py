"""initial schema

Revision ID: 0001_initial
Revises:
Create Date: 2026-05-26
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Optional, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0001_initial"
down_revision: Optional[str] = None
branch_labels: Optional[Union[str, Sequence[str]]] = None
depends_on: Optional[Union[str, Sequence[str]]] = None


def upgrade() -> None:
    op.create_table(
        "regions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("province", sa.String(length=160), nullable=False),
        sa.Column("country", sa.String(length=160), nullable=False),
        sa.Column("timezone", sa.String(length=80), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("name", "province", "country", name="uq_region_name"),
    )
    op.create_table(
        "topics",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("parent_topic_id", sa.Integer(), sa.ForeignKey("topics.id"), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("name", "parent_topic_id", name="uq_topic_parent_name"),
    )
    op.create_table(
        "localities",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("region_id", sa.Integer(), sa.ForeignKey("regions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("aliases", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("region_id", "name", name="uq_locality_region_name"),
    )
    op.create_table(
        "sources",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("region_id", sa.Integer(), sa.ForeignKey("regions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("platform", sa.String(length=40), nullable=False),
        sa.Column("account_name", sa.String(length=180), nullable=False),
        sa.Column("account_url", sa.Text(), nullable=False),
        sa.Column("source_type", sa.String(length=80), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False),
        sa.Column("access_method", sa.String(length=120), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("platform", "account_url", name="uq_source_platform_url"),
    )
    op.create_table(
        "survey_respondents",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("region_id", sa.Integer(), sa.ForeignKey("regions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("age_range", sa.String(length=40), nullable=False),
        sa.Column("gender", sa.String(length=40), nullable=False),
        sa.Column("locality_id", sa.Integer(), sa.ForeignKey("localities.id"), nullable=True),
        sa.Column("consent_version", sa.String(length=80), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_table(
        "posts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("source_id", sa.Integer(), sa.ForeignKey("sources.id", ondelete="CASCADE"), nullable=False),
        sa.Column("external_post_id_hash", sa.String(length=96), nullable=False, unique=True),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("post_url", sa.Text(), nullable=True),
        sa.Column("text_clean", sa.Text(), nullable=False),
        sa.Column("text_anonymized", sa.Text(), nullable=False),
        sa.Column("reactions_count", sa.Integer(), nullable=False),
        sa.Column("comments_count", sa.Integer(), nullable=False),
        sa.Column("shares_count", sa.Integer(), nullable=False),
        sa.Column("media_type", sa.String(length=40), nullable=False),
        sa.Column("detected_topic", sa.String(length=160), nullable=True),
        sa.Column("detected_region", sa.String(length=160), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_table(
        "daily_metrics",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("region_id", sa.Integer(), sa.ForeignKey("regions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("source_id", sa.Integer(), sa.ForeignKey("sources.id"), nullable=True),
        sa.Column("topic_id", sa.Integer(), sa.ForeignKey("topics.id"), nullable=True),
        sa.Column("subtopic_id", sa.Integer(), sa.ForeignKey("topics.id"), nullable=True),
        sa.Column("locality_id", sa.Integer(), sa.ForeignKey("localities.id"), nullable=True),
        sa.Column("comments_count", sa.Integer(), nullable=False),
        sa.Column("unique_authors_estimated", sa.Integer(), nullable=False),
        sa.Column("positive_count", sa.Integer(), nullable=False),
        sa.Column("neutral_count", sa.Integer(), nullable=False),
        sa.Column("negative_count", sa.Integer(), nullable=False),
        sa.Column("high_intensity_count", sa.Integer(), nullable=False),
        sa.Column("local_relevance_high_count", sa.Integer(), nullable=False),
        sa.Column("local_relevance_medium_count", sa.Integer(), nullable=False),
        sa.Column("local_relevance_low_count", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint(
            "date",
            "region_id",
            "source_id",
            "topic_id",
            "subtopic_id",
            "locality_id",
            name="uq_daily_metric_grain",
        ),
    )
    op.create_table(
        "comments",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("post_id", sa.Integer(), sa.ForeignKey("posts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("external_comment_id_hash", sa.String(length=96), nullable=False, unique=True),
        sa.Column("author_hash", sa.String(length=96), nullable=False),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("text_clean", sa.Text(), nullable=False),
        sa.Column("text_anonymized", sa.Text(), nullable=False),
        sa.Column("language", sa.String(length=16), nullable=False),
        sa.Column("is_spam", sa.Boolean(), nullable=False),
        sa.Column("is_bot_like", sa.Boolean(), nullable=False),
        sa.Column("locality_detected", sa.String(length=160), nullable=True),
        sa.Column("geographic_relevance", sa.String(length=40), nullable=False),
        sa.Column("geographic_relevance_score", sa.Float(), nullable=False),
        sa.Column("sentiment", sa.String(length=40), nullable=False),
        sa.Column("emotion", sa.String(length=80), nullable=False),
        sa.Column("toxicity_score", sa.Float(), nullable=False),
        sa.Column("intensity_score", sa.Float(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_table(
        "comment_classifications",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("comment_id", sa.Integer(), sa.ForeignKey("comments.id", ondelete="CASCADE"), nullable=False),
        sa.Column("topic_id", sa.Integer(), sa.ForeignKey("topics.id"), nullable=False),
        sa.Column("subtopic_id", sa.Integer(), sa.ForeignKey("topics.id"), nullable=True),
        sa.Column("stance", sa.Text(), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("model_version", sa.String(length=80), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("comment_id", "model_version", name="uq_comment_model_version"),
    )
    op.create_table(
        "drivers",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("region_id", sa.Integer(), sa.ForeignKey("regions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("topic_id", sa.Integer(), sa.ForeignKey("topics.id"), nullable=False),
        sa.Column("subtopic_id", sa.Integer(), sa.ForeignKey("topics.id"), nullable=True),
        sa.Column("driver_title", sa.String(length=220), nullable=False),
        sa.Column("driver_summary", sa.Text(), nullable=False),
        sa.Column("source_post_id", sa.Integer(), sa.ForeignKey("posts.id"), nullable=True),
        sa.Column("volume", sa.Integer(), nullable=False),
        sa.Column("sentiment_positive", sa.Float(), nullable=False),
        sa.Column("sentiment_neutral", sa.Float(), nullable=False),
        sa.Column("sentiment_negative", sa.Float(), nullable=False),
        sa.Column("localities", sa.JSON(), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_table(
        "survey_answers",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "respondent_id",
            sa.Integer(),
            sa.ForeignKey("survey_respondents.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("topic_id", sa.Integer(), sa.ForeignKey("topics.id"), nullable=False),
        sa.Column("answer_value", sa.Text(), nullable=False),
        sa.Column("sentiment", sa.String(length=40), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_index("ix_comments_published_at", "comments", ["published_at"])
    op.create_index("ix_posts_published_at", "posts", ["published_at"])
    op.create_index("ix_daily_metrics_date_region", "daily_metrics", ["date", "region_id"])
    op.create_index("ix_drivers_date_region", "drivers", ["date", "region_id"])


def downgrade() -> None:
    op.drop_index("ix_drivers_date_region", table_name="drivers")
    op.drop_index("ix_daily_metrics_date_region", table_name="daily_metrics")
    op.drop_index("ix_posts_published_at", table_name="posts")
    op.drop_index("ix_comments_published_at", table_name="comments")
    op.drop_table("survey_answers")
    op.drop_table("drivers")
    op.drop_table("comment_classifications")
    op.drop_table("comments")
    op.drop_table("daily_metrics")
    op.drop_table("posts")
    op.drop_table("survey_respondents")
    op.drop_table("sources")
    op.drop_table("localities")
    op.drop_table("topics")
    op.drop_table("regions")
