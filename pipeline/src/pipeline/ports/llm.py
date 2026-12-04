from datetime import datetime
from typing import Protocol

from pipeline.domain.models import ArticleSearchHit, CuratedFeed


class Summarizer(Protocol):
    def summarize(
        self, candidates: list[ArticleSearchHit], now: datetime
    ) -> CuratedFeed: ...
