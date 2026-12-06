"""collect -> summarize のE2Eテスト（実RSS/実Embedding/実LLM）。

実行方法:
    uv run pytest -m e2e -s tests/e2e/

- デフォルトの `uv run pytest` では、pyprojectのaddoptsによって除外される。
- R2/デプロイは対象外とし、インメモリFakeを注入する。
- Qdrantは本番とは別collection名（`e2e-xxxxxxxx`）で作成し、終了時に必ず削除する。
- LLMは `E2E_SUMMARY_MODEL`（既定: minimax/minimax-m3:free）をprimary/fallback両方に使う。
"""

import json
import os
import re
import uuid
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path

import pytest
from langchain_openai import OpenAIEmbeddings
from langchain_openrouter import ChatOpenRouter
from qdrant_client import QdrantClient

from pipeline.adapters.aiohttp_fetcher import AiohttpFeedFetcher
from pipeline.adapters.feed_parser import MAX_CONTENT_LENGTH, FeedparserParser
from pipeline.adapters.openrouter_summarizer import OpenRouterSummarizer
from pipeline.adapters.qdrant_store import QdrantStore
from pipeline.config.interests import INTERESTS
from pipeline.config.settings import Settings
from pipeline.config.summarize_prompt import build_candidate_prompt, build_system_prompt
from pipeline.domain.models import ArticleSearchHit, CuratedFeed
from pipeline.usecases.collect import CollectArticles
from pipeline.usecases.summarize import SEARCH_K, SEARCH_WINDOW, SummarizeArticles

pytestmark = pytest.mark.e2e

E2E_FEED_URLS: list[str] = [
    "https://www.upvote-rss.com/?platform=hacker-news&community=beststories&averagePostsPerDay=50&content=&view=rss",
    "https://rss.slashdot.org/Slashdot/slashdotMain",
    "https://techcrunch.com/feed/",
]

E2E_SUMMARY_MODEL = os.environ.get("E2E_SUMMARY_MODEL", "minimax/minimax-m3:free")

_TAG_RE = re.compile(r"</?[a-zA-Z][^>]*>")


class _FakeStorage:
    """R2の代わり。upload/copy内容をキャプチャするだけで外部通信しない。"""

    def __init__(self) -> None:
        self.uploads: list[tuple[str, str]] = []
        self.copies: list[tuple[str, str]] = []

    def upload(self, key: str, data: str) -> None:
        self.uploads.append((key, data))

    def copy(self, src: str, dst: str) -> None:
        self.copies.append((src, dst))


class _FakeDeployer:
    def __init__(self) -> None:
        self.triggered = 0

    async def trigger(self) -> None:
        self.triggered += 1


class _CapturingSummarizer:
    """実LLMに委譲しつつ、LLMへの入力（candidates）を記録するラッパー。"""

    def __init__(self, real: OpenRouterSummarizer) -> None:
        self._real = real
        self.candidates: list[ArticleSearchHit] | None = None

    def summarize(
        self, candidates: list[ArticleSearchHit], now: datetime
    ) -> CuratedFeed:
        self.candidates = list(candidates)
        return self._real.summarize(candidates, now)


def _dump(path: Path, data: str) -> None:
    path.write_text(data, encoding="utf-8")


@pytest.fixture
def settings() -> Settings:
    # `# pyright:ignore` to prevent incorrect pyright errors
    # Reference: https://github.com/pydantic/pydantic-settings/issues/201#issuecomment-2531365340
    return Settings()  # pyright: ignore[reportCallIssue]


@pytest.fixture
def e2e_store(settings: Settings) -> Iterator[QdrantStore]:
    client = QdrantClient(url=settings.qdrant_url, api_key=settings.qdrant_api_key)
    store = QdrantStore(
        client=client,
        embeddings=OpenAIEmbeddings(
            model=settings.embedding_model,
            base_url=settings.lm_studio_base_url,
            api_key=settings.lm_studio_api_key,
            dimensions=settings.embedding_dimensions,
            check_embedding_ctx_length=False,
        ),
        collection_name=f"e2e-{uuid.uuid4().hex[:8]}",
        vector_size=settings.embedding_dimensions,
    )
    try:
        yield store
    finally:
        store.delete_collection()
        client.close()


