"""Prompts for article selection, title translation, and summaries."""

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

- `article_id`: Copy the ID of the selected article exactly. Multiple excerpts may share the same article ID; use each ID at most once.
- `title`: Translate the original title into natural Japanese.
- `summary`: Write 2–3 sentences in Japanese: (1) what this article is about, and (2) one specific reason it stands out or why engineers should care. Do NOT reveal the article's conclusion or final findings.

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


def build_candidate_prompt(
    interests: list[Interest],
    articles: list[ArticleSearchHit],
) -> tuple[str, dict[str, ArticleSearchHit]]:
    articles_by_link = {str(article.link): article for article in articles}
    ids_by_link = {
        link: f"A{index:02d}" for index, link in enumerate(articles_by_link, start=1)
    }
    excerpts = RootModel[list[ArticleSearchHit]](articles).model_dump(
        mode="json", exclude_none=True
    )
    prompt = HUMAN_PROMPT_TEMPLATE.format(
        interests=json.dumps(
            [interest.name for interest in interests], ensure_ascii=False
        ),
        articles=json.dumps(
            [
                {**excerpt, "article_id": ids_by_link[excerpt["link"]]}
                for excerpt in excerpts
            ],
            ensure_ascii=False,
            separators=(",", ":"),
        ),
    )
    return prompt, {
        article_id: articles_by_link[link] for link, article_id in ids_by_link.items()
    }
