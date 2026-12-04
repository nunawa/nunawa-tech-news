from datetime import UTC, datetime
from typing import Any

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.runnables import RunnableLambda
from pydantic import HttpUrl

from pipeline.adapters.openrouter_summarizer import OpenRouterSummarizer
from pipeline.domain.models import ArticleSearchHit, CuratedFeed


class FakeStructuredChatModel(BaseChatModel):
    """Fake chat model whose `with_structured_output` returns a fixed object."""

    feed: Any
    received_prompt: str | None = None

    @property
    def _llm_type(self) -> str:
        return "fake-structured-chat-model"

    def _generate(self, *args: Any, **kwargs: Any) -> ChatResult:
        return ChatResult(generations=[ChatGeneration(message=AIMessage(content=""))])

    def with_structured_output(self, schema: Any, **kwargs: Any) -> Any:
        feed = self.feed
        model = self

        def _invoke(input: Any) -> Any:
            model.received_prompt = str(input)
            return feed

        return RunnableLambda(_invoke)


def _feed(count: int = 10) -> CuratedFeed:
    return CuratedFeed.model_validate(
        {
            "articles": [
                {
                    "title": f"日本語タイトル{i}",
                    "originalTitle": f"Original Title {i}",
                    "link": f"https://real-site.example/{i}",
                    "publishDate": "2024-01-01T00:00:00+00:00",
                    "content": f"要約{i}",
                }
                for i in range(count)
            ]
        }
    )


def _hit(
    link: str, title: str = "T", *, feed_title: str | None = None
) -> ArticleSearchHit:
    return ArticleSearchHit(
        title=title,
        link=HttpUrl(link),
        published_at=datetime(2024, 1, 1, tzinfo=UTC),
        chunk_text="body",
        feed_title=feed_title,
    )


def test_summarize_returns_curated_feed() -> None:
    model = FakeStructuredChatModel(feed=_feed())
    summarizer = OpenRouterSummarizer(model, model)
    candidates = [_hit("https://example.com/x")]

    feed = summarizer.summarize(candidates, datetime(2024, 1, 15, tzinfo=UTC))

    assert len(feed.articles) == 10


def test_summarize_sends_candidates_and_interests_to_llm() -> None:
    model = FakeStructuredChatModel(feed=_feed())
    summarizer = OpenRouterSummarizer(model, model)
    candidates = [
        _hit(
            "https://example.com/x", title="Candidate Title", feed_title="Example Feed"
        ),
        _hit("https://example.com/y"),
    ]

    summarizer.summarize(candidates, datetime(2024, 1, 15, tzinfo=UTC))

    assert model.received_prompt is not None
    assert "Candidate Title" in model.received_prompt
    assert '"chunk_text":"body"' in model.received_prompt
    assert '"feed_title":"Example Feed"' in model.received_prompt
    assert model.received_prompt.count('"feed_title":') == 1
    assert "LLM Model Release" in model.received_prompt  # interest name
    assert "2024-01-15" in model.received_prompt  # today
