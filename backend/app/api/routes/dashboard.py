from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date, datetime, time, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_session
from app.models import (
    Comment,
    CommentClassification,
    DailyMetric,
    Driver,
    Locality,
    Post,
    Region,
    Source,
    Topic,
)
from app.schemas.api import (
    DriverOut,
    LocalityMetricOut,
    RegionOut,
    SentimentTopicOut,
    SourceOut,
    SourcePerformanceOut,
    SubtopicMetricOut,
    SummaryOut,
    TopicMetricOut,
)

router = APIRouter(tags=["dashboard"])


@router.get("/regions", response_model=list[RegionOut])
def list_regions(session: Session = Depends(get_session)) -> list[Region]:
    return list(session.scalars(select(Region).where(Region.active.is_(True)).order_by(Region.name)).all())


@router.get("/regions/{region_id}/sources", response_model=list[SourceOut])
def list_region_sources(region_id: int, session: Session = Depends(get_session)) -> list[Source]:
    return list(
        session.scalars(
            select(Source).where(Source.region_id == region_id, Source.active.is_(True)).order_by(Source.account_name)
        ).all()
    )


@router.get("/regions/{region_id}/summary", response_model=SummaryOut)
def region_summary(
    region_id: int,
    from_date: Optional[date] = Query(default=None, alias="from"),
    to_date: Optional[date] = Query(default=None, alias="to"),
    session: Session = Depends(get_session),
) -> SummaryOut:
    start, end = _period(session, region_id, from_date, to_date)
    previous_start, previous_end = _previous_period(start, end)
    topic_rows = _topic_counts(session, region_id, start, end)
    previous_topic_rows = _topic_counts(session, region_id, previous_start, previous_end)
    previous_counts = {row["topic_id"]: row["comments_count"] for row in previous_topic_rows}

    top_topic = topic_rows[0]["topic"] if topic_rows else None
    fastest = None
    if topic_rows:
        fastest = max(
            topic_rows,
            key=lambda row: _variation(row["comments_count"], previous_counts.get(row["topic_id"], 0)),
        )["topic"]

    sentiments = _sentiment_totals(session, region_id, start, end)
    total_sentiment = sum(sentiments.values())
    dominant_sentiment = max(sentiments, key=sentiments.get) if total_sentiment else "Neutral"
    main_driver = _main_driver(session, region_id, start, end)

    return SummaryOut(
        region_id=region_id,
        from_date=start,
        to_date=end,
        posts_analyzed=_posts_count(session, region_id, start, end),
        comments_analyzed=sum(row["comments_count"] for row in topic_rows),
        active_sources=session.scalar(
            select(func.count(Source.id)).where(Source.region_id == region_id, Source.active.is_(True))
        )
        or 0,
        top_topic=top_topic,
        fastest_growing_topic=fastest,
        overall_sentiment={
            **sentiments,
            "dominant": dominant_sentiment,
            "negative_share": round(sentiments["negative"] / total_sentiment, 4) if total_sentiment else 0.0,
        },
        main_driver=main_driver,
        privacy_threshold=get_settings().min_aggregation_count,
    )


@router.get("/regions/{region_id}/topics", response_model=list[TopicMetricOut])
def topic_ranking(
    region_id: int,
    from_date: Optional[date] = Query(default=None, alias="from"),
    to_date: Optional[date] = Query(default=None, alias="to"),
    session: Session = Depends(get_session),
) -> list[TopicMetricOut]:
    start, end = _period(session, region_id, from_date, to_date)
    previous_start, previous_end = _previous_period(start, end)
    rows = _topic_counts(session, region_id, start, end)
    previous = {
        row["topic_id"]: row["comments_count"]
        for row in _topic_counts(session, region_id, previous_start, previous_end)
    }
    total = sum(row["comments_count"] for row in rows) or 1
    return [
        TopicMetricOut(
            topic_id=row["topic_id"],
            topic=row["topic"],
            comments_count=row["comments_count"],
            share=round(row["comments_count"] / total, 4),
            variation_vs_previous=_variation(row["comments_count"], previous.get(row["topic_id"], 0)),
            dominant_sentiment=row["dominant_sentiment"],
        )
        for row in rows
    ]


