# web

Astro static site and Atom feed for Nunawa Tech News. Reads curated JSON from Cloudflare R2 at build time.

Run all commands from this directory.

## Layout

```text
src/
  components/
  layouts/
  lib/          # R2 fetch, Zod schema, date helpers
  pages/
  styles/
```

## Stack

TypeScript, Astro, Tailwind CSS, daisyUI, Zod, `@aws-sdk/client-s3`, Prettier, ESLint.

Hosted on Cloudflare Pages.

## Commands

```bash
npm install
npm run dev
npm run build      # astro check && astro build
npm run preview
npm run format
npm run lint
```

## Environment

See `.env.example`. Required at build time:

- `ACCOUNT_ID` — Cloudflare R2 account ID (endpoint host)
- `ACCESS_KEY_ID` — Cloudflare R2 Access Key ID
- `SECRET_ACCESS_KEY` — Cloudflare R2 Secret Access Key

Bucket name is `technews-feed`.
