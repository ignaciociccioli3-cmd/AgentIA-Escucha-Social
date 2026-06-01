from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional
from uuid import uuid4

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.aggregation.drivers import rebuild_drivers
from app.aggregation.metrics import rebuild_daily_metrics
from app.brightdata.client import BrightDataClient
from app.brightdata.datasets import FACEBOOK_COMMENTS_BY_URL, FACEBOOK_PAGE_POSTS_BY_PROFILE_URL
from app.brightdata.normalizers import NormalizedBrightPost, normalize_comment, normalize_post
from app.core.config import Settings, get_settings
from app.models import Comment, CommentClassification, Driver, Locality, Post, RawSnapshot, Region, Source, Topic
from app.nlp.interfaces import MODEL_VERSION
from app.nlp.rule_based import RuleBasedSocialListeningPipeline
from app.privacy.hashing import hash_irreversible
from app.seed.merlo import generate_mock_merlo_posts
from app.services.pipeline import ensure_merlo_reference_data


FACEBOOK_SOURCES = [
    ("Noticias Merlo Bs As", "https://www.facebook.com/NoticiasMerloBsAs/"),
    ("Merlo Real Sin Censuras", "https://www.facebook.com/MerloRealSinCensuras/"),
    ("Merlo Gob", "https://www.facebook.com/MerloGob/"),
    ("Merlo Buenos Aires Arg", "https://www.facebook.com/MerloBuenosAiresArg/"),
    ("Merlo Noticias Gob", "https://www.facebook.com/MerloNoticias.gob/"),
    ("Noti Merlo Ok", "https://www.facebook.com/NotiMerloOk/"),
]


@dataclass(frozen=True)
class PostsCollectionResult:
    region: str
    sources_processed: int
    posts_collected: int
    posts_with_comments: int
    top_posts_selected: int
    snapshot_ids: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class CommentsCollectionResult:
    region: str
    top_posts_selected: int
    comments_collected: int
    snapshot_ids: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class ClassificationResult:
    region: str
    comments_classified: int


@dataclass(frozen=True)
class AggregationResult:
    region: str
    metrics_created: int
    drivers_created: int


@dataclass(frozen=True)
class FacebookPipelineResult:
    posts: PostsCollectionResult
    comments: CommentsCollectionResult
    classification: ClassificationResult
    aggregation: AggregationResult
    top_topics: list[str]
    drivers: list[str]


def seed_facebook_sources(session: Session, region_name: str = "Merlo") -> list[Source]:
    region = ensure_merlo_reference_data(session)
    if region.name != region_name:
        raise ValueError("Only the Merlo seed is configured in this MVP.")

    target_urls = {_canonical_url(url) for _, url in FACEBOOK_SOURCES}
    sources: list[Source] = []
    for account_name, url in FACEBOOK_SOURCES:
        source = session.scalar(
            select(Source).where(Source.region_id == region.id, Source.account_name == account_name)
        )
        if not source:
            source = Source(
                region_id=region.id,
                platform="facebook",
                account_name=account_name,
                account_url=url,
                source_type="local_page",
                active=True,
                access_method="brightdata_scrapers_api",
            )
            session.add(source)
        else:
            source.account_url = url
            source.active = True
            source.access_method = "brightdata_scrapers_api"
        sources.append(source)

    brightdata_source_ids = {source.id for source in sources if source.id is not None}
    duplicate_sources = session.scalars(
        select(Source).where(Source.region_id == region.id, Source.platform == "facebook")
    ).all()
    for source in duplicate_sources:
        if source.id not in brightdata_source_ids and _canonical_url(source.account_url) in target_urls:
            source.active = False
    session.flush()
    return sources


