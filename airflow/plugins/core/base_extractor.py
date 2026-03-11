from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class RawPost:
    post_id: str
    platform: str
    title: str
    url: str
    publish_date: str
    author_id: str
    view_count: int
    like_count: int
    comment_count: int
    tenant_id: str
    extra: dict = field(default_factory=dict)


@dataclass
class RawComment:
    comment_id: str
    post_id: str
    platform: str
    text_original: str
    author_id: str
    published_at: str
    like_count: int
    is_reply: bool
    parent_comment_id: Optional[str]
    tenant_id: str
    extra: dict = field(default_factory=dict)


class BasePlatformConnector(ABC):

    def __init__(self, tenant_id: str, api_key: str):
        self.tenant_id = tenant_id
        self.api_key = api_key

    @abstractmethod
    def get_platform_name(self) -> str:
        pass

    @abstractmethod
    def search(self, keywords: List[str], date_from: str, date_to: str) -> List[RawPost]:
        pass

    @abstractmethod
    def get_comments(self, post_id: str, max_results: int = 100) -> List[RawComment]:
        pass
