import pytest
from pydantic import SecretStr

from src.adapters.aiohttp_fetcher import AiohttpFeedFetcher
from src.adapters.feed_parser import FeedparserParser
from src.adapters.qdrant_store import QdrantStore
from src.config.feeds import FEED_URLS
from src.main import main
from src.usecases.collect import CollectResult, FailedFeed


class FakeSettings:
    qdrant_url = "http://localhost:6333"
    qdrant_api_key = "test"
    embedding_model = "test-model"
    lm_studio_base_url = "http://localhost:1234/v1"
    lm_studio_api_key = SecretStr("test")
    embedding_dimensions = 1024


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

    monkeypatch.setattr("src.main.Settings", FakeSettings)
    monkeypatch.setattr("src.main.CollectArticles", collect_articles)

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


def test_summarize_exits_unimplemented(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["summarize"]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "summarize is not implemented" in captured.err