@router.get("/regions/{region_id}/topics/{topic_id}/subtopics", response_model=list[SubtopicMetricOut])
def topic_subtopics(
    region_id: int,
    topic_id: int,
    from_date: Optional[date] = Query(default=None, alias="from"),
    to_date: Optional[date] = Query(default=None, alias="to"),
    session: Session = Depends(get_session),
) -> list[SubtopicMetricOut]:
    start, end = _period(session, region_id, from_date, to_date)
    dt_start, dt_end = _datetimes(start, end)
    threshold = get_settings().min_aggregation_count

    rows = session.execute(
        select(
            Comment,
            CommentClassification,
            Topic.name.label("subtopic_name"),
        )
        .join(CommentClassification, CommentClassification.comment_id == Comment.id)
        .join(Post, Post.id == Comment.post_id)
        .join(Source, Source.id == Post.source_id)
        .outerjoin(Topic, Topic.id == CommentClassification.subtopic_id)
        .where(
            Source.region_id == region_id,
            CommentClassification.topic_id == topic_id,
            Comment.published_at >= dt_start,
            Comment.published_at <= dt_end,
            Comment.is_spam.is_(False),
        )
    ).all()

    buckets: dict[Optional[int], dict] = {}
    for comment, classification, subtopic_name in rows:
        bucket = buckets.setdefault(
            classification.subtopic_id,
            {
                "subtopic_id": classification.subtopic_id,
                "subtopic": subtopic_name or "General",
                "comments": [],
                "sentiment": Counter(),
                "stances": Counter(),
            },
        )
        bucket["comments"].append(comment)
        bucket["sentiment"][comment.sentiment] += 1
        bucket["stances"][classification.stance] += 1

    response: list[SubtopicMetricOut] = []
    for bucket in sorted(buckets.values(), key=lambda item: len(item["comments"]), reverse=True):
        comments = bucket["comments"]
        representative = []
        if len(comments) >= threshold:
            representative = [
                comment.text_anonymized
                for comment in sorted(comments, key=lambda item: item.intensity_score, reverse=True)[:3]
            ]
        response.append(
            SubtopicMetricOut(
                subtopic_id=bucket["subtopic_id"],
                subtopic=bucket["subtopic"],
                comments_count=len(comments),
                sentiment={
                    "positive": bucket["sentiment"]["Positivo"],
                    "neutral": bucket["sentiment"]["Neutral"],
                    "negative": bucket["sentiment"]["Negativo"],
                },
                top_stances=[stance for stance, _ in bucket["stances"].most_common(5)],
                representative_comments=representative,
            )
        )
    return response


@router.get("/regions/{region_id}/drivers", response_model=list[DriverOut])
def drivers(
    region_id: int,
    target_date: Optional[date] = Query(default=None, alias="date"),
    session: Session = Depends(get_session),
) -> list[DriverOut]:
    if target_date is None:
        target_date = session.scalar(
            select(func.max(Driver.date)).where(Driver.region_id == region_id)
        ) or date.today()

    rows = session.execute(
        select(Driver, Topic, Post)
        .join(Topic, Topic.id == Driver.topic_id)
        .outerjoin(Post, Post.id == Driver.source_post_id)
        .where(Driver.region_id == region_id, Driver.date == target_date)
        .order_by(Driver.volume.desc())
    ).all()

    subtopic_ids = {driver.subtopic_id for driver, _topic, _post in rows if driver.subtopic_id}
    subtopics = {
        topic.id: topic.name for topic in session.scalars(select(Topic).where(Topic.id.in_(subtopic_ids))).all()
    } if subtopic_ids else {}

    return [
        DriverOut(
            id=driver.id,
            date=driver.date,
            driver_title=driver.driver_title,
            topic=topic.name,
            subtopic=subtopics.get(driver.subtopic_id),
            summary=driver.driver_summary,
            source_post_id=driver.source_post_id,
            source_post_url=post.post_url if post else None,
            comments_count=driver.volume,
            sentiment_distribution={
                "positive": driver.sentiment_positive,
                "neutral": driver.sentiment_neutral,
                "negative": driver.sentiment_negative,
            },
            localities=driver.localities,
            confidence=driver.confidence,
        )
        for driver, topic, post in rows
    ]