async def collect_page_posts(
    session: Session,
    region_name: str = "Merlo",
    page_urls: Optional[list[str]] = None,
    num_of_posts: int = 10,
    since_days: int = 2,
    mock: bool = False,
    top_posts: Optional[int] = None,
    settings: Optional[Settings] = None,
) -> PostsCollectionResult:
    settings = settings or get_settings()
    sources = seed_facebook_sources(session, region_name)
    selected_urls = [_canonical_url(url) for url in (page_urls or [source.account_url for source in sources])]
    source_by_url = {_canonical_url(source.account_url): source for source in sources}

    if mock:
        snapshot_id, raw_items = _mock_posts_snapshot(selected_urls)
        snapshot_ids = [snapshot_id]
        _upsert_raw_snapshot(
            session,
            dataset_id=FACEBOOK_PAGE_POSTS_BY_PROFILE_URL,
            snapshot_id=snapshot_id,
            status="completed",
            inputs=[{"url": url, "num_of_posts": num_of_posts} for url in selected_urls],
            results=raw_items,
            settings=settings,
        )
    else:
        inputs = [{"url": url, "num_of_posts": num_of_posts} for url in selected_urls]
        snapshot_id, raw_items = await _run_brightdata_dataset(
            session, settings, FACEBOOK_PAGE_POSTS_BY_PROFILE_URL, inputs
        )
        snapshot_ids = [snapshot_id]

    cutoff = datetime.now(timezone.utc) - timedelta(days=since_days) if since_days > 0 else None
    posts_collected = 0
    for raw in raw_items:
        normalized = normalize_post(raw)
        if cutoff and normalized.published_at < cutoff and not mock:
            continue
        source = _source_for_post(normalized, raw, source_by_url)
        if not source:
            continue
        _upsert_post(session, source, normalized, snapshot_ids[-1], settings)
        posts_collected += 1

    session.flush()
    selected_count = _mark_top_posts_for_comments(
        session,
        region_name=region_name,
        top_n=top_posts or settings.default_top_posts_for_comments,
    )
    posts_with_comments = _posts_with_comments_count(session, region_name)
    session.flush()
    return PostsCollectionResult(
        region=region_name,
        sources_processed=len(selected_urls),
        posts_collected=posts_collected,
        posts_with_comments=posts_with_comments,
        top_posts_selected=selected_count,
        snapshot_ids=snapshot_ids,
    )


async def collect_post_comments(
    session: Session,
    region_name: str = "Merlo",
    post_urls: Optional[list[str]] = None,
    top_posts: int = 20,
    mock: bool = False,
    settings: Optional[Settings] = None,
) -> CommentsCollectionResult:
    settings = settings or get_settings()
    posts = _selected_posts(session, region_name, post_urls, top_posts)
    urls = [post.post_url for post in posts if post.post_url]
    if not urls:
        return CommentsCollectionResult(region_name, 0, 0, [])

    if mock:
        snapshot_id, raw_items = _mock_comments_snapshot(urls)
        snapshot_ids = [snapshot_id]
        _upsert_raw_snapshot(
            session,
            dataset_id=FACEBOOK_COMMENTS_BY_URL,
            snapshot_id=snapshot_id,
            status="completed",
            inputs=[{"url": url} for url in urls],
            results=raw_items,
            settings=settings,
        )
    else:
        inputs = [{"url": url} for url in urls]
        snapshot_id, raw_items = await _run_brightdata_dataset(
            session, settings, FACEBOOK_COMMENTS_BY_URL, inputs
        )
        snapshot_ids = [snapshot_id]

    post_by_url = {post.post_url: post for post in posts if post.post_url}
    comments_collected = 0
    for raw in raw_items:
        normalized = normalize_comment(raw)
        post = post_by_url.get(normalized.post_url)
        if not post:
            continue
        created = _upsert_comment(session, post, normalized, snapshot_ids[-1], settings)
        comments_collected += int(created)

    session.flush()
    return CommentsCollectionResult(
        region=region_name,
        top_posts_selected=len(posts),
        comments_collected=comments_collected,
        snapshot_ids=snapshot_ids,
    )


