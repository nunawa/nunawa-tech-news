"""Prompts for article curation, ported from the n8n workflow.

The system prompt and the human prompt template mirror the n8n
"LLMで記事を選定・翻訳・要約" node.
"""

import json

from pydantic import RootModel

from pipeline.domain.models import ArticleSearchHit, Interest

SYSTEM_PROMPT = """\
You are curating technical news for software engineers. Help readers decide which articles are worth reading. Summarize only enough to judge relevance, not to replace the article.

## Article Selection Criteria

Select the top {count} articles. Rank them in this order:

1. **Recency**: Published within 7 days of {today}
2. **Actionability**: Practical information engineers can apply immediately, such as tools, tutorials, best practices, or working code
3. **Impact**: Broad importance, such as major releases, critical vulnerabilities, or meaningful industry shifts
4. **Depth**: Clear hands-on experience or strong technical insight; avoid thin, repetitive, or promotional content
5. **Diversity**: Avoid selecting multiple articles on the same narrow topic

## Output Rules

For each selected article:

- `title`: Translate the original title into natural Japanese.
- `originalTitle`: Copy the original English title exactly as-is.
- `link`: Copy the original URL exactly. Do not modify or fabricate it.
- `publishDate`: Copy the original date exactly. Do not alter it.
- `content`: Write 2–3 sentences in Japanese: (1) what this article is about, and (2) one specific reason it stands out or why engineers should care. Do NOT reveal the article's conclusion or final findings.

## Strict Constraints

- Use ONLY articles provided in the input — never invent
- Base all output only on the provided content — no external knowledge
- Do NOT copy or closely paraphrase sentences from the source — write everything in your own words
- Do NOT expose the article's main conclusion or final findings in full
"""

HUMAN_PROMPT_TEMPLATE = """\
Topics of interest: {interests}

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
