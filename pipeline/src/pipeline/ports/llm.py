from datetime import datetime
from typing import Protocol

from pipeline.domain.models import CuratedFeed, RssArticle


class Summarizer(Protocol):
    def summarize(self, candidates: list[RssArticle], now: datetime) -> CuratedFeed: ...
