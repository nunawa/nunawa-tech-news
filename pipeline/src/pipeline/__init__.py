import argparse
import asyncio
import sys
from collections.abc import Sequence
from datetime import UTC, datetime

import boto3
from langchain_openai import OpenAIEmbeddings
from langchain_openrouter import ChatOpenRouter
from qdrant_client import QdrantClient

from pipeline.adapters.aiohttp_fetcher import AiohttpFeedFetcher
from pipeline.adapters.cloudflare_deployer import CloudflareDeployTrigger
from pipeline.adapters.feed_parser import FeedparserParser
from pipeline.adapters.openrouter_summarizer import OpenRouterSummarizer
from pipeline.adapters.qdrant_store import QdrantStore
from pipeline.adapters.r2_storage import R2Storage
from pipeline.config.feeds import FEED_URLS
from pipeline.config.interests import INTERESTS
from pipeline.config.settings import Settings
from pipeline.usecases.collect import CollectArticles, CollectResult
from pipeline.usecases.summarize import SummarizeArticles


def main(argv: Sequence[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    if args.command == "collect":
        return _run_collect()
    return _run_summarize()


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="src.main")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("collect", help="fetch RSS and store embeddings")
    subparsers.add_parser("summarize", help="curate articles and publish feed")
    return parser


def _settings() -> Settings:
    # Use `# pyright:ignore` to prevent incorrect pyright errors
    # Reference: https://github.com/pydantic/pydantic-settings/issues/201#issuecomment-2531365340
    return Settings()  # pyright: ignore[reportCallIssue]


def _qdrant_store(settings: Settings) -> QdrantStore:
    return QdrantStore(
        client=QdrantClient(url=settings.qdrant_url, api_key=settings.qdrant_api_key),
        embeddings=OpenAIEmbeddings(
            model=settings.embedding_model,
            base_url=settings.lm_studio_base_url,
            api_key=settings.lm_studio_api_key,
            dimensions=settings.embedding_dimensions,
            check_embedding_ctx_length=False,
        ),
        vector_size=settings.embedding_dimensions,
    )


def _run_collect() -> int:
    settings = _settings()
    usecase = CollectArticles(
        fetcher=AiohttpFeedFetcher(),
        parser=FeedparserParser(),
        store=_qdrant_store(settings),
    )
    result = asyncio.run(usecase.execute(FEED_URLS))
    _print_failures(result)
    _print_result(result)
    return 0


def _run_summarize() -> int:
    settings = _settings()
    usecase = SummarizeArticles(
        store=_qdrant_store(settings),
        summarizer=OpenRouterSummarizer(
            ChatOpenRouter(
                model=settings.summary_model,
                api_key=settings.openrouter_api_key,
                reasoning={"effort": "low"},
            ),
            ChatOpenRouter(
                model=settings.fallback_model,
                api_key=settings.openrouter_api_key,
                reasoning={"effort": "low"},
            ),
        ),
        storage=R2Storage(
            boto3.client(
                "s3",
                endpoint_url=settings.s3_endpoint,
                aws_access_key_id=settings.aws_access_key_id,
                aws_secret_access_key=settings.aws_secret_access_key,
                region_name="auto",
            ),
            bucket=settings.s3_bucket,
        ),
        deployer=CloudflareDeployTrigger(settings.cloudflare_deploy_hook_url),
    )
    feed = asyncio.run(usecase.execute(INTERESTS, datetime.now(UTC)))
    print(f"articles: {len(feed.articles)}")
    return 0


def _print_failures(result: CollectResult) -> None:
    for failed in result.failed_feeds:
        print(f"failed: {failed.url}", file=sys.stderr)
        print(f"reason: {failed.reason}", file=sys.stderr)


def _print_result(result: CollectResult) -> None:
    print(f"ok: {result.feeds_ok}")
    print(f"failed: {result.feeds_failed}")
    print(f"parsed: {result.parsed}")
    print(f"added: {result.added}")
    print(f"skipped: {result.skipped}")


if __name__ == "__main__":
    sys.exit(main())