def classify_comments(session: Session, region_name: str = "Merlo") -> ClassificationResult:
    region = _region_by_name(session, region_name)
    localities = {
        locality.name: locality.aliases
        for locality in session.scalars(select(Locality).where(Locality.region_id == region.id)).all()
    }
    nlp = RuleBasedSocialListeningPipeline(localities)
    topics = session.scalars(select(Topic)).all()
    topic_by_key = {(topic.name, topic.parent_topic_id): topic for topic in topics}
    classified = 0

    rows = session.execute(
        select(Comment, Post)
        .join(Post, Post.id == Comment.post_id)
        .join(Source, Source.id == Post.source_id)
        .where(Source.region_id == region.id)
    ).all()
    for comment, post in rows:
        result = nlp.classify_comment(comment.text_anonymized, post_text=post.text_anonymized)
        comment.is_spam = result.is_spam
        comment.is_bot_like = result.is_bot_like
        comment.locality_detected = None if result.locality.label == "unknown" else result.locality.label
        comment.geographic_relevance = result.geographic_relevance.label
        comment.geographic_relevance_score = result.geographic_relevance.score
        comment.sentiment = result.sentiment.label
        comment.emotion = result.emotion.label
        comment.stance = result.stance.label
        comment.toxicity_score = result.toxicity_score
        comment.intensity_score = result.intensity_score

        topic = topic_by_key.get((result.topic.label, None)) or topic_by_key[("Otros", None)]
        subtopic = topic_by_key.get((result.subtopic.label, topic.id))
        existing = session.scalar(
            select(CommentClassification).where(
                CommentClassification.comment_id == comment.id,
                CommentClassification.model_version == MODEL_VERSION,
            )
        )
        if existing:
            existing.topic_id = topic.id
            existing.subtopic_id = subtopic.id if subtopic else None
            existing.stance = result.stance.label
            existing.confidence = result.topic.confidence
        else:
            session.add(
                CommentClassification(
                    comment_id=comment.id,
                    topic_id=topic.id,
                    subtopic_id=subtopic.id if subtopic else None,
                    stance=result.stance.label,
                    confidence=result.topic.confidence,
                    model_version=MODEL_VERSION,
                )
            )
        classified += 1
    session.flush()
    return ClassificationResult(region=region_name, comments_classified=classified)


def aggregate_daily_metrics(session: Session, region_name: str = "Merlo") -> AggregationResult:
    region = _region_by_name(session, region_name)
    metrics_created = rebuild_daily_metrics(session, region.id)
    drivers_created = rebuild_drivers(session, region.id)
    return AggregationResult(region=region_name, metrics_created=metrics_created, drivers_created=drivers_created)


async def run_facebook_pipeline(
    session: Session,
    region_name: str = "Merlo",
    num_of_posts: int = 10,
    top_posts: int = 20,
    since_days: int = 2,
    mock: bool = False,
    settings: Optional[Settings] = None,
) -> FacebookPipelineResult:
    posts = await collect_page_posts(
        session,
        region_name=region_name,
        num_of_posts=num_of_posts,
        since_days=since_days,
        mock=mock,
        top_posts=top_posts,
        settings=settings,
    )
    comments = await collect_post_comments(
        session,
        region_name=region_name,
        top_posts=top_posts,
        mock=mock,
        settings=settings,
    )
    classification = classify_comments(session, region_name)
    aggregation = aggregate_daily_metrics(session, region_name)
    return FacebookPipelineResult(
        posts=posts,
        comments=comments,
        classification=classification,
        aggregation=aggregation,
        top_topics=_top_topics_summary(session, region_name),
        drivers=_drivers_summary(session, region_name),
    )


def run_async(coro):
    return asyncio.run(coro)


