from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.aggregation.counters import CommentMetricRecord, aggregate_comment_records
from app.models import Comment, CommentClassification, DailyMetric, Locality, Post, Source


def rebuild_daily_metrics(session: Session, region_id: int) -> int:
    session.execute(delete(DailyMetric).where(DailyMetric.region_id == region_id))

    locality_by_name = {
        locality.name: locality.id
        for locality in session.scalars(select(Locality).where(Locality.region_id == region_id)).all()
    }

    rows = session.execute(
        select(Comment, CommentClassification, Post, Source)
        .join(CommentClassification, CommentClassification.comment_id == Comment.id)
        .join(Post, Post.id == Comment.post_id)
        .join(Source, Source.id == Post.source_id)
        .where(Source.region_id == region_id, Comment.is_spam.is_(False))
    ).all()

    records = [
        CommentMetricRecord(
            date=comment.published_at.date(),
            region_id=region_id,
            source_id=source.id,
            topic_id=classification.topic_id,
            subtopic_id=classification.subtopic_id,
            locality_id=locality_by_name.get(comment.locality_detected or ""),
            author_hash=comment.author_hash,
            sentiment=comment.sentiment,
            intensity_score=comment.intensity_score,
            geographic_relevance=comment.geographic_relevance,
        )
        for comment, classification, _post, source in rows
    ]

    metrics = aggregate_comment_records(records)
    for metric in metrics:
        session.add(
            DailyMetric(
                date=metric.date,
                region_id=metric.region_id,
                source_id=metric.source_id,
                topic_id=metric.topic_id,
                subtopic_id=metric.subtopic_id,
                locality_id=metric.locality_id,
                comments_count=metric.comments_count,
                unique_authors_estimated=metric.unique_authors_estimated,
                positive_count=metric.positive_count,
                neutral_count=metric.neutral_count,
                negative_count=metric.negative_count,
                high_intensity_count=metric.high_intensity_count,
                local_relevance_high_count=metric.local_relevance_high_count,
                local_relevance_medium_count=metric.local_relevance_medium_count,
                local_relevance_low_count=metric.local_relevance_low_count,
            )
        )
    session.flush()
    return len(metrics)

