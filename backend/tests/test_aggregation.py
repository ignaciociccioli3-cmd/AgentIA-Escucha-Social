from datetime import date

from app.aggregation.counters import CommentMetricRecord, aggregate_comment_records


def test_aggregate_comment_records_counts_sentiment_authors_and_relevance() -> None:
    records = [
        CommentMetricRecord(
            date=date(2026, 5, 26),
            region_id=1,
            source_id=1,
            topic_id=10,
            subtopic_id=11,
            locality_id=2,
            author_hash="a",
            sentiment="Negativo",
            intensity_score=0.8,
            geographic_relevance="Alta",
        ),
        CommentMetricRecord(
            date=date(2026, 5, 26),
            region_id=1,
            source_id=1,
            topic_id=10,
            subtopic_id=11,
            locality_id=2,
            author_hash="a",
            sentiment="Neutral",
            intensity_score=0.2,
            geographic_relevance="Media",
        ),
        CommentMetricRecord(
            date=date(2026, 5, 26),
            region_id=1,
            source_id=1,
            topic_id=10,
            subtopic_id=11,
            locality_id=2,
            author_hash="b",
            sentiment="Positivo",
            intensity_score=0.1,
            geographic_relevance="Baja",
        ),
    ]

    [metric] = aggregate_comment_records(records)

    assert metric.comments_count == 3
    assert metric.unique_authors_estimated == 2
    assert metric.positive_count == 1
    assert metric.neutral_count == 1
    assert metric.negative_count == 1
    assert metric.high_intensity_count == 1
    assert metric.local_relevance_high_count == 1
    assert metric.local_relevance_medium_count == 1
    assert metric.local_relevance_low_count == 1

