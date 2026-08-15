# nunawa/nunawa-tech-news

Japanese summaries of overseas tech articles.

## Packages

- [`pipeline/`](pipeline/AGENTS.md) — collect RSS, embed into Qdrant, curate/summarize with an LLM, upload JSON to R2
- [`web/`](web/AGENTS.md) — Astro static site and Atom feed, built from that JSON and deployed to Cloudflare Pages

Work inside the package you are changing. Each `AGENTS.md` has only that package's conventions and commands.

## Feed JSON contract

`pipeline` writes this object to R2 (`feed.json`). `web` validates it with Zod.

```json
{
  "type": "object",
  "properties": {
    "articles": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "title": { "type": "string" },
          "originalTitle": { "type": "string" },
          "link": { "type": "string", "format": "uri" },
          "publishDate": { "type": "string", "format": "date-time" },
          "content": { "type": "string" }
        },
        "required": ["title", "link", "publishDate", "content"]
      }
    }
  },
  "required": ["articles"]
}
```
