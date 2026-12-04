from datetime import datetime, timedelta

from pipeline.domain.models import ArticleSearchHit, CuratedFeed, Interest
from pipeline.ports.deployer import DeployTrigger
from pipeline.ports.llm import Summarizer
from pipeline.ports.storage import ObjectStorage
from pipeline.ports.vector_store import VectorStore

SEARCH_WINDOW = timedelta(days=14)
SEARCH_K = 10
MIN_ARTICLES = 10
FEED_KEY = "feed.json"


class SummarizeArticles:
    def __init__(
        self,
        store: VectorStore,
        summarizer: Summarizer,
        storage: ObjectStorage,
        deployer: DeployTrigger,
    ) -> None:
        self._store = store
        self._summarizer = summarizer
        self._storage = storage
        self._deployer = deployer

    async def execute(self, interests: list[Interest], now: datetime) -> CuratedFeed:
        self._store.ensure_collection()
        since = now - SEARCH_WINDOW
        candidates: list[ArticleSearchHit] = []
        for interest in interests:
            candidates.extend(
                self._store.search(interest.search_prompt, since, SEARCH_K)
            )

        feed = self._summarizer.summarize(candidates, now)
        _reject_if_hallucinated(feed)

        self._storage.upload(FEED_KEY, feed.model_dump_json(by_alias=True))
        self._storage.copy(FEED_KEY, f"archive/feed-{now.strftime('%Y-%m-%d')}.json")
        self._store.delete_collection()
        await self._deployer.trigger()
        return feed


def _reject_if_hallucinated(
    feed: CuratedFeed, *, min_articles: int = MIN_ARTICLES
) -> None:
    if len(feed.articles) < min_articles:
        raise RuntimeError(
            f"hallucination guard: expected at least {min_articles} articles, "
            f"got {len(feed.articles)}"
        )
    if any("example.com" in str(article.link) for article in feed.articles):
        raise RuntimeError("hallucination guard: feed contains example.com link")
