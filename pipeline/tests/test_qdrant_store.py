from datetime import UTC, datetime

from langchain_core.embeddings import Embeddings
from pydantic import HttpUrl
from qdrant_client import QdrantClient

from src.adapters.qdrant_store import QdrantStore
from src.domain.models import RssArticle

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
) -> RssArticle:
    return RssArticle(
        title=title,
        link=HttpUrl(link),
        published_at=datetime(2024, 1, 1, 0, 0, tzinfo=UTC),
        content=content,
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
    store.add([_article(title="T1", content="chunk body")])
    points, _ = client.scroll(collection_name=COLLECTION, with_payload=True)
    payload = points[0].payload

    assert len(points) >= 1
    assert payload is not None

    metadata = payload["metadata"]

    assert metadata["title"] == "T1"
    assert metadata["link"] == "https://example.com/hello"
    assert metadata["publishDate"] == "2024-01-01T00:00:00+00:00"
