from dataclasses import dataclass

from pydantic import AwareDatetime, BaseModel, ConfigDict, HttpUrl
from pydantic.alias_generators import to_camel
from pydantic.dataclasses import dataclass as pydantic_dataclass


@dataclass(frozen=True)
class Interest:
    name: str
    search_prompt: str


@pydantic_dataclass(frozen=True)
class RssArticle:
    title: str
    link: HttpUrl
    published_at: AwareDatetime
    content: str
    feed_title: str | None = None


@pydantic_dataclass(frozen=True)
class ArticleSearchHit:
    title: str
    link: HttpUrl
    published_at: AwareDatetime
    chunk_text: str
    feed_title: str | None = None


class CuratedArticle(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    title: str
    original_title: str
    link: HttpUrl
    publish_date: AwareDatetime
    content: str


class CuratedFeed(BaseModel):
    articles: list[CuratedArticle]
