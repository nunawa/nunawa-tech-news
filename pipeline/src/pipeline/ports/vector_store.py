from datetime import datetime
from typing import Protocol

from pipeline.domain.models import ArticleSearchHit, RssArticle


class VectorStore(Protocol):
    def ensure_collection(self) -> None: ...

    def find_by_link(self, link: str) -> bool: ...

    def add(self, articles: list[RssArticle]) -> None: ...

    def search(
        self, prompt: str, since: datetime, k: int = 10
    ) -> list[ArticleSearchHit]: ...

    def delete_collection(self) -> None: ...
