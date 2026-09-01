from datetime import UTC, datetime

import pytest
from pydantic import SecretStr

from pipeline import main
from pipeline.adapters.aiohttp_fetcher import AiohttpFeedFetcher
from pipeline.adapters.cloudflare_deployer import CloudflareDeployTrigger
from pipeline.adapters.feed_parser import FeedparserParser
from pipeline.adapters.openrouter_summarizer import OpenRouterSummarizer
from pipeline.adapters.qdrant_store import QdrantStore
from pipeline.adapters.r2_storage import R2Storage
from pipeline.config.feeds import FEED_URLS
from pipeline.config.interests import INTERESTS
from pipeline.domain.models import CuratedFeed
from pipeline.usecases.collect import CollectResult, FailedFeed


class FakeSettings:
    qdrant_url = "http://localhost:6333"
    qdrant_api_key = "test"
    embedding_model = "test-model"
    lm_studio_base_url = "http://localhost:1234/v1"
    lm_studio_api_key = SecretStr("test")
    embedding_dimensions = 1024
    openrouter_api_key = "test"
    summary_model = "test/summary"
    fallback_model = "test/fallback"
    s3_endpoint = "https://s3.example"
    s3_bucket = "technews-feed"
    aws_access_key_id = "id"
    aws_secret_access_key = "secret"
    cloudflare_deploy_hook_url = "https://deploy.example/hook"


class FakeCollectArticles:
    def __init__(self, fetcher: object, parser: object, store: object) -> None:
        self.fetcher = fetcher
        self.parser = parser
        self.store = store
        self.feed_urls: list[str] | None = None

    async def execute(self, feed_urls: list[str]) -> CollectResult:
        self.feed_urls = feed_urls
        return CollectResult(
            feeds_ok=1,
            feeds_failed=1,
            parsed=2,
            added=1,
            skipped=1,
            failed_feeds=(
                FailedFeed(url="https://example.com/", reason="RuntimeError: boom"),
            ),
        )


class FakeChatOpenRouter:
    def __init__(self, **kwargs: object) -> None:
        self.kwargs = kwargs


class FakeSummarizeArticles:
    def __init__(
        self,
        store: object,
        summarizer: object,
        storage: object,
        deployer: object,
    ) -> None:
        self.store = store
        self.summarizer = summarizer
        self.storage = storage
        self.deployer = deployer
        self.interests: object | None = None
        self.now: datetime | None = None

    async def execute(self, interests: object, now: datetime) -> CuratedFeed:
        self.interests = interests
        self.now = now
        return CuratedFeed.model_validate(
            {
                "articles": [
                    {
                        "title": "t",
                        "originalTitle": "T",
                        "link": "https://real-site.example/1",
                        "publishDate": "2024-01-01T00:00:00+00:00",
                        "content": "c",
                    }
                ]
            }
        )


def test_requires_subcommand() -> None:
    with pytest.raises(SystemExit) as exc_info:
        main([])
    assert exc_info.value.code == 2


def test_rejects_unknown_command() -> None:
    with pytest.raises(SystemExit) as exc_info:
        main(["unknown"])
    assert exc_info.value.code == 2


def test_rejects_both_commands() -> None:
    with pytest.raises(SystemExit) as exc_info:
        main(["collect", "summarize"])
    assert exc_info.value.code == 2


def test_collect_wires_adapters_and_prints_result(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    created: list[FakeCollectArticles] = []

    def collect_articles(
        fetcher: object, parser: object, store: object
    ) -> FakeCollectArticles:
        usecase = FakeCollectArticles(fetcher, parser, store)
        created.append(usecase)
        return usecase

    monkeypatch.setattr("pipeline.Settings", FakeSettings)
    monkeypatch.setattr("pipeline.CollectArticles", collect_articles)

    assert main(["collect"]) == 0

    assert len(created) == 1
    usecase = created[0]
    assert isinstance(usecase.fetcher, AiohttpFeedFetcher)
    assert isinstance(usecase.parser, FeedparserParser)
    assert isinstance(usecase.store, QdrantStore)
    assert usecase.feed_urls == FEED_URLS

    captured = capsys.readouterr()
    assert captured.out == "ok: 1\nfailed: 1\nparsed: 2\nadded: 1\nskipped: 1\n"
    assert captured.err == "failed: https://example.com/\nreason: RuntimeError: boom\n"


def test_summarize_wires_adapters_and_prints_result(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    created: list[FakeSummarizeArticles] = []

    def summarize_articles(
        store: object,
        summarizer: object,
        storage: object,
        deployer: object,
    ) -> FakeSummarizeArticles:
        usecase = FakeSummarizeArticles(store, summarizer, storage, deployer)
        created.append(usecase)
        return usecase

    monkeypatch.setattr("pipeline.Settings", FakeSettings)
    monkeypatch.setattr("pipeline.SummarizeArticles", summarize_articles)
    monkeypatch.setattr("pipeline.ChatOpenRouter", FakeChatOpenRouter)

    assert main(["summarize"]) == 0

    assert len(created) == 1
    usecase = created[0]
    assert isinstance(usecase.store, QdrantStore)
    assert isinstance(usecase.summarizer, OpenRouterSummarizer)
    assert isinstance(usecase.storage, R2Storage)
    assert isinstance(usecase.deployer, CloudflareDeployTrigger)
    assert usecase.interests == INTERESTS
    assert usecase.now is not None
    assert usecase.now.tzinfo is UTC

    captured = capsys.readouterr()
    assert captured.out == "articles: 1\n"
    assert captured.err == ""
