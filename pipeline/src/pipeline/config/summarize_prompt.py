"""Prompts for article selection, title translation, and summaries."""

from pydantic import RootModel
from pydantic.dataclasses import dataclass as pydantic_dataclass

from pipeline.domain.models import ArticleSearchHit

SYSTEM_PROMPT = """\
You are choosing articles for one software engineer's work and side projects. Rank the {count}
distinct articles this reader would most want to open, best first. An ID may appear beside
several excerpts: those excerpts belong to the same article, and the ID can occupy only one slot.

Look for concrete evidence of at least one of these reasons to read:
- The reader could plausibly use this in their work or projects. Relevant areas include building
  and verifying coding agents, choosing or running LLMs, web and developer tooling, databases,
  Linux and systems, and decisions about software design. Open or portable techniques are useful
  even when the article illustrates them with one product.
- The article teaches a specific implementation, comparison, trade-off, measurement, or lesson
  from something that broke. Favor evidence that would help someone make a decision over general
  advice, beginner introductions, or reports that just restate an announcement.
- The article explains a substantial change the reader should understand even if it is not
  immediately actionable: a capability change in models or tools, a consequential ecosystem shift,
  or a security issue with broad impact on developers.

Downrank niche product-specific news with no portable lesson, thin release notes, and promotion
without evidence. Use only the supplied title and excerpts; do not infer popularity or impact.
Use recency relative to {today} for close calls. Avoid selecting multiple accounts of the same
development unless they offer different material insights. There are no topic quotas.

For each article, return its article_id, a natural Japanese title, and a Japanese summary of
two or three sentences. State what it covers and one specific reason the reader might care.
Use only the excerpts for that article. Do not add unsupported claims or give away the full
conclusion. Put the Japanese title in title and the summary in summary. Do not copy metadata.
"""


@pydantic_dataclass(frozen=True, kw_only=True)
class PromptExcerpt(ArticleSearchHit):
    article_id: int


def build_system_prompt(today: str, count: int) -> str:
    return SYSTEM_PROMPT.format(today=today, count=count)


def build_candidate_prompt(
    articles: list[ArticleSearchHit],
) -> tuple[str, dict[int, ArticleSearchHit]]:
    articles_by_link = {str(article.link): article for article in articles}

    ids_by_link: dict[str, int] = {}
    articles_by_id: dict[int, ArticleSearchHit] = {}
    for article_id, (link, article) in enumerate(articles_by_link.items(), start=1):
        ids_by_link[link] = article_id
        articles_by_id[article_id] = article

    excerpts: list[PromptExcerpt] = []
    for article in articles:
        article_id = ids_by_link[str(article.link)]
        excerpt = PromptExcerpt(
            title=article.title,
            link=article.link,
            published_at=article.published_at,
            chunk_text=article.chunk_text,
            feed_title=article.feed_title,
            article_id=article_id,
        )
        excerpts.append(excerpt)

    prompt_input = RootModel[list[PromptExcerpt]](excerpts)
    candidate_prompt = prompt_input.model_dump_json(
        ensure_ascii=False,
        exclude_none=True,
    )
    return candidate_prompt, articles_by_id
