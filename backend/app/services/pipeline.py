from dataclasses import dataclass
from typing import Iterable

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.aggregation.drivers import rebuild_drivers
from app.aggregation.metrics import rebuild_daily_metrics
from app.core.config import get_settings
from app.ingestion.interfaces import IngestedPost
from app.models import Comment, CommentClassification, Locality, Post, Region, Source, Topic
from app.nlp.rule_based import RuleBasedSocialListeningPipeline
from app.privacy.anonymizer import hash_external_id, safe_public_text
from app.seed.merlo import (
    MAIN_TOPICS,
    MERLO_LOCALITIES,
    MERLO_REGION,
    MERLO_SOURCES,
    SUBTOPICS,
    generate_mock_merlo_posts,
)


@dataclass(frozen=True)
class PipelineRunResult:
    region_id: int
    posts_seen: int
    posts_created: int
    comments_seen: int
    comments_created: int
    metrics_created: int
    drivers_created: int


def ensure_merlo_reference_data(session: Session) -> Region:
    region = session.scalar(
        select(Region).where(
            Region.name == MERLO_REGION["name"],
            Region.province == MERLO_REGION["province"],
            Region.country == MERLO_REGION["country"],
        )
    )
    if not region:
        region = Region(**MERLO_REGION, active=True)
        session.add(region)
        session.flush()

    for locality_data in MERLO_LOCALITIES:
        existing = session.scalar(
            select(Locality).where(
                Locality.region_id == region.id,
                Locality.name == locality_data["name"],
            )
        )
        if not existing:
            session.add(
                Locality(
                    region_id=region.id,
                    name=str(locality_data["name"]),
                    aliases=list(locality_data["aliases"]),
                )
            )

    for source_data in MERLO_SOURCES:
        existing = session.scalar(
            select(Source).where(
                Source.platform == source_data["platform"],
                Source.account_url == source_data["account_url"],
            )
        )
        if not existing:
            session.add(Source(region_id=region.id, active=True, **source_data))

    topics_by_name: dict[str, Topic] = {}
    for topic_name in MAIN_TOPICS:
        topic = session.scalar(select(Topic).where(Topic.name == topic_name, Topic.parent_topic_id.is_(None)))
        if not topic:
            topic = Topic(name=topic_name, parent_topic_id=None, active=True)
            session.add(topic)
            session.flush()
        topics_by_name[topic_name] = topic

    for parent_name, subtopics in SUBTOPICS.items():
        parent = topics_by_name[parent_name]
        for subtopic_name in subtopics:
            existing = session.scalar(
                select(Topic).where(Topic.name == subtopic_name, Topic.parent_topic_id == parent.id)
            )
            if not existing:
                session.add(Topic(name=subtopic_name, parent_topic_id=parent.id, active=True))

    session.flush()
    return region


def run_mock_merlo_pipeline(session: Session) -> PipelineRunResult:
    region = ensure_merlo_reference_data(session)
    posts = generate_mock_merlo_posts()
    return process_ingested_posts(session, region.id, posts)


def process_ingested_posts(
    session: Session, region_id: int, ingested_posts: Iterable[IngestedPost]
) -> PipelineRunResult:
    settings = get_settings()
    localities = {
        locality.name: locality.aliases
        for locality in session.scalars(select(Locality).where(Locality.region_id == region_id)).all()
    }
    sources = {
        source.account_url: source
        for source in session.scalars(select(Source).where(Source.region_id == region_id)).all()
    }
    topics = session.scalars(select(Topic)).all()
    topic_by_key = {(topic.name, topic.parent_topic_id): topic for topic in topics}
    nlp = RuleBasedSocialListeningPipeline(localities)

    posts_seen = 0
    posts_created = 0
    comments_seen = 0
    comments_created = 0

    for ingested_post in ingested_posts:
        posts_seen += 1
        source = sources.get(ingested_post.source_account_url)
        if not source:
            continue

        post_hash = hash_external_id(ingested_post.external_id, settings.external_id_hash_salt)
        post = session.scalar(select(Post).where(Post.external_post_id_hash == post_hash))
        post_text = safe_public_text(ingested_post.text)
        post_topic = nlp.classify_post_topic(post_text)
        if not post:
            post = Post(
                source_id=source.id,
                external_post_id_hash=post_hash,
                published_at=ingested_post.published_at,
                post_url=ingested_post.post_url,
                text_clean=post_text,
                text_anonymized=post_text,
                reactions_count=ingested_post.reactions_count,
                comments_count=ingested_post.comments_count,
                shares_count=ingested_post.shares_count,
                media_type=ingested_post.media_type,
                detected_topic=post_topic.label,
                detected_region="Merlo",
            )
            session.add(post)
            session.flush()
            posts_created += 1

        for ingested_comment in ingested_post.comments:
            comments_seen += 1
            comment_hash = hash_external_id(ingested_comment.external_id, settings.external_id_hash_salt)
            if session.scalar(select(Comment.id).where(Comment.external_comment_id_hash == comment_hash)):
                continue

            author_hash = hash_external_id(
                ingested_comment.external_author_id, settings.external_id_hash_salt
            )
            comment_text = safe_public_text(ingested_comment.text)
            result = nlp.classify_comment(comment_text, post_text=post_text, source_is_local=True)
            comment = Comment(
                post_id=post.id,
                external_comment_id_hash=comment_hash,
                author_hash=author_hash,
                published_at=ingested_comment.published_at,
                text_clean=comment_text,
                text_anonymized=comment_text,
                language=ingested_comment.language,
                is_spam=result.is_spam,
                is_bot_like=result.is_bot_like,
                locality_detected=None
                if result.locality.label == "unknown"
                else result.locality.label,
                geographic_relevance=result.geographic_relevance.label,
                geographic_relevance_score=result.geographic_relevance.score,
                sentiment=result.sentiment.label,
                emotion=result.emotion.label,
                toxicity_score=result.toxicity_score,
                intensity_score=result.intensity_score,
            )
            session.add(comment)
            session.flush()

            topic = topic_by_key.get((result.topic.label, None)) or topic_by_key[("Otros", None)]
            subtopic = topic_by_key.get((result.subtopic.label, topic.id))
            session.add(
                CommentClassification(
                    comment_id=comment.id,
                    topic_id=topic.id,
                    subtopic_id=subtopic.id if subtopic else None,
                    stance=result.stance.label,
                    confidence=round(
                        min(
                            result.topic.confidence,
                            result.subtopic.confidence,
                            result.sentiment.confidence,
                            result.geographic_relevance.confidence,
                        ),
                        4,
                    ),
                    model_version=result.topic.model_version,
                )
            )
            comments_created += 1

    metrics_created = rebuild_daily_metrics(session, region_id)
    drivers_created = rebuild_drivers(session, region_id)
    session.flush()
    return PipelineRunResult(
        region_id=region_id,
        posts_seen=posts_seen,
        posts_created=posts_created,
        comments_seen=comments_seen,
        comments_created=comments_created,
        metrics_created=metrics_created,
        drivers_created=drivers_created,
    )

