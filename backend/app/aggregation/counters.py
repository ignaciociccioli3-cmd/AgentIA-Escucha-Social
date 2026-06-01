from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date
from typing import Optional


@dataclass(frozen=True)
class CommentMetricRecord:
    date: date
    region_id: int
    source_id: Optional[int]
    topic_id: Optional[int]
    subtopic_id: Optional[int]
    locality_id: Optional[int]
    author_hash: str
    sentiment: str
    intensity_score: float
    geographic_relevance: str


@dataclass
class AggregatedMetric:
    date: date
    region_id: int
    source_id: Optional[int]
    topic_id: Optional[int]
    subtopic_id: Optional[int]
    locality_id: Optional[int]
    comments_count: int = 0
    authors: set[str] = field(default_factory=set)
    positive_count: int = 0
    neutral_count: int = 0
    negative_count: int = 0
    high_intensity_count: int = 0
    local_relevance_high_count: int = 0
    local_relevance_medium_count: int = 0
    local_relevance_low_count: int = 0

    @property
    def unique_authors_estimated(self) -> int:
        return len(self.authors)


def aggregate_comment_records(records: list[CommentMetricRecord]) -> list[AggregatedMetric]:
    buckets: dict[tuple, AggregatedMetric] = {}
    for record in records:
        key = (
            record.date,
            record.region_id,
            record.source_id,
            record.topic_id,
            record.subtopic_id,
            record.locality_id,
        )
        metric = buckets.setdefault(
            key,
            AggregatedMetric(
                date=record.date,
                region_id=record.region_id,
                source_id=record.source_id,
                topic_id=record.topic_id,
                subtopic_id=record.subtopic_id,
                locality_id=record.locality_id,
            ),
        )
        metric.comments_count += 1
        metric.authors.add(record.author_hash)
        sentiment = record.sentiment.lower()
        if sentiment in {"positivo", "positive"}:
            metric.positive_count += 1
        elif sentiment in {"negativo", "negative"}:
            metric.negative_count += 1
        else:
            metric.neutral_count += 1
        if record.intensity_score >= 0.7:
            metric.high_intensity_count += 1
        relevance = record.geographic_relevance.lower()
        if relevance == "alta":
            metric.local_relevance_high_count += 1
        elif relevance == "baja":
            metric.local_relevance_low_count += 1
        elif relevance == "media":
            metric.local_relevance_medium_count += 1

    return list(buckets.values())


def distribution(values: list[str]) -> dict[str, float]:
    total = len(values)
    if total == 0:
        return {}
    counts: dict[str, int] = defaultdict(int)
    for value in values:
        counts[value] += 1
    return {key: round(count / total, 4) for key, count in counts.items()}
