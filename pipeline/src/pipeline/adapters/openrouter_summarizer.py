from datetime import datetime

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.runnables import RunnableLambda
from pydantic import BaseModel

from pipeline.config.summarize_prompt import (
    build_candidate_prompt,
    build_system_prompt,
)
from pipeline.domain.models import ArticleSearchHit, CuratedArticle, CuratedFeed


class DigestArticle(BaseModel):
    article_id: int
    title: str
    summary: str


class Digest(BaseModel):
    articles: list[DigestArticle]


class OpenRouterSummarizer:
    def __init__(
        self,
        model: BaseChatModel,
        fallback_model: BaseChatModel,
        *,
        output_count: int = 10,
    ) -> None:
        self._model = model
        self._fallback_model = fallback_model
        self._output_count = output_count

    def summarize(
        self, candidates: list[ArticleSearchHit], now: datetime
    ) -> CuratedFeed:
        candidate_prompt, articles_by_id = build_candidate_prompt(candidates)
        distinct_count = len(articles_by_id)
        if distinct_count < self._output_count:
            raise RuntimeError(
                f"expected at least {self._output_count} distinct candidates, "
                f"got {distinct_count}"
            )

        today = now.strftime("%Y-%m-%d")
        system_prompt = build_system_prompt(today, self._output_count)
        messages = [
            SystemMessage(system_prompt),
            HumanMessage(candidate_prompt),
        ]

        def build_feed_from_model_output(model_output: object) -> CuratedFeed:
            digest = Digest.model_validate(model_output)
            return self._build_feed(digest, articles_by_id)

        build_feed = RunnableLambda(build_feed_from_model_output)
        primary_model = self._model.with_structured_output(Digest)
        fallback_model = self._fallback_model.with_structured_output(Digest)

        primary_chain = primary_model | build_feed
        fallback_chain = fallback_model | build_feed
        chain = primary_chain.with_fallbacks([fallback_chain])

        feed = chain.invoke(messages)
        return feed

    def _build_feed(
        self, digest: Digest, articles_by_id: dict[int, ArticleSearchHit]
    ) -> CuratedFeed:
        if len(digest.articles) != self._output_count:
            raise RuntimeError(
                f"expected {self._output_count} selected articles, "
                f"got {len(digest.articles)}"
            )

        articles: list[CuratedArticle] = []
        seen_ids: set[int] = set()
        for article in digest.articles:
            article_id = article.article_id
            if article_id in seen_ids:
                raise RuntimeError(f"duplicate article ID: {article_id}")
            source = articles_by_id.get(article_id)
            if source is None:
                raise RuntimeError(f"unknown article ID: {article_id}")
            if not article.title.strip() or not article.summary.strip():
                raise RuntimeError(
                    f"empty title or summary for article ID: {article_id}"
                )
            seen_ids.add(article_id)
            articles.append(
                CuratedArticle(
                    title=article.title,
                    original_title=source.title,
                    link=source.link,
                    publish_date=source.published_at,
                    content=article.summary,
                )
            )
        return CuratedFeed(articles=articles)
