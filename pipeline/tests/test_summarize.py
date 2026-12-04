from datetime import UTC, datetime

import pytest
from pydantic import HttpUrl

from pipeline.domain.models import ArticleSearchHit, CuratedFeed, Interest, RssArticle
from pipeline.usecases.summarize import SummarizeArticles


class FakeStore:
    def __init__(
        self, results: dict[str, list[ArticleSearchHit]] | None = None
    ) -> None:
        self.results = results or {}
        self.ensured = False
        self.deleted = False
        self.searches: list[tuple[str, datetime, int]] = []

    def ensure_collection(self) -> None:
        self.ensured = True

    def find_by_link(self, link: str) -> bool:
        raise NotImplementedError

    def add(self, articles: list[RssArticle]) -> None:
        raise NotImplementedError

    def search(
        self, prompt: str, since: datetime, k: int = 10
    ) -> list[ArticleSearchHit]:
        self.searches.append((prompt, since, k))
        return list(self.results.get(prompt, []))

    def delete_collection(self) -> None:
        self.deleted = True


class FakeSummarizer:
    def __init__(self, feed: CuratedFeed) -> None:
        self.feed = feed
        self.candidates: list[ArticleSearchHit] | None = None
        self.now: datetime | None = None

    def summarize(
        self, candidates: list[ArticleSearchHit], now: datetime
    ) -> CuratedFeed:
        self.candidates = candidates
        self.now = now
        return self.feed


class FakeStorage:
    def __init__(self) -> None:
        self.uploads: list[tuple[str, str]] = []
        self.copies: list[tuple[str, str]] = []

    def upload(self, key: str, data: str) -> None:
        self.uploads.append((key, data))

    def copy(self, src: str, dst: str) -> None:
        self.copies.append((src, dst))


class FakeDeployer:
    def __init__(self) -> None:
        self.triggered = 0

    async def trigger(self) -> None:
        self.triggered += 1


def _hit(link: str, title: str = "T") -> ArticleSearchHit:
    return ArticleSearchHit(
        title=title,
        link=HttpUrl(link),
        published_at=datetime(2024, 1, 1, tzinfo=UTC),
        chunk_text="body",
    )


def _feed(
    count: int = 10, *, link: str = "https://real-site.example/{i}"
) -> CuratedFeed:
    return CuratedFeed.model_validate(
        {
            "articles": [
                {
                    "title": f"日本語タイトル{i}",
                    "originalTitle": f"Original Title {i}",
                    "link": link.format(i=i),
                    "publishDate": "2024-01-01T00:00:00+00:00",
                    "content": f"要約{i}",
                }
                for i in range(count)
            ]
        }
    )


async def test_searches_each_interest_and_publishes() -> None:
    now = datetime(2024, 1, 15, tzinfo=UTC)
    a = _hit("https://news.example/1", title="A")
    b = _hit("https://news.example/2", title="B")
    interests = [
        Interest(name="A", search_prompt="prompt-a"),
        Interest(name="B", search_prompt="prompt-b"),
    ]
    store = FakeStore({"prompt-a": [a], "prompt-b": [b]})
    summarizer = FakeSummarizer(_feed())
    storage = FakeStorage()
    deployer = FakeDeployer()
    usecase = SummarizeArticles(store, summarizer, storage, deployer)

    result = await usecase.execute(interests, now)

    assert store.ensured is True
    assert store.searches == [
        ("prompt-a", datetime(2024, 1, 1, tzinfo=UTC), 10),
        ("prompt-b", datetime(2024, 1, 1, tzinfo=UTC), 10),
    ]
    assert summarizer.candidates == [a, b]
    assert summarizer.now == now
    assert result == summarizer.feed
    assert len(storage.uploads) == 1
    assert storage.uploads[0][0] == "feed.json"
    assert '"originalTitle"' in storage.uploads[0][1]
    assert '"publishDate"' in storage.uploads[0][1]
    assert storage.copies == [("feed.json", "archive/feed-2024-01-15.json")]
    assert store.deleted is True
    assert deployer.triggered == 1


async def test_example_com_aborts_before_upload() -> None:
    store = FakeStore()
    summarizer = FakeSummarizer(_feed(link="https://example.com/{i}"))
    storage = FakeStorage()
    deployer = FakeDeployer()
    usecase = SummarizeArticles(store, summarizer, storage, deployer)

    with pytest.raises(RuntimeError, match="example.com"):
        await usecase.execute([], datetime(2024, 1, 15, tzinfo=UTC))

    assert summarizer.candidates == []
    assert storage.uploads == []
    assert storage.copies == []
    assert store.deleted is False
    assert deployer.triggered == 0


async def test_too_few_articles_aborts_before_upload() -> None:
    store = FakeStore()
    summarizer = FakeSummarizer(_feed(count=9))
    storage = FakeStorage()
    deployer = FakeDeployer()
    usecase = SummarizeArticles(store, summarizer, storage, deployer)

    with pytest.raises(RuntimeError, match="got 9"):
        await usecase.execute([], datetime(2024, 1, 15, tzinfo=UTC))

    assert storage.uploads == []
    assert store.deleted is False
    assert deployer.triggered == 0
