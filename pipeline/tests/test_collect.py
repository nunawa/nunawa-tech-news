from datetime import UTC, datetime

from pydantic import HttpUrl

from pipeline.domain.models import ArticleSearchHit, RssArticle
from pipeline.usecases.collect import CollectArticles


class FakeFetcher:
    def __init__(
        self,
        bodies: dict[str, bytes],
        *,
        errors: dict[str, Exception] | None = None,
    ) -> None:
        self._bodies = bodies
        self._errors = errors or {}

    async def fetch(self, url: str) -> bytes:
        if url in self._errors:
            raise self._errors[url]
        return self._bodies[url]


class FakeParser:
    def __init__(self, articles: dict[bytes, list[RssArticle]]) -> None:
        self._articles = articles

    def parse(self, data: bytes) -> list[RssArticle]:
        return list(self._articles[data])


class FakeStore:
    def __init__(self, existing: set[str] | None = None) -> None:
        self.existing = existing or set()
        self.ensured = False
        self.added: list[RssArticle] = []

    def ensure_collection(self) -> None:
        self.ensured = True

    def find_by_link(self, link: str) -> bool:
        return link in self.existing

    def add(self, articles: list[RssArticle]) -> None:
        self.added.extend(articles)
        self.existing.update(str(article.link) for article in articles)

    def search(
        self, prompt: str, since: datetime, k: int = 10
    ) -> list[ArticleSearchHit]:
        raise NotImplementedError

    def delete_collection(self) -> None:
        raise NotImplementedError


def _article(
    link: str, title: str = "T", *, feed_title: str | None = None
) -> RssArticle:
    return RssArticle(
        title=title,
        link=HttpUrl(link),
        published_at=datetime(2024, 1, 1, tzinfo=UTC),
        content="body",
        feed_title=feed_title,
    )


async def test_adds_only_new_articles() -> None:
    a1 = _article("https://example.com/a")
    a2 = _article("https://example.com/b")
    store = FakeStore(existing={"https://example.com/a"})
    usecase = CollectArticles(
        FakeFetcher({"https://feed.example/1": b"one"}),
        FakeParser({b"one": [a1, a2]}),
        store,
    )

    result = await usecase.execute(["https://feed.example/1"])

    assert store.ensured is True
    assert store.added == [a2]
    assert result.parsed == 2
    assert result.added == 1
    assert result.skipped == 1
    assert result.feeds_ok == 1
    assert result.feeds_failed == 0


async def test_deduplicates_same_link_across_feeds() -> None:
    first = _article("https://example.com/shared", feed_title="First Feed")
    duplicate = _article("https://example.com/shared", feed_title="Second Feed")
    other = _article("https://example.com/other", feed_title="Second Feed")
    store = FakeStore()
    usecase = CollectArticles(
        FakeFetcher(
            {
                "https://feed.example/1": b"one",
                "https://feed.example/2": b"two",
            }
        ),
        FakeParser({b"one": [first], b"two": [duplicate, other]}),
        store,
    )

    result = await usecase.execute(["https://feed.example/1", "https://feed.example/2"])

    assert store.added == [first, other]
    assert result.parsed == 3
    assert result.added == 2
    assert result.skipped == 1


async def test_continues_after_one_feed_fails() -> None:
    kept = _article("https://example.com/kept")
    store = FakeStore()
    usecase = CollectArticles(
        FakeFetcher(
            {"https://feed.example/ok": b"ok"},
            errors={"https://feed.example/bad": RuntimeError("boom")},
        ),
        FakeParser({b"ok": [kept]}),
        store,
    )

    result = await usecase.execute(
        ["https://feed.example/bad", "https://feed.example/ok"]
    )

    assert store.added == [kept]
    assert result.feeds_ok == 1
    assert result.feeds_failed == 1
    assert result.failed_feeds[0].url == "https://feed.example/bad"
    assert result.failed_feeds[0].reason == "RuntimeError: boom"
