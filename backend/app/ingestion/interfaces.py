from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Union

MetadataValue = Union[str, int, float, bool]


@dataclass(frozen=True)
class IngestedComment:
    external_id: str
    external_author_id: str
    published_at: datetime
    text: str
    language: str = "es"
    metadata: dict[str, MetadataValue] = field(default_factory=dict)


@dataclass(frozen=True)
class IngestedPost:
    external_id: str
    source_account_url: str
    published_at: datetime
    text: str
    post_url: Optional[str] = None
    reactions_count: int = 0
    comments_count: int = 0
    shares_count: int = 0
    media_type: str = "text"
    comments: list[IngestedComment] = field(default_factory=list)
    metadata: dict[str, MetadataValue] = field(default_factory=dict)


class AuthorizedSocialContentAdapter(ABC):
    """Interface for authorized public-content providers.

    Implementations must use approved paths such as Meta Content Library API,
    Page Public Content Access, Pages API, Instagram Graph API, authorized
    vendors, or user-provided exports. No login automation or evasive scraping.
    """

    @abstractmethod
    def fetch_posts(self, source_account_url: str, since: Optional[datetime] = None) -> list[IngestedPost]:
        raise NotImplementedError

    @abstractmethod
    def fetch_comments(self, post_external_id: str) -> list[IngestedComment]:
        raise NotImplementedError


class NotConfiguredAuthorizedAdapter(AuthorizedSocialContentAdapter):
    def fetch_posts(self, source_account_url: str, since: Optional[datetime] = None) -> list[IngestedPost]:
        raise RuntimeError(
            "No authorized Meta/Instagram credentials are configured. Use mock or CSV importers."
        )

    def fetch_comments(self, post_external_id: str) -> list[IngestedComment]:
        raise RuntimeError(
            "No authorized Meta/Instagram credentials are configured. Use mock or CSV importers."
        )
