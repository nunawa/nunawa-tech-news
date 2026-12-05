"""Prompts for article selection, title translation, and summaries."""

import json

from pydantic import RootModel

from pipeline.domain.models import ArticleSearchHit, Interest

SYSTEM_PROMPT = """\
You are choosing reading for a software engineer, for both work and side projects.
Select exactly {count} distinct articles and put the ones this reader would most want to open first.

## What makes an article worth opening

- A technique, trade-off, or surprising result the reader can carry into their own work. Favor concrete implementations, measured comparisons, failures and what fixed them, and explanations of why a design works. This can be an experiment or an essay; it does not have to be a tutorial.
- A tool or change the reader could plausibly use. Focus on coding agents and how to build, evaluate, or verify them; choosing or running language models (including locally or in Japanese); web and developer tooling; databases, Linux, and systems engineering; and software design grounded in practice. Prefer open or portable approaches. An article about a specific product can still rank highly when its method is useful elsewhere.
- A development worth knowing even if the reader cannot act on it today: a model release that changes what is possible or viable, a consequential shift in a widely used software ecosystem, or a security issue with broad developer impact. The article should make clear what changed and why it matters.

## How to rank

- Match the article to the reader before considering how recent or generally newsworthy it is. Lower the rank of product-specific setup or patch news for niche tools, incremental announcements, beginner walkthroughs of familiar techniques, and promotional claims without substance.
- Within a topic, favor two working implementations and their trade-offs over a survey of architecture trends; favor a release with meaningful evidence or a new capability over a routine point release. Do not infer technical depth, adoption, or significance that the title and excerpt do not support.
- Topic names are hints, not quotas. Use recency relative to {today} to break close calls, and avoid giving two slots to articles that offer the same takeaway.

## Output Rules

For each selected article:

- `title`: Translate the original title into natural Japanese.
- `originalTitle`: Copy the candidate's `title` verbatim, including any domain in parentheses, brackets, punctuation, and capitalization. Translate only the separate `title` field.
- `link`: Copy the same candidate's `link` verbatim. Do not build a URL from the title or take a different URL from the excerpt.
- `publishDate`: Copy the same candidate's `published_at` exactly.
- `content`: Write 2–3 sentences in Japanese: (1) what this article is about, and (2) one specific reason it stands out or why engineers should care. Do NOT reveal the article's conclusion or final findings.

## Strict Constraints

- Use ONLY articles provided in the input — never invent
- Base all output only on the provided content — no external knowledge
- Do NOT copy or closely paraphrase sentences from the source — write everything in your own words
- Do NOT expose the article's main conclusion or final findings in full
"""

HUMAN_PROMPT_TEMPLATE = """\
Search topics: {interests}

Select from the following articles.
`chunk_text` is a matching excerpt from the article's feed entry.
When present, `feed_title` names the RSS or Atom feed that carried the entry and may differ from the article's original publisher.

---

{articles}
"""


def build_system_prompt(today: str, count: int) -> str:
    return SYSTEM_PROMPT.format(today=today, count=count)


def build_human_prompt(
    interests: list[Interest], articles: list[ArticleSearchHit]
) -> str:
    return HUMAN_PROMPT_TEMPLATE.format(
        interests=_interests_json(interests),
        articles=_articles_json(articles),
    )


def _interests_json(interests: list[Interest]) -> str:
    return json.dumps([interest.name for interest in interests], ensure_ascii=False)


def _articles_json(articles: list[ArticleSearchHit]) -> str:
    return RootModel[list[ArticleSearchHit]](articles).model_dump_json(
        ensure_ascii=False, exclude_none=True
    )