@router.get("/regions/{region_id}/sentiment", response_model=list[SentimentTopicOut])
def sentiment_by_topic(
    region_id: int,
    from_date: Optional[date] = Query(default=None, alias="from"),
    to_date: Optional[date] = Query(default=None, alias="to"),
    session: Session = Depends(get_session),
) -> list[SentimentTopicOut]:
    start, end = _period(session, region_id, from_date, to_date)
    rows = session.execute(
        select(
            Topic.id,
            Topic.name,
            func.sum(DailyMetric.positive_count),
            func.sum(DailyMetric.neutral_count),
            func.sum(DailyMetric.negative_count),
        )
        .join(Topic, Topic.id == DailyMetric.topic_id)
        .where(DailyMetric.region_id == region_id, DailyMetric.date >= start, DailyMetric.date <= end)
        .group_by(Topic.id, Topic.name)
        .order_by(func.sum(DailyMetric.comments_count).desc())
    ).all()
    return [
        SentimentTopicOut(
            topic_id=topic_id,
            topic=name,
            positive=int(positive or 0),
            neutral=int(neutral or 0),
            negative=int(negative or 0),
        )
        for topic_id, name, positive, neutral, negative in rows
    ]


@router.get("/regions/{region_id}/localities", response_model=list[LocalityMetricOut])
def localities(
    region_id: int,
    from_date: Optional[date] = Query(default=None, alias="from"),
    to_date: Optional[date] = Query(default=None, alias="to"),
    session: Session = Depends(get_session),
) -> list[LocalityMetricOut]:
    start, end = _period(session, region_id, from_date, to_date)
    rows = session.execute(
        select(DailyMetric, Locality, Topic)
        .join(Locality, Locality.id == DailyMetric.locality_id)
        .join(Topic, Topic.id == DailyMetric.topic_id)
        .where(
            DailyMetric.region_id == region_id,
            DailyMetric.date >= start,
            DailyMetric.date <= end,
            DailyMetric.locality_id.is_not(None),
        )
    ).all()

    buckets: dict[int, dict] = {}
    for metric, locality, topic in rows:
        bucket = buckets.setdefault(
            locality.id,
            {
                "locality_id": locality.id,
                "locality": locality.name,
                "comments_count": 0,
                "by_topic": defaultdict(int),
                "relevance": defaultdict(int),
            },
        )
        bucket["comments_count"] += metric.comments_count
        bucket["by_topic"][topic.name] += metric.comments_count
        bucket["relevance"]["Alta"] += metric.local_relevance_high_count
        bucket["relevance"]["Media"] += metric.local_relevance_medium_count
        bucket["relevance"]["Baja"] += metric.local_relevance_low_count

    return [
        LocalityMetricOut(
            locality_id=bucket["locality_id"],
            locality=bucket["locality"],
            comments_count=bucket["comments_count"],
            by_topic=dict(sorted(bucket["by_topic"].items(), key=lambda item: item[1], reverse=True)[:6]),
            relevance=dict(bucket["relevance"]),
        )
        for bucket in sorted(buckets.values(), key=lambda item: item["comments_count"], reverse=True)
    ]


