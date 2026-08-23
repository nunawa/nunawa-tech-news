import argparse
import asyncio
import sys
from collections.abc import Sequence

from langchain_openai import OpenAIEmbeddings
from qdrant_client import QdrantClient

from src.adapters.aiohttp_fetcher import AiohttpFeedFetcher
from src.adapters.feed_parser import FeedparserParser
from src.adapters.qdrant_store import QdrantStore
from src.config.feeds import FEED_URLS
from src.config.settings import Settings
from src.usecases.collect import CollectArticles, CollectResult


def main(argv: Sequence[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    if args.command == "collect":
        return _run_collect()
    print("summarize is not implemented", file=sys.stderr)
    return 1


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="src.main")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("collect", help="fetch RSS and store embeddings")
    subparsers.add_parser("summarize", help="curate articles and publish feed")
    return parser


def _run_collect() -> int:
    # Use `# pyright:ignore` to prevent incorrect pyright errors
    # Reference: https://github.com/pydantic/pydantic-settings/issues/201#issuecomment-2531365340
    settings = Settings()  # pyright: ignore[reportCallIssue]
    store = QdrantStore(
        client=QdrantClient(url=settings.qdrant_url, api_key=settings.qdrant_api_key),
        embeddings=OpenAIEmbeddings(
            model=settings.embedding_model,
            base_url=settings.lm_studio_base_url,
            api_key=settings.lm_studio_api_key,
            dimensions=settings.embedding_dimensions,
            check_embedding_ctx_length=False,
        ),
        collection_name="tech-news-test",
    )
    usecase = CollectArticles(
        fetcher=AiohttpFeedFetcher(),
        parser=FeedparserParser(),
        store=store,
    )
    result = asyncio.run(usecase.execute(FEED_URLS))
    _print_failures(result)
    _print_result(result)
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
