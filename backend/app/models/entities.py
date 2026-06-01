from __future__ import annotations

from datetime import date, datetime
from typing import Optional

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Region(TimestampMixin, Base):
    __tablename__ = "regions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    province: Mapped[str] = mapped_column(String(160), nullable=False)
    country: Mapped[str] = mapped_column(String(160), nullable=False)
    timezone: Mapped[str] = mapped_column(String(80), nullable=False, default="America/Argentina/Buenos_Aires")
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    localities: Mapped[list["Locality"]] = relationship(back_populates="region")
    sources: Mapped[list["Source"]] = relationship(back_populates="region")

    __table_args__ = (UniqueConstraint("name", "province", "country", name="uq_region_name"),)


class Locality(TimestampMixin, Base):
    __tablename__ = "localities"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    region_id: Mapped[int] = mapped_column(ForeignKey("regions.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    aliases: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)

    region: Mapped[Region] = relationship(back_populates="localities")

    __table_args__ = (UniqueConstraint("region_id", "name", name="uq_locality_region_name"),)


class Source(TimestampMixin, Base):
    __tablename__ = "sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    region_id: Mapped[int] = mapped_column(ForeignKey("regions.id", ondelete="CASCADE"), nullable=False)
    platform: Mapped[str] = mapped_column(String(40), nullable=False)
    account_name: Mapped[str] = mapped_column(String(180), nullable=False)
    account_url: Mapped[str] = mapped_column(Text, nullable=False)
    source_type: Mapped[str] = mapped_column(String(80), nullable=False, default="local_page")
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    access_method: Mapped[str] = mapped_column(String(120), nullable=False, default="mock_or_authorized_api")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    region: Mapped[Region] = relationship(back_populates="sources")
    posts: Mapped[list["Post"]] = relationship(back_populates="source")

    __table_args__ = (UniqueConstraint("platform", "account_url", name="uq_source_platform_url"),)


class Topic(TimestampMixin, Base):
    __tablename__ = "topics"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    parent_topic_id: Mapped[Optional[int]] = mapped_column(ForeignKey("topics.id"), nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    parent: Mapped[Optional["Topic"]] = relationship(remote_side=[id])

    __table_args__ = (UniqueConstraint("name", "parent_topic_id", name="uq_topic_parent_name"),)


class Post(TimestampMixin, Base):
    __tablename__ = "posts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("sources.id", ondelete="CASCADE"), nullable=False)
    external_post_id_hash: Mapped[str] = mapped_column(String(96), nullable=False, unique=True)
    published_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    post_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    text_clean: Mapped[str] = mapped_column(Text, nullable=False)
    text_anonymized: Mapped[str] = mapped_column(Text, nullable=False)
    reactions_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    comments_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    shares_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    media_type: Mapped[str] = mapped_column(String(40), nullable=False, default="text")
    detected_topic: Mapped[Optional[str]] = mapped_column(String(160), nullable=True)
    detected_region: Mapped[Optional[str]] = mapped_column(String(160), nullable=True)
    raw_provider: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    raw_snapshot_id: Mapped[Optional[str]] = mapped_column(String(160), nullable=True)
    selected_for_comment_collection: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    source: Mapped[Source] = relationship(back_populates="posts")
    comments: Mapped[list["Comment"]] = relationship(back_populates="post")


class Comment(TimestampMixin, Base):
    __tablename__ = "comments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    post_id: Mapped[int] = mapped_column(ForeignKey("posts.id", ondelete="CASCADE"), nullable=False)
    external_comment_id_hash: Mapped[str] = mapped_column(String(96), nullable=False, unique=True)
    parent_comment_id_hash: Mapped[Optional[str]] = mapped_column(String(96), nullable=True)
    author_hash: Mapped[str] = mapped_column(String(96), nullable=False)
    published_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    text_clean: Mapped[str] = mapped_column(Text, nullable=False)
    text_anonymized: Mapped[str] = mapped_column(Text, nullable=False)
    language: Mapped[str] = mapped_column(String(16), nullable=False, default="es")
    is_spam: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_bot_like: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    locality_detected: Mapped[Optional[str]] = mapped_column(String(160), nullable=True)
    geographic_relevance: Mapped[str] = mapped_column(String(40), nullable=False, default="Media")
    geographic_relevance_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.5)
    sentiment: Mapped[str] = mapped_column(String(40), nullable=False, default="Neutral")
    emotion: Mapped[str] = mapped_column(String(80), nullable=False, default="Preocupacion")
    stance: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    likes_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    replies_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    toxicity_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    intensity_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    raw_provider: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    raw_snapshot_id: Mapped[Optional[str]] = mapped_column(String(160), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    post: Mapped[Post] = relationship(back_populates="comments")
    classifications: Mapped[list["CommentClassification"]] = relationship(back_populates="comment")


class CommentClassification(TimestampMixin, Base):
    __tablename__ = "comment_classifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    comment_id: Mapped[int] = mapped_column(ForeignKey("comments.id", ondelete="CASCADE"), nullable=False)
    topic_id: Mapped[int] = mapped_column(ForeignKey("topics.id"), nullable=False)
    subtopic_id: Mapped[Optional[int]] = mapped_column(ForeignKey("topics.id"), nullable=True)
    stance: Mapped[str] = mapped_column(Text, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    model_version: Mapped[str] = mapped_column(String(80), nullable=False)

    comment: Mapped[Comment] = relationship(back_populates="classifications")
    topic: Mapped[Topic] = relationship(foreign_keys=[topic_id])
    subtopic: Mapped[Optional[Topic]] = relationship(foreign_keys=[subtopic_id])

    __table_args__ = (UniqueConstraint("comment_id", "model_version", name="uq_comment_model_version"),)


class Driver(TimestampMixin, Base):
    __tablename__ = "drivers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    date: Mapped[date] = mapped_column(Date, nullable=False)
    region_id: Mapped[int] = mapped_column(ForeignKey("regions.id", ondelete="CASCADE"), nullable=False)
    topic_id: Mapped[int] = mapped_column(ForeignKey("topics.id"), nullable=False)
    subtopic_id: Mapped[Optional[int]] = mapped_column(ForeignKey("topics.id"), nullable=True)
    driver_title: Mapped[str] = mapped_column(String(220), nullable=False)
    driver_summary: Mapped[str] = mapped_column(Text, nullable=False)
    source_post_id: Mapped[Optional[int]] = mapped_column(ForeignKey("posts.id"), nullable=True)
    volume: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    sentiment_positive: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    sentiment_neutral: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    sentiment_negative: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    localities: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    confidence: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)

    topic: Mapped[Topic] = relationship(foreign_keys=[topic_id])
    subtopic: Mapped[Optional[Topic]] = relationship(foreign_keys=[subtopic_id])
    source_post: Mapped[Optional[Post]] = relationship()


class DailyMetric(TimestampMixin, Base):
    __tablename__ = "daily_metrics"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    date: Mapped[date] = mapped_column(Date, nullable=False)
    region_id: Mapped[int] = mapped_column(ForeignKey("regions.id", ondelete="CASCADE"), nullable=False)
    source_id: Mapped[Optional[int]] = mapped_column(ForeignKey("sources.id"), nullable=True)
    topic_id: Mapped[Optional[int]] = mapped_column(ForeignKey("topics.id"), nullable=True)
    subtopic_id: Mapped[Optional[int]] = mapped_column(ForeignKey("topics.id"), nullable=True)
    locality_id: Mapped[Optional[int]] = mapped_column(ForeignKey("localities.id"), nullable=True)
    comments_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    unique_authors_estimated: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    positive_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    neutral_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    negative_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    high_intensity_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    local_relevance_high_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    local_relevance_medium_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    local_relevance_low_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    __table_args__ = (
        UniqueConstraint(
            "date",
            "region_id",
            "source_id",
            "topic_id",
            "subtopic_id",
            "locality_id",
            name="uq_daily_metric_grain",
        ),
    )


class SurveyRespondent(TimestampMixin, Base):
    __tablename__ = "survey_respondents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    region_id: Mapped[int] = mapped_column(ForeignKey("regions.id", ondelete="CASCADE"), nullable=False)
    age_range: Mapped[str] = mapped_column(String(40), nullable=False, default="unavailable")
    gender: Mapped[str] = mapped_column(String(40), nullable=False, default="unknown")
    locality_id: Mapped[Optional[int]] = mapped_column(ForeignKey("localities.id"), nullable=True)
    consent_version: Mapped[str] = mapped_column(String(80), nullable=False)


class SurveyAnswer(TimestampMixin, Base):
    __tablename__ = "survey_answers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    respondent_id: Mapped[int] = mapped_column(
        ForeignKey("survey_respondents.id", ondelete="CASCADE"), nullable=False
    )
    topic_id: Mapped[int] = mapped_column(ForeignKey("topics.id"), nullable=False)
    answer_value: Mapped[str] = mapped_column(Text, nullable=False)
    sentiment: Mapped[str] = mapped_column(String(40), nullable=False, default="Neutral")


class RawSnapshot(TimestampMixin, Base):
    __tablename__ = "raw_snapshots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    provider: Mapped[str] = mapped_column(String(80), nullable=False)
    dataset_id: Mapped[str] = mapped_column(String(120), nullable=False)
    snapshot_id: Mapped[str] = mapped_column(String(180), nullable=False, unique=True)
    status: Mapped[str] = mapped_column(String(80), nullable=False, default="requested")
    requested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    input_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    result_path: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
