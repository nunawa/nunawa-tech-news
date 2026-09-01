from dataclasses import dataclass

import aiohttp

from pipeline.domain.models import RssArticle
from pipeline.ports.feed import FeedFetcher, FeedParser
from pipeline.ports.vector_store import VectorStore


@dataclass(frozen=True)
class FailedFeed:
    url: str
    reason: str


@dataclass(frozen=True)
class CollectResult:
    feeds_ok: int
    feeds_failed: int
    parsed: int
    added: int
    skipped: int
    failed_feeds: tuple[FailedFeed, ...]


class CollectArticles:
    def __init__(
        self,
        fetcher: FeedFetcher,
        parser: FeedParser,
        store: VectorStore,
    ) -> None:
        self._fetcher = fetcher
        self._parser = parser
        self._store = store

    async def execute(self, feed_urls: list[str]) -> CollectResult:
        self._store.ensure_collection()
        parsed: list[RssArticle] = []
        failed_feeds: list[FailedFeed] = []

        for url in feed_urls:
            try:
                data = await self._fetcher.fetch(url)
                parsed.extend(self._parser.parse(data))
            except (
                aiohttp.ClientResponseError,
                aiohttp.ClientError,
                TimeoutError,
                RuntimeError,
            ) as error:
                failed_feeds.append(
                    FailedFeed(url=url, reason=f"{type(error).__name__}: {error}")
                )

        to_add = _unique_new(parsed, self._store)
        if to_add:
            self._store.add(to_add)

        return CollectResult(
            feeds_ok=len(feed_urls) - len(failed_feeds),
            feeds_failed=len(failed_feeds),
            parsed=len(parsed),
            added=len(to_add),
            skipped=len(parsed) - len(to_add),
            failed_feeds=tuple(failed_feeds),
        )


def _unique_new(articles: list[RssArticle], store: VectorStore) -> list[RssArticle]:
    """
    Return a list of articles that are not already in the store and have unique links.
    """
    seen: set[str] = set()
    to_add: list[RssArticle] = []
    for article in articles:
        link = str(article.link)
        if link in seen or store.find_by_link(link):
            continue
        seen.add(link)
        to_add.append(article)

    return to_add
