import json
from datetime import UTC, datetime
from typing import Any

import pytest
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.runnables import RunnableLambda
from pydantic import BaseModel, HttpUrl

from pipeline.adapters.openrouter_summarizer import OpenRouterSummarizer
from pipeline.domain.models import ArticleSearchHit

NOW = datetime(2024, 1, 15, tzinfo=UTC)


class FakeStructuredChatModel(BaseChatModel):
    """Fake chat model whose `with_structured_output` parses a fixed response."""

    response: dict[str, list[dict[str, str]]]
    messages: list[BaseMessage] | None = None

    @property
    def _llm_type(self) -> str:
        return "fake-structured-chat-model"

    def _generate(self, *args: Any, **kwargs: Any) -> ChatResult:
        return ChatResult(generations=[ChatGeneration(message=AIMessage(content=""))])

    def with_structured_output(self, schema: Any, **kwargs: Any) -> Any:
        def _invoke(messages: list[BaseMessage]) -> BaseModel:
            self.messages = messages
            return schema.model_validate(self.response)

        return RunnableLambda(_invoke)


def _model(*article_ids: str) -> FakeStructuredChatModel:
    return FakeStructuredChatModel(
        response={
            "articles": [
                {
                    "article_id": article_id,
                    "title": f"日本語タイトル {article_id}",
                    "summary": f"要約 {article_id}",
                }
                for article_id in article_ids
            ]
        }
    )


def _hit(
    link: str,
    title: str = "T",
    *,
    day: int = 1,
    chunk_text: str = "body",
    feed_title: str | None = None,
) -> ArticleSearchHit:
    return ArticleSearchHit(
        title=title,
        link=HttpUrl(link),
        published_at=datetime(2024, 1, day, tzinfo=UTC),
        chunk_text=chunk_text,
        feed_title=feed_title,
    )


def test_summarize_preserves_selection_order_and_restores_source_metadata() -> None:
    primary = _model("A02", "A01")
    fallback = _model()
    summarizer = OpenRouterSummarizer(primary, fallback, output_count=2)
    candidates = [
        _hit("https://news.example/one", "Candidate One (news.example)"),
        _hit("https://news.example/two?q=source", "Candidate Two", day=2),
    ]

    feed = summarizer.summarize(candidates, NOW)

    assert [
        (article.original_title, article.link, article.publish_date)
        for article in feed.articles
    ] == [
        (source.title, source.link, source.published_at)
        for source in reversed(candidates)
    ]
    assert [(article.title, article.content) for article in feed.articles] == [
        ("日本語タイトル A02", "要約 A02"),
        ("日本語タイトル A01", "要約 A01"),
    ]
    assert fallback.messages is None


def test_summarize_sends_all_excerpts_with_the_same_id_per_url() -> None:
    model = _model("A01", "A02")
    summarizer = OpenRouterSummarizer(model, model, output_count=2)
    candidates = [
        _hit("https://news.example/one", "Candidate One", feed_title="Example Feed"),
        _hit("https://news.example/two", "Candidate Two"),
        _hit(
            "https://news.example/one",
            "Candidate One",
            chunk_text="second excerpt",
            feed_title="Example Feed",
        ),
    ]

    summarizer.summarize(candidates, NOW)

    assert model.messages is not None
    system, user = model.messages
    assert "2024-01-15" in system.content
    assert "Published within 7 days" in system.content
    assert isinstance(user.content, str)
    heading, _, records = user.content.partition("\n---\n\n")
    assert "LLM Model Release" in heading
    excerpts = json.loads(records)
    assert [excerpt["article_id"] for excerpt in excerpts] == ["A01", "A02", "A01"]
    assert [excerpt["chunk_text"] for excerpt in excerpts] == [
        "body",
        "body",
        "second excerpt",
    ]
    assert excerpts[0]["feed_title"] == "Example Feed"
    assert "feed_title" not in excerpts[1]


@pytest.mark.parametrize("article_ids", [("A01",), ("A01", "A01"), ("A01", "A03")])
def test_summarize_uses_fallback_when_selection_is_invalid(
    article_ids: tuple[str, ...],
) -> None:
    primary = _model(*article_ids)
    fallback = _model("A02", "A01")
    summarizer = OpenRouterSummarizer(primary, fallback, output_count=2)
    candidates = [_hit("https://news.example/one"), _hit("https://news.example/two")]

    feed = summarizer.summarize(candidates, NOW)

    assert [article.link for article in feed.articles] == [
        candidates[1].link,
        candidates[0].link,
    ]
    assert fallback.messages == primary.messages


def test_summarize_rejects_selection_if_fallback_is_invalid() -> None:
    primary = _model("A01", "A03")
    fallback = _model("A01", "A01")
    summarizer = OpenRouterSummarizer(primary, fallback, output_count=2)
    candidates = [_hit("https://news.example/one"), _hit("https://news.example/two")]

    with pytest.raises(RuntimeError, match="unknown article ID: A03"):
        summarizer.summarize(candidates, NOW)

    assert fallback.messages is not None


def test_summarize_skips_models_when_too_few_distinct_articles_were_found() -> None:
    primary = _model("A01", "A02")
    fallback = _model("A01", "A02")
    summarizer = OpenRouterSummarizer(primary, fallback, output_count=2)
    candidates = [
        _hit("https://news.example/one"),
        _hit("https://news.example/one", chunk_text="another excerpt"),
    ]

    with pytest.raises(
        RuntimeError, match="expected at least 2 distinct candidates, got 1"
    ):
        summarizer.summarize(candidates, NOW)

    assert primary.messages is None
    assert fallback.messages is None
