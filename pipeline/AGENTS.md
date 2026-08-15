# pipeline

Python jobs that collect RSS, store embeddings in Qdrant, and publish a curated JSON feed to R2.

Run all commands from this directory.

## Layout

```text
src/
  domain/     # pure business logic
  ports/      # Protocol interfaces
  adapters/   # Qdrant, OpenRouter, R2, HTTP, ...
  usecases/   # orchestration; depends on ports only
  config/     # Settings + constants
  main.py     # `collect` / `summarize` CLI
tests/
```

## Commands

```bash
uv sync
uv run ruff check
uv run ruff format
uv run pyright
uv run pytest
uv run python -m src.main collect      # daily
uv run python -m src.main summarize    # every 3 days
```

## Environment

`src/config/settings.py` loads it via pydantic-settings. Process env wins over the file.

Secrets and host-specific URLs live in env. RSS feeds and interest prompts are Python constants in `config/`.