@router.get("/regions/{region_id}/sources/performance", response_model=list[SourcePerformanceOut])
def source_performance(
    region_id: int,
    from_date: Optional[date] = Query(default=None, alias="from"),
    to_date: Optional[date] = Query(default=None, alias="to"),
    session: Session = Depends(get_session),
) -> list[SourcePerformanceOut]:
    start, end = _period(session, region_id, from_date, to_date)
    rows = session.execute(
        select(DailyMetric, Source, Topic)
        .join(Source, Source.id == DailyMetric.source_id)
        .join(Topic, Topic.id == DailyMetric.topic_id)
        .where(DailyMetric.region_id == region_id, DailyMetric.date >= start, DailyMetric.date <= end)
    ).all()
    driver_counts = dict(
        session.execute(
            select(Source.id, func.count(Driver.id))
            .join(Post, Post.source_id == Source.id)
            .join(Driver, Driver.source_post_id == Post.id)
            .where(Driver.region_id == region_id, Driver.date >= start, Driver.date <= end)
            .group_by(Source.id)
        ).all()
    )

    buckets: dict[int, dict] = {}
    for metric, source, topic in rows:
        bucket = buckets.setdefault(
            source.id,
            {
                "source_id": source.id,
                "source": source.account_name,
                "platform": source.platform,
                "comments_count": 0,
                "topics": defaultdict(int),
            },
        )
        bucket["comments_count"] += metric.comments_count
        bucket["topics"][topic.name] += metric.comments_count

    return [
        SourcePerformanceOut(
            source_id=bucket["source_id"],
            source=bucket["source"],
            platform=bucket["platform"],
            comments_count=bucket["comments_count"],
            topics=dict(sorted(bucket["topics"].items(), key=lambda item: item[1], reverse=True)[:6]),
            drivers_count=int(driver_counts.get(bucket["source_id"], 0)),
        )
        for bucket in sorted(buckets.values(), key=lambda item: item["comments_count"], reverse=True)
    ]


@router.get("/regions/{region_name}/posts/top")
def top_posts(
    region_name: str,
    target_date: Optional[date] = Query(default=None, alias="date"),
    limit: int = Query(default=20, ge=1, le=100),
    session: Session = Depends(get_session),
) -> list[dict]:
    region = session.scalar(select(Region).where(Region.name == region_name))
    if not region:
        return []
    query = (
        select(Post, Source)
        .join(Source, Source.id == Post.source_id)
        .where(Source.region_id == region.id)
        .order_by(Post.comments_count.desc())
        .limit(limit)
    )
    if target_date:
        dt_start, dt_end = _datetimes(target_date, target_date)
        query = query.where(Post.published_at >= dt_start, Post.published_at <= dt_end)
    rows = session.execute(query).all()
    return [
        {
            "post_id": post.id,
            "source": source.account_name,
            "post_url": post.post_url,
            "post_text": post.text_anonymized,
            "published_at": post.published_at,
            "comments_count": post.comments_count,
            "likes_count": post.reactions_count,
            "shares_count": post.shares_count,
        }
        for post, source in rows
    ]


@router.get("/regions/{region_name}/comments")
def comments_for_post(
    region_name: str,
    post_id: int = Query(...),
    limit: int = Query(default=100, ge=1, le=500),
    include_spam: bool = Query(default=False),
    include_empty: bool = Query(default=False),
    session: Session = Depends(get_session),
) -> list[dict]:
    region = session.scalar(select(Region).where(Region.name == region_name))
    if not region:
        return []
    query = (
        select(Comment)
        .join(Post, Post.id == Comment.post_id)
        .join(Source, Source.id == Post.source_id)
        .where(Source.region_id == region.id, Post.id == post_id)
    )
    if not include_spam:
        query = query.where(Comment.is_spam.is_(False))
    if not include_empty:
        query = query.where(Comment.text_anonymized != "")
    rows = session.execute(query.order_by(Comment.published_at.desc()).limit(limit)).scalars()
    return [
        {
            "comment_id": comment.id,
            "post_id": comment.post_id,
            "comment_text": comment.text_anonymized,
            "published_at": comment.published_at,
            "topic": _comment_topic_name(session, comment.id),
            "sentiment": comment.sentiment,
            "emotion": comment.emotion,
            "locality_detected": comment.locality_detected,
            "geographic_relevance": comment.geographic_relevance,
            "is_spam": comment.is_spam,
        }
        for comment in rows
    ]


