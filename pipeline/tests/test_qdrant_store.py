from datetime import UTC, datetime, timedelta

from langchain_core.embeddings import Embeddings
from pydantic import HttpUrl
from qdrant_client import QdrantClient
from qdrant_client.models import PointStruct

from pipeline.adapters.qdrant_store import QdrantStore
from pipeline.domain.models import ArticleSearchHit, RssArticle

COLLECTION = "test-tech-news"
VECTOR_SIZE = 8


class FakeEmbeddings(Embeddings):
    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [_vector(text) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        return _vector(text)


def _vector(text: str) -> list[float]:
    return [float(len(text) % 10), *[0.0] * (VECTOR_SIZE - 1)]


def _article(
    *,
    title: str = "Hello",
    link: str = "https://example.com/hello",
    content: str = "body",
    published_at: datetime | None = None,
    feed_title: str | None = None,
) -> RssArticle:
    return RssArticle(
        title=title,
        link=HttpUrl(link),
        published_at=published_at or datetime(2024, 1, 1, 0, 0, tzinfo=UTC),
        content=content,
        feed_title=feed_title,
    )


def _store() -> tuple[QdrantStore, QdrantClient]:
    client = QdrantClient(":memory:")
    store = QdrantStore(
        client,
        FakeEmbeddings(),
        collection_name=COLLECTION,
        vector_size=VECTOR_SIZE,
    )
    return store, client


def test_ensure_collection_creates_collection() -> None:
    store, client = _store()

    assert client.collection_exists(COLLECTION) is False

    store.ensure_collection()

    assert client.collection_exists(COLLECTION) is True


def test_find_by_link_after_add() -> None:
    store, _ = _store()
    store.ensure_collection()
    store.add([_article()])

    assert store.find_by_link("https://example.com/hello") is True
    assert store.find_by_link("https://example.com/missing") is False


def test_add_stores_metadata() -> None:
    store, client = _store()
    store.ensure_collection()
    store.add([_article(title="T1", content=" chunk" * 800, feed_title="Example Feed")])
    points, _ = client.scroll(collection_name=COLLECTION, with_payload=True)

    assert len(points) > 1
    for point in points:
        assert point.payload is not None
        assert point.payload["metadata"] == {
            "title": "T1",
            "link": "https://example.com/hello",
            "publishDate": "2024-01-01T00:00:00+00:00",
            "feedTitle": "Example Feed",
        }


def test_search_returns_article_search_hit() -> None:
    store, _ = _store()
    store.ensure_collection()
    store.add(
        [_article(title="Fresh", content="recent body", feed_title="Example Feed")]
    )

    results = store.search("query", since=datetime(2023, 1, 1, tzinfo=UTC), k=10)

    assert results == [
        ArticleSearchHit(
            title="Fresh",
            link=HttpUrl("https://example.com/hello"),
            published_at=datetime(2024, 1, 1, tzinfo=UTC),
            chunk_text="# Fresh\n\nrecent body",
            feed_title="Example Feed",
        )
    ]


def test_search_reads_points_written_without_feed_title() -> None:
    store, client = _store()
    store.ensure_collection()
    client.upsert(
        collection_name=COLLECTION,
        points=[
            PointStruct(
                id=1,
                vector=_vector("legacy chunk"),
                payload={
                    "page_content": "legacy chunk",
                    "metadata": {
                        "title": "Legacy",
                        "link": "https://example.com/legacy",
                        "publishDate": "2024-01-01T00:00:00+00:00",
                    },
                },
            )
        ],
    )

    results = store.search("query", since=datetime(2023, 1, 1, tzinfo=UTC))

    assert len(results) == 1
    assert results[0].chunk_text == "legacy chunk"
    assert results[0].feed_title is None


def test_search_filters_out_articles_older_than_since() -> None:
    store, _ = _store()
    store.ensure_collection()
    store.add(
        [
            _article(
                title="Old",
                link="https://example.com/old",
                content="old body",
                published_at=datetime(2023, 12, 1, tzinfo=UTC),
            )
        ]
    )

    results = store.search(
        "old body",
        since=datetime(2024, 1, 1, tzinfo=UTC) - timedelta(days=14),
        k=10,
    )

    assert all(
        article.published_at >= datetime(2024, 1, 1, tzinfo=UTC) - timedelta(days=14)
        for article in results
    )


def test_search_respects_k() -> None:
    store, _ = _store()
    store.ensure_collection()
    store.add(
        [
            _article(
                title="A",
                link="https://example.com/a",
                content="Lorem ipsum",
            ),
            _article(
                title="B",
                link="https://example.com/b",
                content="Aliquam lacinia",
            ),
        ]
    )

    results = store.search("Lorem ipsum", since=datetime(2023, 1, 1, tzinfo=UTC), k=1)

    assert len(results) == 1


def test_delete_collection_removes_collection() -> None:
    store, client = _store()
    store.ensure_collection()
    store.add([_article()])
    assert client.collection_exists(COLLECTION) is True

    store.delete_collection()

    assert client.collection_exists(COLLECTION) is False
