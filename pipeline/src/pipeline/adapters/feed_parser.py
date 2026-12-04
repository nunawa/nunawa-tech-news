from calendar import timegm
from datetime import UTC, datetime
from html import unescape
from html.parser import HTMLParser
from typing import Any, override

import feedparser
from pydantic import HttpUrl, ValidationError

from pipeline.domain.models import RssArticle

MAX_CONTENT_LENGTH = 10_000


class FeedparserParser:
    def parse(self, data: bytes) -> list[RssArticle]:
        parsed = feedparser.parse(data)
        feed_title = str(parsed.feed.get("title") or "").strip() or None
        articles: list[RssArticle] = []
        for entry in parsed.entries:
            article = _to_article(entry, feed_title)
            if article is not None:
                articles.append(article)
        return articles


def _to_article(entry: dict[str, Any], feed_title: str | None) -> RssArticle | None:
    title = str(entry.get("title") or "").strip()
    link = str(entry.get("link") or "").strip()
    published_at = _published_at(entry)
    content = _content(entry)
    if not title or not link or published_at is None or not content:
        return None
    try:
        return RssArticle(
            title=title,
            link=HttpUrl(link),
            published_at=published_at,
            content=content,
            feed_title=feed_title,
        )
    except ValidationError:
        return None


def _published_at(entry: dict[str, Any]) -> datetime | None:
    parsed = entry.get("published_parsed") or entry.get("updated_parsed")
    if parsed is None:
        return None
    return datetime.fromtimestamp(timegm(parsed), tz=UTC)


def _content(entry: dict[str, Any]) -> str:
    for item in entry.get("content") or []:
        text = _plain_text(item.get("value") or "")
        if text:
            return text
    return _plain_text(entry.get("summary") or "")


def _plain_text(raw: str) -> str:
    return _remove_tags(raw).strip()[:MAX_CONTENT_LENGTH]


def _remove_tags(raw: str) -> str:
    text_extractor = _HTMLTextExtractor()
    text_extractor.feed(raw)
    text_extractor.close()
    extracted_text = text_extractor.text()
    decoded_text = unescape(extracted_text)
    return decoded_text


class _HTMLTextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self._parts: list[str] = []

    @override
    def handle_data(self, data: str) -> None:
        self._parts.append(data)

    def text(self) -> str:
        return "".join(self._parts)
