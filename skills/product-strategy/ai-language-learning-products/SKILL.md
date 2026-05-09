---
name: ai-language-learning-products
description: Plan and revise AI-powered language learning apps with curriculum, AI tutor, graduation pathways, dialect strategy, legal/IP guardrails, and Android-first product architecture.
version: 1.0.0
author: Hermes Agent
metadata:
  hermes:
    tags: [product-strategy, curriculum, language-learning, ai-tutor, android, education]
---

# AI Language Learning Product Strategy

Use this skill when the user asks for a language-learning app/product plan, curriculum, graduation/certification system, AI tutor strategy, speaking/pronunciation features, dialect/regional content strategy, or production docs for an AI language academy.

## Core Workflow

1. Clarify the learner direction and flagship language/dialect early.
   - Example: Spanish for English-speaking learners, not English for Spanish speakers.
   - If the user names a specific dialect wedge, make it the product identity, not a side note.
2. Define the graduation thesis before the feature list.
   - Position the product as an app users can complete and leave if they want.
   - Separate Core Graduation from Alumni/Mastery tracks to preserve credibility.
   - For Eternal Speak specifically: B1+/B2 is Core Graduation; C1/C2 is optional Alumni Mastery/native-like refinement, not the default completion promise.
3. Build the curriculum as a staged capability ladder.
   - Use CEFR/ACTFL-inspired can-do outcomes.
   - For rigorous level docs, explicitly ground the work in CEFR global descriptors plus CEFR spoken-quality dimensions: range, accuracy, fluency, interaction, coherence.
   - Include ACTFL/NCSSFL mode or FACT framing when designing intermediate/advanced performance: functions/tasks, accuracy, context/content, text type.
   - Include grammar target, vocabulary set, pronunciation target, listening input, speaking output, culture/register note, assessment, and mastery threshold.
4. Treat the AI tutor as the heart of the app, but not as an unstructured chatbot.
   - Specify tutor modes, structured feedback, learner memory, safety constraints, cost controls, and evaluation gates.
5. Make speaking outcomes measurable.
   - Use recordings, before/after portfolio, capstones, roleplays, oral boards, and intelligibility/naturalness trends.
6. Add legal/IP review for all third-party curricula, PDFs, books, competitor inspiration, media, songs, videos, and slang lists.
7. For large product strategy packages, use the todo tool visibly: track review, package structure, artifact creation, verification, and reporting.
8. Save durable artifacts under the project/docs folder and verify file creation/search coverage before reporting completion.
9. Defer detailed lesson scripts until product scope, AI tutor behavior, CMS/content model, assessment rubrics, speech limits, and IP policy are approved; create a `lessons-deferred` brief instead of prematurely writing lesson content.

## Product Spec Package Pattern

When the user asks to move from strategy into a product spec package, create a consolidated subfolder with class-level artifacts rather than one giant document. Recommended package:

- `README.md`
- `00-package-index.md`
- `01-prd.md`
- `02-mvp-scope-and-release-gates.md`
- `03-user-experience-and-navigation.md`
- `04-ai-tutor-spec.md`
- `05-android-backend-architecture.md`
- `06-curriculum-cms-content-model.md`
- `07-assessment-graduation-portfolio.md`
- `08-monetization-growth-viral-loops.md`
- `09-build-backlog-and-phases.md`
- `10-lessons-deferred-brief.md`

Rules:

- Keep detailed lessons for the final phase unless explicitly requested otherwise.
- Include source/license status in content/CMS schemas.
- Verify all docs preserve the flagship dialect, graduation tiers, and IP guardrails.
- If a subagent writes to a stray path, move/copy the useful artifact into the canonical docs root and clean the stray draft.

## Graduation Pattern

Recommended two-tier model:

- Core Graduation: real-world fluency and independence; the user can function without the app.
- Alumni/Mastery: native-like refinement, dialect expansion, humor, slang, media, professional register, fast speech, and maintenance.

For Spanish/Eternal Speak level architecture:

- A-level installs the speaking engine.
- B1 is the “I can function” band.
- B2 is the “I can graduate” band.
- C1/C2 is a post-graduation mastery studio: extended discourse, register switching, media/humor/cultural inference, rhetoric, fast listening, regional agility, and maintenance.

Avoid promising C2/native-like fluency in a short fixed time. A stronger framing is:

> Graduate into real-world fluency, then keep training toward native-like mastery if you want.

For Eternal Speak C-level, use:

> Graduate at B2. Master your voice at C.

## Advanced AI Tutor Research Pitfalls

When designing B/C-level AI conversation, speech, or assessment features:

- Do not rely on “act at CEFR level X” prompts alone; research on CEFR-prompted Spanish tutoring shows multi-turn alignment drift. Use structured scenario cards, target grammar/discourse constraints, dialect/register metadata, and post-generation validation.
- Descriptor-led oral assessment is more useful than a single holistic score. Tie feedback to range, accuracy, fluency, interaction, coherence, pronunciation/prosody, pragmatic fit, repair, and portfolio evidence.
- Speech/audio evidence matters for advanced speaking: pauses, rhythm, stress, intonation, turn-taking, repair, and emotional tone are often lost in transcripts.
- Do not over-trust speech LLMs or ASR scores. Use multi-signal scoring, uncertainty, retries, and optional human review for graduation/mastery defenses.
- Advanced pragmatic/cultural content is high-risk: AI can sound fluent while hallucinating social norms, missing implicature, or inventing cultural claims. Use human-reviewed Mexican-first content for slang, humor, regional comparisons, and public certificate/badge language.

## Dialect and Regional Strategy

When a dialect is strategically important:

