from __future__ import annotations

from datetime import date, datetime
from typing import Optional, Union

from pydantic import BaseModel, ConfigDict, Field


class RegionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    province: str
    country: str
    timezone: str
    active: bool


class SourceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    region_id: int
    platform: str
    account_name: str
    account_url: str
    source_type: str
    active: bool
    access_method: str


class SourceCreate(BaseModel):
    region_id: int
    platform: str = Field(pattern="^(facebook|instagram|csv|provider)$")
    account_name: str
    account_url: str
    source_type: str = "local_page"
    active: bool = True
    access_method: str = "authorized_api_pending"


class PipelineRunOut(BaseModel):
    region_id: int
    posts_seen: int
    posts_created: int
    comments_seen: int
    comments_created: int
    metrics_created: int
    drivers_created: int


class SummaryOut(BaseModel):
    region_id: int
    from_date: date
    to_date: date
    posts_analyzed: int
    comments_analyzed: int
    active_sources: int
    top_topic: Optional[str]
    fastest_growing_topic: Optional[str]
    overall_sentiment: dict[str, Union[int, float, str]]
    main_driver: Optional[dict]
    privacy_threshold: int


class TopicMetricOut(BaseModel):
    topic_id: int
    topic: str
    comments_count: int
    share: float
    variation_vs_previous: float
    dominant_sentiment: str


class SubtopicMetricOut(BaseModel):
    subtopic_id: Optional[int]
    subtopic: str
    comments_count: int
    sentiment: dict[str, int]
    top_stances: list[str]
    representative_comments: list[str]


class DriverOut(BaseModel):
    id: int
    date: date
    driver_title: str
    topic: str
    subtopic: Optional[str]
    summary: str
    source_post_id: Optional[int]
    source_post_url: Optional[str]
    comments_count: int
    sentiment_distribution: dict[str, float]
    localities: list[str]
    confidence: float


class SentimentTopicOut(BaseModel):
    topic_id: int
    topic: str
    positive: int
    neutral: int
    negative: int


class LocalityMetricOut(BaseModel):
    locality_id: Optional[int]
    locality: str
    comments_count: int
    by_topic: dict[str, int]
    relevance: dict[str, int]


class SourcePerformanceOut(BaseModel):
    source_id: int
    source: str
    platform: str
    comments_count: int
    topics: dict[str, int]
    drivers_count: int


class CsvImportOut(BaseModel):
    imported_at: datetime
    result: PipelineRunOut
