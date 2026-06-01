from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import date
from typing import Optional

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models import Comment, CommentClassification, Driver, Post, Source, Topic


@dataclass
class DriverBucket:
    date: date
    topic_id: int
    subtopic_id: Optional[int]
    post_id: int
    post_text: str
    comments: list[Comment] = field(default_factory=list)
    stances: list[str] = field(default_factory=list)


def rebuild_drivers(session: Session, region_id: int, min_volume: int = 5, limit_per_day: int = 8) -> int:
    session.execute(delete(Driver).where(Driver.region_id == region_id))

    topics = {topic.id: topic for topic in session.scalars(select(Topic)).all()}
    rows = session.execute(
        select(Comment, CommentClassification, Post, Source)
        .join(CommentClassification, CommentClassification.comment_id == Comment.id)
        .join(Post, Post.id == Comment.post_id)
        .join(Source, Source.id == Post.source_id)
        .where(Source.region_id == region_id, Comment.is_spam.is_(False))
    ).all()

    buckets: dict[tuple, DriverBucket] = {}
    for comment, classification, post, _source in rows:
        key = (
            comment.published_at.date(),
            classification.topic_id,
            classification.subtopic_id,
            post.id,
        )
        bucket = buckets.setdefault(
            key,
            DriverBucket(
                date=comment.published_at.date(),
                topic_id=classification.topic_id,
                subtopic_id=classification.subtopic_id,
                post_id=post.id,
                post_text=post.text_anonymized,
            ),
        )
        bucket.comments.append(comment)
        bucket.stances.append(classification.stance)

    by_day: dict[date, list[DriverBucket]] = defaultdict(list)
    for bucket in buckets.values():
        if len(bucket.comments) >= min_volume:
            by_day[bucket.date].append(bucket)

    created = 0
    for day, day_buckets in by_day.items():
        ranked = sorted(day_buckets, key=lambda bucket: len(bucket.comments), reverse=True)[:limit_per_day]
        for bucket in ranked:
            sentiments = Counter(comment.sentiment for comment in bucket.comments)
            total = len(bucket.comments)
            localities = [
                locality
                for locality, _count in Counter(
                    comment.locality_detected
                    for comment in bucket.comments
                    if comment.locality_detected and comment.locality_detected != "unknown"
                ).most_common(5)
            ]
            topic = topics[bucket.topic_id]
            subtopic = topics.get(bucket.subtopic_id) if bucket.subtopic_id else None
            dominant_stances = [stance for stance, _ in Counter(bucket.stances).most_common(3)]
            title = _driver_title(topic.name, subtopic.name if subtopic else None, bucket.post_text, localities)
            summary = _driver_summary(topic.name, subtopic.name if subtopic else None, dominant_stances, localities)
            positive = sentiments["Positivo"] + sentiments["positive"]
            neutral = sentiments["Neutral"] + sentiments["neutral"]
            negative = sentiments["Negativo"] + sentiments["negative"]
            session.add(
                Driver(
                    date=day,
                    region_id=region_id,
                    topic_id=bucket.topic_id,
                    subtopic_id=bucket.subtopic_id,
                    driver_title=title,
                    driver_summary=summary,
                    source_post_id=bucket.post_id,
                    volume=total,
                    sentiment_positive=round(positive / total, 4),
                    sentiment_neutral=round(neutral / total, 4),
                    sentiment_negative=round(negative / total, 4),
                    localities=localities,
                    confidence=min(0.9, 0.55 + total / 100),
                )
            )
            created += 1

    session.flush()
    return created


def _driver_title(topic: str, subtopic: Optional[str], post_text: str, localities: list[str]) -> str:
    locality_suffix = f" en {localities[0]}" if localities else ""
    if topic == "Seguridad" and subtopic:
        return f"{subtopic}{locality_suffix}"
    if subtopic and subtopic != "General":
        return f"{subtopic}{locality_suffix}"
    trimmed = post_text[:80].strip()
    return trimmed if trimmed else f"{topic}{locality_suffix}"


def _driver_summary(
    topic: str, subtopic: Optional[str], dominant_stances: list[str], localities: list[str]
) -> str:
    subtopic_text = f" sobre {subtopic}" if subtopic and subtopic != "General" else ""
    locality_text = f" en {', '.join(localities)}" if localities else " en la region"
    stances_text = ", ".join(dominant_stances) if dominant_stances else "reclamos generales"
    return (
        f"La conversacion de {topic}{subtopic_text} crecio{locality_text}. "
        f"Las posturas dominantes son: {stances_text}. "
        "El resumen se genero de forma extractiva sobre comentarios anonimizados."
    )