async def _run_brightdata_dataset(
    session: Session,
    settings: Settings,
    dataset_id: str,
    inputs: list[dict],
) -> tuple[str, list[dict]]:
    client = BrightDataClient(
        api_key=settings.brightdata_api_key,
        base_url=settings.brightdata_base_url,
        timeout_seconds=60,
    )
    snapshot_id = await client.trigger_dataset(dataset_id, inputs)
    print(
        f"Bright Data snapshot requested: dataset={dataset_id} snapshot={snapshot_id} inputs={len(inputs)}",
        flush=True,
    )
    raw_snapshot = _upsert_raw_snapshot(
        session,
        dataset_id=dataset_id,
        snapshot_id=snapshot_id,
        status="requested",
        inputs=inputs,
        results=None,
        settings=settings,
    )
    session.commit()
    try:
        progress = await client.wait_for_snapshot(
            snapshot_id,
            timeout_seconds=settings.brightdata_timeout_seconds,
            poll_interval_seconds=settings.brightdata_poll_interval_seconds,
        )
        print(
            f"Bright Data snapshot ready: dataset={dataset_id} snapshot={snapshot_id} "
            f"status={progress.get('status', 'unknown')}",
            flush=True,
        )
        results = await client.download_snapshot(
            snapshot_id,
            timeout_seconds=settings.brightdata_timeout_seconds,
            poll_interval_seconds=settings.brightdata_poll_interval_seconds,
        )
        print(
            f"Bright Data snapshot downloaded: dataset={dataset_id} snapshot={snapshot_id} "
            f"records={len(results)}",
            flush=True,
        )
        raw_snapshot.status = str(progress.get("status", "completed"))
        raw_snapshot.completed_at = datetime.now(timezone.utc)
        raw_snapshot.result_path = _save_raw_results(settings, dataset_id, snapshot_id, results)
        session.flush()
        session.commit()
        return snapshot_id, results
    except Exception as exc:
        raw_snapshot.status = "error"
        raw_snapshot.error = str(exc)
        session.flush()
        session.commit()
        raise


def _upsert_raw_snapshot(
    session: Session,
    dataset_id: str,
    snapshot_id: str,
    status: str,
    inputs: list[dict],
    results: Optional[list[dict]],
    settings: Settings,
) -> RawSnapshot:
    snapshot = session.scalar(select(RawSnapshot).where(RawSnapshot.snapshot_id == snapshot_id))
    if not snapshot:
        snapshot = RawSnapshot(
            provider="brightdata",
            dataset_id=dataset_id,
            snapshot_id=snapshot_id,
            status=status,
            input_json={"input": inputs},
        )
        session.add(snapshot)
    snapshot.status = status
    if status in {"completed", "ready", "done"}:
        snapshot.completed_at = datetime.now(timezone.utc)
    if results is not None:
        snapshot.result_path = _save_raw_results(settings, dataset_id, snapshot_id, results)
    session.flush()
    return snapshot


def _save_raw_results(settings: Settings, dataset_id: str, snapshot_id: str, results: list[dict]) -> Optional[str]:
    if not settings.brightdata_save_raw:
        return None
    raw_dir = Path(settings.brightdata_raw_dir)
    raw_dir.mkdir(parents=True, exist_ok=True)
    path = raw_dir / f"{dataset_id}-{snapshot_id}.json"
    path.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    return str(path)


def _upsert_post(
    session: Session,
    source: Source,
    normalized: NormalizedBrightPost,
    snapshot_id: str,
    settings: Settings,
) -> Post:
    post_hash = hash_irreversible(normalized.external_post_id, settings.effective_hash_salt)
    post = session.scalar(select(Post).where(Post.external_post_id_hash == post_hash))
    if not post:
        post = Post(
            source_id=source.id,
            external_post_id_hash=post_hash,
            published_at=normalized.published_at,
            post_url=normalized.post_url,
            text_clean=normalized.post_text,
            text_anonymized=normalized.post_text_anonymized,
            reactions_count=normalized.likes_count,
            comments_count=normalized.comments_count,
            shares_count=normalized.shares_count,
            media_type=normalized.media_type,
            detected_topic=None,
            detected_region=source.region.name if source.region else None,
            raw_provider="brightdata",
            raw_snapshot_id=snapshot_id,
        )
        session.add(post)
    else:
        post.published_at = normalized.published_at
        post.post_url = normalized.post_url or post.post_url
        post.text_clean = normalized.post_text
        post.text_anonymized = normalized.post_text_anonymized
        post.reactions_count = normalized.likes_count
        post.comments_count = normalized.comments_count
        post.shares_count = normalized.shares_count
        post.media_type = normalized.media_type
        post.raw_provider = "brightdata"
        post.raw_snapshot_id = snapshot_id
    return post


