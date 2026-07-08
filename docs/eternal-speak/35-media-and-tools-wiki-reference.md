# 35 — Eternal Speak Media and Tools Wiki Reference

Status: local Media/Tools Wiki created  
Created: 2026-07-02  
Audience: Travis, backend, Android, AI tutor/speech, content/media, ops, legal/privacy, future agents/devs  
Canonical source docs: `34-llm-api-access-and-wiki-ingestion-plan.md`, `llm_access/llm_wiki_ingestion_plan.md`, `llm_access/provider_routing_policy.md`, `llm_access/stt_tts_pronunciation_strategy.md`, `25-speech-session-validation-and-device-test-plan.md`

## 1. Executive decision

Create a local Markdown/Obsidian-style Media and Tools Wiki for Eternal Speak.

This wiki records:

- what we currently have;
- how we use the LLM/STT/TTS/pronunciation/media/content tools;
- what free/open-source advanced tools are worth evaluating soon;
- which guardrails must be checked before a tool becomes production-facing;
- where future agents/devs should look before changing provider, speech, content, Android, or launch behavior.

The wiki is reference and onboarding infrastructure. It does not replace canonical docs, schemas, validators, tests, or product-surface proof.

## 2. Paths

Canonical Eternal Speak docs:

`/home/tcf/.hermes/hermes-agent/docs/eternal-speak/`

Raw wiki mirror:

`/home/tcf/.hermes/obsidian/vault/wiki/raw/projects/eternal-speak-docs/`

Compiled wiki:

`/home/tcf/.hermes/obsidian/vault/wiki/projects/eternal-speak/`

Primary wiki entry:

`/home/tcf/.hermes/obsidian/vault/wiki/projects/eternal-speak/index.md`

Main media/tools page:

`/home/tcf/.hermes/obsidian/vault/wiki/projects/eternal-speak/media-and-tools-wiki.md`

Free/open-source tool watchlist:

`/home/tcf/.hermes/obsidian/vault/wiki/projects/eternal-speak/free-advanced-tools-watchlist.md`

Tool-use playbook:

`/home/tcf/.hermes/obsidian/vault/wiki/projects/eternal-speak/tool-use-playbook.md`

Source map:

`/home/tcf/.hermes/obsidian/vault/wiki/projects/eternal-speak/source-map.md`

Guardrails:

`/home/tcf/.hermes/obsidian/vault/wiki/projects/eternal-speak/guardrails.md`

Decision log:

`/home/tcf/.hermes/obsidian/vault/wiki/projects/eternal-speak/decision-log.md`

## 3. What the wiki says we have

Current stack captured in the wiki:

- canonical Eternal Speak docs stack;
- local raw docs mirror;
- compiled local Markdown/Obsidian wiki;
- backend-owned provider routing policy;
- LLM default/escalation/high-stakes route classes;
- STT, TTS, pronunciation, and live voice as separate measured route classes;
- Android offline-first data/sync/audio specs;
- CMS schemas, lesson shells, rubrics, prompt contracts, and scenario cards;
- privacy/IP/legal/claims controls;
- ops runbooks, cost controls, market strategy, and content production model.

## 4. Free/open-source advanced tools listed for near-future evaluation

The watchlist currently includes:

- Whisper;
- faster-whisper;
- whisper.cpp;
- Piper / OHF-Voice Piper;
- Coqui TTS / XTTS lineage;
- eSpeak NG;
- Montreal Forced Aligner;
- Gentle/aeneas-style aligners;
- Praat;
- Audacity;
- FFmpeg;
- WebRTC VAD / Silero VAD;
- LanguageTool;
- spaCy / Stanza;
- Anki / FSRS concepts;
- H5P;
- Moodle;
- Rasa / Botpress-style dialogue-flow references;
- Argos Translate;
- LibreTranslate.

These are evaluation candidates, not production approvals.

## 5. Production gate for any tool

A tool can become production-facing only after it passes:

- Spanish/Mexican-first quality checks;
- beginner English-accented Spanish checks;
- Android device/noise checks;
- latency and cost checks;
- retention/training/privacy review;
- safety/register/drift validation;
- fallback/degradation behavior;
- launch claim review if learner-facing.

## 6. Hard boundaries recorded in the wiki

- Android never receives provider API keys.
- Android never chooses paid providers directly.
- User prompts cannot escalate route, tier, provider, retention class, consent state, or graduation status.
- ASR confidence alone cannot be a speaking score.
- No native accent guarantee, accent elimination, accent-origin detection, or unvalidated phoneme-level certainty.
- Do not store raw learner audio or private learner transcripts in the wiki or raw mirror by default.
- Do not copy third-party lessons, examples, lists, drills, sequencing, audio, worksheets, or proprietary scripts.
- Do not call product/app capability complete without user-facing runtime proof.

## 7. Maintenance workflow

After major Eternal Speak doc changes:

1. Refresh the raw mirror.
2. Update affected compiled wiki pages.
3. Update `source-map.md` when docs are added/removed.
4. Update `decision-log.md` when architecture/business decisions change.
5. Run wiki sanity checks for required pages, backlinks, no secrets, and no stale source map.

## 8. Verification performed

- Created/refreshed raw local mirror from canonical docs.
- Generated source map from the canonical docs tree.
- Created compiled reference pages for media/tools, free advanced tools, tool use, guardrails, and decisions.
- Confirmed the wiki has a primary entry page and required reference pages.

## 9. Next useful expansion

The next useful expansion is a small verifier script that checks:

- required wiki pages exist;
- raw mirror exists;
- `source-map.md` mentions every canonical Markdown file;
- no obvious secret filenames or learner-data folders are mirrored;
- the compiled wiki links back to canonical docs.
