from typing import Protocol

from pipeline.domain.models import RssArticle


class FeedFetcher(Protocol):
    async def fetch(self, url: str) -> bytes: ...


class FeedParser(Protocol):
    def parse(self, data: bytes) -> list[RssArticle]: ...