- Make it the flagship product personality.
- Use it in default voices, examples, cultural scenarios, city maps, slang ladder, and launch marketing.
- Preserve transferability through a broad grammar foundation.
- Add other regional variants as unlockable comparison/expansion packs.
- Never treat a large region as one uniform dialect.

## Slang and Register Safety

For slang-heavy products, every slang item should include metadata:

- meaning
- literal meaning if useful
- region
- formality
- risk level
- who can say it
- who should avoid it
- appropriate contexts
- safe alternatives
- listener-only examples
- speaker-use examples
- AI roleplay practice

Teach slang through a ladder:

1. recognize
2. understand
3. judge context
4. rephrase safely
5. use in safe roleplay

## Speech and Pronunciation Claims

Be ambitious but accurate:

- MVP: intelligibility, stress, rhythm, phrase/word-level feedback, native audio comparison.
- Advanced: phoneme-level feedback only where provider/model accuracy is validated.
- Mastery: intonation, reductions, speed, emotional tone, discourse rhythm, dialect specialization.

Do not block progression solely on unreliable ASR scores. Low-confidence speech results should trigger retries or coaching, not harsh judgments.

## Implementation-Ready Artifact Pattern

When Eternal Speak or another AI language-learning product moves from strategy to build artifacts:

1. Create canonical program data before producing lesson matrices or final content.
   - Program, tracks, stages, gates, release batches/phases, and stable IDs should live in machine-readable files.
   - Validate cross-references immediately instead of trusting prose docs.
2. Add executable schemas before scaling content production.
   - Use JSON Schema or equivalent for program, track, stage, gate, unit, lesson shell, activity template, rubric, prompt template, scenario card, source record, content pack manifest, and release manifest.
   - Validate canonical data against schemas and validate representative sample objects for future schemas.
3. Use dedicated ID patterns where needed.
   - Eternal Speak lesson shells use `{stage_id}__{unit_id}__l{sequence}`; do not validate those refs with a generic `snake_case` pattern.
4. Preserve launch guardrails in data and schemas.
   - Require source/license metadata, review state, content-pack source safety summaries, release go/no-go status, and approval records.
5. Only after this source-of-truth layer exists, proceed to MVP/A1 lesson matrices.
6. After matrix and rubrics exist, define AI tutor behavior contracts before implementation.
   - Create tutor mode registry, prompt templates, scenario cards, structured feedback schemas, safety/register validation, drift checks, and fallback policies.
   - Cross-check every tutor mode used by the lesson matrix against the registry.
7. Validate the speech layer before trusting speaking scores or graduation evidence.
   - Create provider evaluation, Android device/noise matrix, latency/quality SLOs, audio capture rules, ASR confidence/retry policy, fairness/accent policy, and graduation speech evidence policy.

See `references/eternal-speak-canonical-data-and-schema-pattern.md` for the proven file set, validation checks, and the lesson-shell ID pitfall.
See `references/eternal-speak-ai-tutor-and-speech-validation-pattern.md` for the AI tutor contract and speech validation artifact sequence.
See `references/eternal-speak-kanban-implementation-sprint-pattern.md` for the Council/Kanban implementation sprint pattern: repo bootstrap, Android/current-doc research requirements, Adila gates, CI portability, and narrow Ada implementation cards.

## Content Matrix Template

Every lesson should eventually be represented with:

- stage
- unit
- lesson title
- can-do objective
- grammar target
- vocabulary set
- pronunciation target
- listening input
- speaking output
- reading/writing task
- cultural note
- slang/register note
- AI tutor prompt type
- SRS items generated
- assessment rubric
- mastery threshold
- offline assets required
- source/license status
- human reviewer

## IP and Licensing Guardrails

Allowed:

- Study legally obtained materials for broad pedagogical inspiration.
- Use competitor apps/books to identify market gaps and topic categories.
- Create original lessons, lists, examples, audio, exercises, visuals, and sequencing.

Not allowed without explicit permission/license:

- Copying book/PDF text, vocabulary lists, slang lists, examples, worksheets, tables, lesson order, proprietary exercises, audio, or UI.
- Using pirated or questionable-source PDFs as production content.
- Claiming official affiliation/certification/accreditation without review.

If a third-party creator/book is central to the product, recommend licensing or partnership.

## Reference Notes

- See `references/eternal-speak-mexican-first.md` for the session-derived Mexican-first Eternal Speak pattern: graduation tiers, slang safety, AI tutor modes, and docs update workflow.
- See `references/eternal-speak-advanced-research-pattern.md` for the A/B/C-level research workflow: CEFR/ACTFL grounding, arXiv AI-tutor findings, C-level/Alumni Mastery positioning, and verification checklist.
- See `references/eternal-speak-execution-gap-plan.md` for the unicorn-level coverage audit pattern: docs inventory, specialist audit passes, P0/P1/P2 missing artifact plan, and execution-readiness risk register.
- See `references/eternal-speak-canonical-data-and-schema-pattern.md` for the implementation-readiness pattern: canonical YAML data, stable IDs, executable JSON Schemas, validation checks, and the lesson-shell ID pattern pitfall.
- See `references/eternal-speak-matrix-and-rubric-artifact-pattern.md` for the P0.3/P0.4 pattern: schema-valid lesson-shell matrices, source/content pack records, rubric packs, coverage validation, ASR/human-review guardrails, and ID sanitization pitfalls.
- See `references/eternal-speak-ai-tutor-and-speech-validation-pattern.md` for the P0.5/P0.6 pattern: AI tutor mode/prompt/scenario contracts, structured feedback schemas, drift/fallback policies, speech provider/device validation, ASR confidence retry rules, fairness/accent guardrails, and graduation speech evidence policy.