async def test_collect_to_summarize_e2e(
    settings: Settings, e2e_store: QdrantStore, tmp_path: Path
) -> None:
    now = datetime.now(UTC)

    # collect（実RSS取得＋実パース＋実Embedding）
    collect = CollectArticles(
        fetcher=AiohttpFeedFetcher(),
        parser=FeedparserParser(),
        store=e2e_store,
    )
    result = await collect.execute(E2E_FEED_URLS)
    _dump(
        tmp_path / "collect_result.json",
        json.dumps(
            {
                "feeds_ok": result.feeds_ok,
                "feeds_failed": result.feeds_failed,
                "parsed": result.parsed,
                "added": result.added,
                "skipped": result.skipped,
                "failed_feeds": [
                    {"url": f.url, "reason": f.reason} for f in result.failed_feeds
                ],
            },
            ensure_ascii=False,
            indent=2,
        ),
    )

    # 全フィードがリトライ込みで取得できること
    assert result.feeds_ok == len(E2E_FEED_URLS), (
        f"failed feeds: {[(f.url, f.reason) for f in result.failed_feeds]}"
    )
    assert result.parsed > 0
    assert result.added > 0

    # ベクトル化され、検索できること
    since = now - SEARCH_WINDOW
    hits: list[ArticleSearchHit] = []
    for interest in INTERESTS:
        found = e2e_store.search(interest.search_prompt, since, SEARCH_K)
        hits.extend(found)
    assert len(hits) > 0, "Qdrantへのベクトル化・検索結果が0件"

    # 検索ヒットのデータ形式検証
    for article in hits:
        assert article.title.strip() != ""
        assert str(article.link).startswith("http")
        assert article.published_at.tzinfo is not None
        assert article.chunk_text.strip() != ""
        assert len(article.chunk_text) <= MAX_CONTENT_LENGTH
        assert _TAG_RE.search(article.chunk_text) is None, (
            f"HTMLタグが残っている: {article.link}"
        )
    _dump(
        tmp_path / "candidates.json",
        json.dumps(
            [
                {
                    "title": a.title,
                    "link": str(a.link),
                    "published_at": a.published_at.isoformat(),
                    "chunk_text": a.chunk_text[:500],
                    "feed_title": a.feed_title,
                }
                for a in hits
            ],
            ensure_ascii=False,
            indent=2,
        ),
    )

    # summarize（実LLM）
    summarizer = _CapturingSummarizer(
        OpenRouterSummarizer(
            ChatOpenRouter(
                model=E2E_SUMMARY_MODEL,
                api_key=settings.openrouter_api_key,
                reasoning={"effort": "low"},
            ),
            ChatOpenRouter(
                model=E2E_SUMMARY_MODEL,
                api_key=settings.openrouter_api_key,
                reasoning={"effort": "low"},
            ),
        )
    )
    storage = _FakeStorage()
    deployer = _FakeDeployer()
    feed = await SummarizeArticles(e2e_store, summarizer, storage, deployer).execute(
        INTERESTS, now
    )

    # LLM入出力の保存
    assert summarizer.candidates is not None
    _dump(
        tmp_path / "system_prompt.txt",
        build_system_prompt(now.strftime("%Y-%m-%d"), 10),
    )
    candidate_prompt, _ = build_candidate_prompt(INTERESTS, summarizer.candidates)
    _dump(tmp_path / "human_prompt.txt", candidate_prompt)
    assert storage.uploads, "feed.json相当のuploadがない"
    _dump(tmp_path / "feed.json", storage.uploads[0][1])
    print(f"\nE2E model: {E2E_SUMMARY_MODEL}")
    print(f"E2E artifacts: {tmp_path}")

    # LLM出力の検証
    assert len(feed.articles) >= 10
    candidate_links = {str(a.link) for a in summarizer.candidates}
    for article in feed.articles:
        assert article.title.strip() != ""
        assert article.original_title.strip() != ""
        assert article.content.strip() != ""
        assert str(article.link) in candidate_links, (
            f"候補にないlinkを出力: {article.link}"
        )
    assert deployer.triggered == 1