def _upsert_comment(
    session: Session,
    post: Post,
    normalized,
    snapshot_id: str,
    settings: Settings,
) -> bool:
    comment_hash = hash_irreversible(normalized.external_comment_id, settings.effective_hash_salt)
    comment = session.scalar(select(Comment).where(Comment.external_comment_id_hash == comment_hash))
    if comment:
        comment.text_clean = normalized.comment_text
        comment.text_anonymized = normalized.comment_text_anonymized
        comment.likes_count = normalized.likes_count
        comment.replies_count = normalized.replies_count
        comment.raw_provider = "brightdata"
        comment.raw_snapshot_id = snapshot_id
        return False

    session.add(
        Comment(
            post_id=post.id,
            external_comment_id_hash=comment_hash,
            parent_comment_id_hash=hash_irreversible(
                normalized.parent_comment_id, settings.effective_hash_salt
            )
            if normalized.parent_comment_id
            else None,
            author_hash=hash_irreversible(
                f"author-unavailable:{normalized.external_comment_id}", settings.effective_hash_salt
            ),
            published_at=normalized.published_at,
            text_clean=normalized.comment_text,
            text_anonymized=normalized.comment_text_anonymized,
            language="es",
            is_spam=False,
            is_bot_like=False,
            locality_detected=None,
            geographic_relevance="Media",
            geographic_relevance_score=0.5,
            sentiment="Neutral",
            emotion="Preocupacion",
            likes_count=normalized.likes_count,
            replies_count=normalized.replies_count,
            raw_provider="brightdata",
            raw_snapshot_id=snapshot_id,
        )
    )
    return True


def _mark_top_posts_for_comments(session: Session, region_name: str, top_n: int) -> int:
    region = _region_by_name(session, region_name)
    post_rows = session.scalars(
        select(Post)
        .join(Source, Source.id == Post.source_id)
        .where(Source.region_id == region.id, Post.comments_count > 0)
        .order_by(Post.comments_count.desc())
    ).all()
    for post in post_rows:
        post.selected_for_comment_collection = False
    for post in post_rows[:top_n]:
        post.selected_for_comment_collection = True
    return min(len(post_rows), top_n)


def _posts_with_comments_count(session: Session, region_name: str) -> int:
    region = _region_by_name(session, region_name)
    return len(
        session.scalars(
            select(Post)
            .join(Source, Source.id == Post.source_id)
            .where(Source.region_id == region.id, Post.comments_count > 0)
        ).all()
    )


def _selected_posts(
    session: Session, region_name: str, post_urls: Optional[list[str]], top_posts: int
) -> list[Post]:
    region = _region_by_name(session, region_name)
    query = (
        select(Post)
        .join(Source, Source.id == Post.source_id)
        .where(Source.region_id == region.id, Post.comments_count > 0)
    )
    if post_urls:
        query = query.where(Post.post_url.in_(post_urls))
    else:
        query = query.where(Post.selected_for_comment_collection.is_(True)).order_by(Post.comments_count.desc())
    return list(session.scalars(query.limit(top_posts)).all())


def _region_by_name(session: Session, region_name: str) -> Region:
    region = session.scalar(select(Region).where(Region.name == region_name))
    if not region and region_name == "Merlo":
        region = ensure_merlo_reference_data(session)
    if not region:
        raise ValueError(f"Region not found: {region_name}")
    return region


