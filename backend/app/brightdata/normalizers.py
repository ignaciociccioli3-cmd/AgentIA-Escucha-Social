from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Optional

from app.normalization.text import clean_text
from app.privacy.anonymizer import safe_public_text

PROFILE_FIELDS_TO_DROP = {
    "user_name",
    "username",
    "user_id",
    "user_url",
    "user_profile_pic",
    "profile_url",
    "avatar",
    "profile_image",
    "author",
    "author_name",
    "author_url",
    "author_id",
    "commentator_profile",
    "commentator_profile_url",
}


@dataclass(frozen=True)
class NormalizedBrightPost:
    external_post_id: str
    source_url: str
    post_url: str
    post_text: str
    post_text_anonymized: str
    published_at: datetime
    comments_count: int
    likes_count: int
    shares_count: int
    media_type: str


@dataclass(frozen=True)
class NormalizedBrightComment:
    external_comment_id: str
    parent_comment_id: Optional[str]
    post_url: str
    comment_text: str
    comment_text_anonymized: str
    published_at: datetime
    likes_count: int
    replies_count: int


def normalize_post(item: dict[str, Any], fallback_source_url: str = "") -> NormalizedBrightPost:
    post_url = _first_str(item, ["post_url", "url", "link", "permalink", "post_link"])
    external_id = _first_str(item, ["post_id", "id", "external_id", "post_external_id"]) or post_url
    text = _first_str(item, ["post_text", "text", "content", "message", "description", "caption"])
    source_url = _first_str(
        item, ["profile_url", "page_url", "source_url", "input_url", "input.url", "facebook_url"]
    ) or fallback_source_url
    return NormalizedBrightPost(
        external_post_id=external_id,
        source_url=_normalize_facebook_url(source_url),
        post_url=post_url,
        post_text=clean_text(text),
        post_text_anonymized=safe_public_text(text),
        published_at=_parse_datetime(
            _first_value(item, ["published_at", "date", "time", "timestamp", "created_at"])
        ),
        comments_count=_first_int(item, ["comments_count", "num_comments", "comment_count", "comments"]),
        likes_count=_first_int(item, ["likes_count", "num_likes", "likes", "reactions_count", "reactions"]),
        shares_count=_first_int(item, ["shares_count", "num_shares", "shares"]),
        media_type=_first_str(item, ["media_type", "type", "attachment_type"]) or "unknown",
    )


def normalize_comment(item: dict[str, Any], fallback_post_url: str = "") -> NormalizedBrightComment:
    sanitized = strip_profile_fields(item)
    post_url = _first_str(sanitized, ["input.url", "post_url", "parent_url", "url"]) or fallback_post_url
    external_id = (
        _first_str(sanitized, ["comment_id", "id", "external_id", "comment_external_id"])
        or _first_str(sanitized, ["comment_url", "url"])
        or clean_text(_first_str(sanitized, ["comment_text", "text", "content", "message"]))[:120]
    )
    parent_id = _first_str(sanitized, ["parent_comment_id", "parent_id", "reply_to_id"])
    text = _first_str(sanitized, ["comment_text", "text", "content", "message"])
    return NormalizedBrightComment(
        external_comment_id=external_id,
        parent_comment_id=parent_id or None,
        post_url=post_url,
        comment_text=clean_text(text),
        comment_text_anonymized=safe_public_text(text),
        published_at=_parse_datetime(
            _first_value(sanitized, ["published_at", "date_created", "date", "time", "timestamp", "created_at"])
        ),
        likes_count=_first_int(sanitized, ["likes_count", "num_likes", "likes", "reactions_count"]),
        replies_count=_first_int(sanitized, ["replies_count", "num_replies", "reply_count", "replies"]),
    )


def strip_profile_fields(item: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in item.items() if key not in PROFILE_FIELDS_TO_DROP}


def _first_value(item: dict[str, Any], keys: list[str]) -> Any:
    for key in keys:
        value = _nested_value(item, key)
        if value is not None and value != "":
            return value
    return None


def _nested_value(item: dict[str, Any], key: str) -> Any:
    if "." not in key:
        return item.get(key)
    current: Any = item
    for part in key.split("."):
        if not isinstance(current, dict):
            return None
        current = current.get(part)
    return current


def _first_str(item: dict[str, Any], keys: list[str]) -> str:
    value = _first_value(item, keys)
    if value is None:
        return ""
    return str(value).strip()


def _first_int(item: dict[str, Any], keys: list[str]) -> int:
    value = _first_value(item, keys)
    if value is None:
        return 0
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, (int, float)):
        return int(value)
    text = str(value).replace(".", "").replace(",", "").strip()
    try:
        return int(text)
    except ValueError:
        return 0


def _parse_datetime(value: Any) -> datetime:
    if value is None or value == "":
        return datetime.now(timezone.utc)
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    if isinstance(value, (int, float)):
        timestamp = value / 1000 if value > 10_000_000_000 else value
        return datetime.fromtimestamp(timestamp, tz=timezone.utc)
    text = str(value).strip()
    if text.endswith("Z"):
        text = f"{text[:-1]}+00:00"
    try:
        parsed = datetime.fromisoformat(text)
        return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
    except ValueError:
        return datetime.now(timezone.utc)


def _normalize_facebook_url(url: str) -> str:
    if not url:
        return ""
    return url.split("?")[0].rstrip("/") + "/"