def _period(
    session: Session, region_id: int, from_date: Optional[date], to_date: Optional[date]
) -> tuple[date, date]:
    if to_date is None:
        to_date = session.scalar(
            select(func.max(DailyMetric.date)).where(DailyMetric.region_id == region_id)
        ) or date.today()
    if from_date is None:
        from_date = to_date - timedelta(days=6)
    return from_date, to_date


def _previous_period(start: date, end: date) -> tuple[date, date]:
    days = (end - start).days + 1
    previous_end = start - timedelta(days=1)
    previous_start = previous_end - timedelta(days=days - 1)
    return previous_start, previous_end


def _datetimes(start: date, end: date) -> tuple[datetime, datetime]:
    return datetime.combine(start, time.min), datetime.combine(end, time.max)


def _topic_counts(session: Session, region_id: int, start: date, end: date) -> list[dict]:
    rows = session.execute(
        select(
            Topic.id,
            Topic.name,
            func.sum(DailyMetric.comments_count).label("comments_count"),
            func.sum(DailyMetric.positive_count).label("positive"),
            func.sum(DailyMetric.neutral_count).label("neutral"),
            func.sum(DailyMetric.negative_count).label("negative"),
        )
        .join(Topic, Topic.id == DailyMetric.topic_id)
        .where(
            DailyMetric.region_id == region_id,
            DailyMetric.date >= start,
            DailyMetric.date <= end,
            DailyMetric.topic_id.is_not(None),
        )
        .group_by(Topic.id, Topic.name)
        .order_by(func.sum(DailyMetric.comments_count).desc())
    ).all()
    result = []
    for topic_id, topic, count, positive, neutral, negative in rows:
        sentiments = {
            "Positivo": int(positive or 0),
            "Neutral": int(neutral or 0),
            "Negativo": int(negative or 0),
        }
        result.append(
            {
                "topic_id": topic_id,
                "topic": topic,
                "comments_count": int(count or 0),
                "dominant_sentiment": max(sentiments, key=sentiments.get),
            }
        )
    return result


def _sentiment_totals(session: Session, region_id: int, start: date, end: date) -> dict[str, int]:
    row = session.execute(
        select(
            func.sum(DailyMetric.positive_count),
            func.sum(DailyMetric.neutral_count),
            func.sum(DailyMetric.negative_count),
        ).where(DailyMetric.region_id == region_id, DailyMetric.date >= start, DailyMetric.date <= end)
    ).one()
    positive, neutral, negative = row
    return {
        "positive": int(positive or 0),
        "neutral": int(neutral or 0),
        "negative": int(negative or 0),
    }


def _posts_count(session: Session, region_id: int, start: date, end: date) -> int:
    dt_start, dt_end = _datetimes(start, end)
    return (
        session.scalar(
            select(func.count(Post.id))
            .join(Source, Source.id == Post.source_id)
            .where(Source.region_id == region_id, Post.published_at >= dt_start, Post.published_at <= dt_end)
        )
        or 0
    )


def _main_driver(session: Session, region_id: int, start: date, end: date) -> Optional[dict]:
    row = session.execute(
        select(Driver, Topic)
        .join(Topic, Topic.id == Driver.topic_id)
        .where(Driver.region_id == region_id, Driver.date >= start, Driver.date <= end)
        .order_by(Driver.volume.desc())
        .limit(1)
    ).first()
    if not row:
        return None
    driver, topic = row
    return {
        "driver_title": driver.driver_title,
        "topic": topic.name,
        "summary": driver.driver_summary,
        "comments_count": driver.volume,
        "localities": driver.localities,
        "confidence": driver.confidence,
    }


def _variation(current: int, previous: int) -> float:
    if previous <= 0:
        return 1.0 if current > 0 else 0.0
    return round((current - previous) / previous, 4)


def _comment_topic_name(session: Session, comment_id: int) -> Optional[str]:
    row = session.execute(
        select(Topic.name)
        .join(CommentClassification, CommentClassification.topic_id == Topic.id)
        .where(CommentClassification.comment_id == comment_id)
        .limit(1)
    ).first()
    return row[0] if row else None
