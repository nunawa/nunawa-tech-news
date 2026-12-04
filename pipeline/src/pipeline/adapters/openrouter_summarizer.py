from datetime import datetime
from typing import Any, cast

from langchain_core.language_models import BaseChatModel
from langchain_core.prompts import (
    ChatPromptTemplate,
    HumanMessagePromptTemplate,
    SystemMessagePromptTemplate,
)
from langchain_core.runnables import Runnable, RunnablePassthrough

from pipeline.config.interests import INTERESTS
from pipeline.config.summarize_prompt import (
    build_human_prompt,
    build_system_prompt,
)
from pipeline.domain.models import ArticleSearchHit, CuratedFeed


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
        chain = self._build_chain()
        feed = chain.invoke(
            {
                "today": now.strftime("%Y-%m-%d"),
                "articles": candidates,
            }
        )

        return feed

    def _build_chain(self) -> Runnable[dict[str, Any], CuratedFeed]:
        prompt = ChatPromptTemplate.from_messages(
            [
                SystemMessagePromptTemplate.from_template(
                    build_system_prompt("{today}", self._output_count)
                ),
                HumanMessagePromptTemplate.from_template("{human_prompt}"),
            ]
        )
        structured = self._model.with_structured_output(CuratedFeed)
        fallback = self._fallback_model.with_structured_output(CuratedFeed)
        raw_chain = (
            RunnablePassthrough.assign(
                human_prompt=lambda x: build_human_prompt(INTERESTS, x["articles"]),
            )
            | prompt
            | structured.with_fallbacks([fallback])
        )
        # `with_structured_output(pydantic_class)` returns the pydantic instance at
        # runtime, but its declared return type is `Runnable[..., dict | BaseModel]`.
        return cast(Runnable[dict[str, Any], CuratedFeed], raw_chain)
