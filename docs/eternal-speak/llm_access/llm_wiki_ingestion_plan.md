# Eternal Speak LLM Wiki Ingestion Plan

Status: local Markdown/Obsidian ingestion plan  
Purpose: make Eternal Speak docs queryable and maintainable as a compiled LLM Wiki.

## 1. Decision

Ingest the full Eternal Speak documentation stack into local Markdown/Obsidian-style LLM Wiki.

Use local Markdown first. Push to Honcho later only if needed. Do not use Cognee for this workflow.

## 2. Source of truth

Canonical source docs remain:

`/home/tcf/.hermes/hermes-agent/docs/eternal-speak/`

Wiki raw mirror:

`/home/tcf/.hermes/obsidian/vault/wiki/raw/projects/eternal-speak-docs/`

Compiled wiki:

`/home/tcf/.hermes/obsidian/vault/wiki/projects/eternal-speak/`

## 3. Wiki pages to create

Compiled pages:

- `index.md`
- `source-map.md`
- `media-and-tools-wiki.md`
- `tool-use-playbook.md`
- `free-advanced-tools-watchlist.md`
- `guardrails.md`
- `decision-log.md`
- `product-brief.md`
- `architecture.md`
- `api-and-provider-routing.md`
- `ai-tutor-and-speech.md`
- `curriculum-cms-and-content.md`
- `privacy-legal-ip-and-claims.md`
- `ops-market-and-content-production.md`
- `implementation-backlog.md`

## 4. Ingestion rules

Include:

- product docs;
- schemas;
- YAML canonical data;
- OpenAPI contract;
- legal/privacy drafts;
- Android/backend specs;
- AI tutor/speech policies;
- market/content ops/audit artifacts.

Exclude:

- API keys;
- credentials;
- real learner data;
- raw learner audio;
- full private learner transcripts;
- unlicensed third-party source text;
- provider secrets;
- billing secrets.

## 5. Maintenance workflow

After major doc updates:

1. Refresh raw mirror.
2. Update compiled page affected by the change.
3. Update `source-map.md` if new artifacts are added.
4. Update `decision-log.md` for architecture/business decisions.
5. Run wiki sanity checks: required pages, backlinks, no secrets, no stale index.

## 6. Query usage

Use the wiki for:

- “what does the product require?”;
- implementation planning;
- PR review;
- onboarding agents/devs;
- detecting contradiction drift;
- finding guardrails before coding;
- turning docs into tasks.

Do not use the wiki as a replacement for tests or CI. It supports reasoning; validators enforce contracts.
