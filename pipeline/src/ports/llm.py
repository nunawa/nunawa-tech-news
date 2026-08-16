from typing import Protocol

from src.domain.models import CuratedFeed, Interest, RssArticle


class Summarizer(Protocol):
    def summarize(
        self, interests: list[Interest], candidates: list[RssArticle]
    ) -> CuratedFeed: ...
