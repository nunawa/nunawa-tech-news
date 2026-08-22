from datetime import datetime

from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_qdrant import QdrantVectorStore
from langchain_text_splitters import TokenTextSplitter
from qdrant_client import QdrantClient
from qdrant_client.http.models import (
    Distance,
    FieldCondition,
    Filter,
    MatchValue,
    VectorParams,
)

from src.domain.models import RssArticle

CHUNK_SIZE = 512
CHUNK_OVERLAP = 77
EMBEDDING_BATCH_SIZE = 100


class QdrantStore:
    def __init__(
        self,
        client: QdrantClient,
        embeddings: Embeddings,
        collection_name: str = "tech-news",
        vector_size: int = 1024,
    ) -> None:
        self._client = client
        self._embeddings = embeddings
        self._collection_name = collection_name
        self._vector_size = vector_size
        self._vector_store: QdrantVectorStore | None = None

    def ensure_collection(self) -> None:
        if not self._client.collection_exists(self._collection_name):
            self._client.create_collection(
                collection_name=self._collection_name,
                vectors_config=VectorParams(
                    size=self._vector_size,
                    distance=Distance.COSINE,
                ),
            )
        self._vector_store = QdrantVectorStore(
            client=self._client,
            collection_name=self._collection_name,
            embedding=self._embeddings,
        )

    def find_by_link(self, link: str) -> bool:
        if not self._client.collection_exists(self._collection_name):
            return False
        points, _ = self._client.scroll(
            collection_name=self._collection_name,
            scroll_filter=Filter(
                must=[
                    FieldCondition(
                        key="metadata.link",
                        match=MatchValue(value=link),
                    )
                ]
            ),
            limit=1,
            with_payload=False,
            with_vectors=False,
        )
        return len(points) > 0

    def add(self, articles: list[RssArticle]) -> None:
        documents = [
            Document(
                page_content=f"# {article.title}\n\n{article.content}",
                metadata={
                    "title": article.title,
                    "publishDate": article.published_at.isoformat(),
                    "link": str(article.link),
                },
            )
            for article in articles
        ]
        splitter = TokenTextSplitter(
            chunk_size=CHUNK_SIZE,
            chunk_overlap=CHUNK_OVERLAP,
        )
        chunks = splitter.split_documents(documents)
        self._store().add_documents(chunks, batch_size=EMBEDDING_BATCH_SIZE)

    def search(self, prompt: str, since: datetime, k: int) -> list[RssArticle]:
        raise NotImplementedError

    def delete_collection(self) -> None:
        raise NotImplementedError

    def _store(self) -> QdrantVectorStore:
        if self._vector_store is None:
            raise RuntimeError("ensure_collection must be called before add")
        return self._vector_store