def _source_for_post(
    normalized: NormalizedBrightPost,
    raw: dict,
    source_by_url: dict[str, Source],
) -> Optional[Source]:
    candidates = [
        normalized.source_url,
        str(raw.get("input_url") or ""),
        str((raw.get("input") or {}).get("url") if isinstance(raw.get("input"), dict) else ""),
    ]
    for candidate in candidates:
        source = source_by_url.get(_canonical_url(candidate))
        if source:
            return source
    return None


def _top_topics_summary(session: Session, region_name: str) -> list[str]:
    region = _region_by_name(session, region_name)
    rows = session.execute(
        select(Topic.name, Comment.sentiment)
        .join(CommentClassification, CommentClassification.topic_id == Topic.id)
        .join(Comment, Comment.id == CommentClassification.comment_id)
        .join(Post, Post.id == Comment.post_id)
        .join(Source, Source.id == Post.source_id)
        .where(Source.region_id == region.id, Comment.is_spam.is_(False))
    ).all()
    counts: dict[str, dict[str, int]] = {}
    for topic, sentiment in rows:
        bucket = counts.setdefault(topic, {"total": 0, "negative": 0})
        bucket["total"] += 1
        if sentiment == "Negativo":
            bucket["negative"] += 1
    return [
        f"{topic}: {data['total']} comments, {round(data['negative'] / data['total'] * 100)}% negative"
        for topic, data in sorted(counts.items(), key=lambda item: item[1]["total"], reverse=True)[:5]
        if data["total"]
    ]


def _drivers_summary(session: Session, region_name: str) -> list[str]:
    region = _region_by_name(session, region_name)
    rows = session.execute(
        select(Topic.name, Driver.driver_title)
        .join(Topic, Topic.id == Driver.topic_id)
        .where(Driver.region_id == region.id)
        .order_by(Driver.volume.desc())
        .limit(5)
    ).all()
    return [f"{topic} crece por {title}" for topic, title in rows]


def _mock_posts_snapshot(selected_urls: list[str]) -> tuple[str, list[dict]]:
    selected = set(_canonical_url(url) for url in selected_urls)
    raw_items = []
    for post in generate_mock_merlo_posts():
        source_url = _canonical_url(post.source_account_url)
        if source_url not in selected:
            continue
        raw_items.append(
            {
                "input": {"url": source_url},
                "post_id": post.external_id,
                "profile_url": source_url,
                "post_url": post.post_url,
                "post_text": post.text,
                "published_at": post.published_at.isoformat(),
                "comments_count": post.comments_count,
                "likes_count": post.reactions_count,
                "shares_count": post.shares_count,
                "media_type": post.media_type,
            }
        )
    return f"mock-facebook-posts-{uuid4().hex}", raw_items


def _mock_comments_snapshot(post_urls: list[str]) -> tuple[str, list[dict]]:
    selected = set(post_urls)
    raw_items = []
    for post in generate_mock_merlo_posts():
        if post.post_url not in selected:
            continue
        for comment in post.comments:
            raw_items.append(
                {
                    "input": {"url": post.post_url},
                    "post_url": post.post_url,
                    "comment_id": comment.external_id,
                    "parent_comment_id": None,
                    "comment_text": comment.text,
                    "published_at": comment.published_at.isoformat(),
                    "likes_count": int(comment.metadata.get("likes_count", 0)),
                    "replies_count": int(comment.metadata.get("replies_count", 0)),
                    "user_name": "discarded mock user",
                    "user_id": "discarded-user-id",
                    "user_url": "https://facebook.com/discarded",
                }
            )
    return f"mock-facebook-comments-{uuid4().hex}", raw_items


def _canonical_url(url: str) -> str:
    if not url:
        return ""
    return url.split("?")[0].rstrip("/") + "/"
