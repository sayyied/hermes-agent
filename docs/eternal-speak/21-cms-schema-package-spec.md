# 21 — Eternal Speak CMS Schema Package Spec

Status: P0.2 executable schema package created  
Audience: CMS, backend, Android, curriculum, AI tutor, assessment, QA, legal/IP, privacy  
Source docs: `06-curriculum-cms-content-model.md`, `19-next-phase-artifact-execution-plan.md`, `20-program-map-yaml-and-canonical-ids.md`  
Scope: JSON Schema contracts for Eternal Speak program data, curriculum shells, prompts, scenarios, rubrics, source records, content packs, and release manifests.  
Product invariant: Mexican-first Spanish, Android-first, speaking-first, B1+/B2 Core Graduation, optional C1/C2 Mastery Studio, original/licensed content only.

## 1. Purpose

This artifact completes P0.2 from the next-phase plan.

P0.1 created canonical YAML data. P0.2 makes the data model enforceable.

The schema package is designed to prevent drift between:

- curriculum planning;
- Android rendering;
- backend content-pack delivery;
- AI tutor prompt contracts;
- assessment rubrics;
- source/license provenance;
- release manifests;
- QA and review workflows.

## 2. Schemas created

Created under:

`docs/eternal-speak/schemas/`

Files:

- `program.schema.json`
- `track.schema.json`
- `stage.schema.json`
- `gate.schema.json`
- `release_phase.schema.json`
- `unit.schema.json`
- `lesson_shell.schema.json`
- `activity_template.schema.json`
- `rubric.schema.json`
- `prompt_template.schema.json`
- `scenario_card.schema.json`
- `source_record.schema.json`
- `content_pack_manifest.schema.json`
- `release_manifest.schema.json`

Total schemas:

- 14

## 3. Schema responsibilities

### `program.schema.json`

Validates:

- canonical program identity;
- learner/target language metadata;
- dialect policy;
- graduation policy;
- lesson-count ranges;
- canonical track/stage/gate IDs;
- content policy;
- privacy defaults.

Primary canonical data file:

- `data/program_map.yaml`

### `track.schema.json`

Validates:

- track IDs;
- track title/status;
- whether user-facing;
- whether required for Core Graduation;
- stage membership;
- unlock policy.

Primary canonical data file:

- `data/tracks.yaml`

### `stage.schema.json`

Validates:

- stage IDs;
- order;
- track reference;
- CEFR-informed band;
- lesson-shell range;
- unit IDs;
- prerequisites;
- entry/exit/secondary gates;
- release batch;
- product phase;
- Core Graduation requirement flag;
- learner-facing promise;
- key outputs;
- default tutor modes.

Primary canonical data file:

- `data/stages.yaml`

### `gate.schema.json`

Validates:

- gate IDs;
- stage reference;
- gate type;
- Core Graduation requirement flag;
- duration target;
- evidence required;
- outcome options;
- critical failures;
- human-review triggers.

Primary canonical data file:

- `data/gates.yaml`

Most important future use:

- `gate_core_graduation_defense` must anchor the B2 graduation rubric and launch gate.

### `release_phase.schema.json`

Validates:

- release/content batches;
- product phases;
- batch-to-stage mapping;
- batch-to-product-phase mapping;
- content deliverables;
- release gates.

Primary canonical data file:

- `data/release_phases.yaml`

### `unit.schema.json`

Validates future unit records:

- unit ID;
- program/track/stage linkage;
- sequence index;
- lesson-shell IDs;
- gate linkage;
- source records;
- review state;
- version.

Use in next artifact:

- `22-mvp-a1-lesson-matrix.md` and optional machine-readable matrices.

### `lesson_shell.schema.json`

Validates shell-only lesson records.

Required fields include:

- stable lesson shell ID;
- slug;
- program/track/stage/unit linkage;
- sequence index;
- working title;
- can-do objective IDs;
- grammar targets;
- vocabulary sets;
- pronunciation targets;
- listening specs;
- speaking specs;
- activity slots;
- SRS generation policy;
- mastery threshold;
- offline asset requirements;
- source record IDs;
- review state;
- version.

Critical enforcement:

- `source_record_ids` is required and must contain at least one item.
- `review_state` is required.
- `srs_generation_policy` must be explicit.
- The lesson-shell ID pattern is stable:

`{stage_id}__{unit_id}__l{sequence}`

Example:

`a1_foundations__a1_1_identity_politeness_repair__l001`

Non-goal:

- This schema does not permit or require final lesson scripts. Scripts remain deferred.

### `activity_template.schema.json`

Validates reusable activity templates:

- listen/repeat;
- pronunciation compare;
- constrained roleplay;
- recorded response;
- SRS review;
- dictation;
- grammar noticing;
- scenario mission;
- oral checkpoint;
- reflection.

It captures:

- modality;
- microphone/network/offline requirements;
- tutor mode;
- input/output contracts;
- source records;
- review state.

### `rubric.schema.json`

Validates assessment rubrics:

- lesson;
- unit checkpoint;
- oral board;
- Core Graduation defense;
- Mastery defense;
- portfolio.

It captures:

- dimensions;
- weights;
- score bands;
- pass threshold;
- critical failures;
- evidence required;
- AI/human review policy;
- review state;
- version.

Next use:

- `23-assessment-rubric-pack.md`.

### `prompt_template.schema.json`

Validates AI tutor prompt templates:

- tutor mode;
- stage constraints;
- prompt type;
- system contract;
- input variables;
- output schema reference;
- safety rules;
- forbidden behaviors;
- source records;
- review state.

Next use:

- `24-ai-tutor-contracts-and-prompt-schemas.md`.

### `scenario_card.schema.json`

Validates roleplay/scenario cards:

- program/stage linkage;
- difficulty band;
- setting;
- communicative goal;
- roles;
- register;
- region;
- success criteria;
- target grammar/vocabulary/pronunciation;
- safety/register notes;
- human-review requirement;
- source records;
- review state.

Critical enforcement:

- `source_record_ids` is required and must contain at least one item.
- `human_review_required` is explicit.

### `source_record.schema.json`

Validates provenance records:

- internal original;
- competitor reference;
- book/PDF reference;
- research paper;
- licensed media;
- public domain;
- Creative Commons;
- user-provided;
- AI-generated draft.

It captures:

- license status;
- permitted use;
- prohibited use;
- attribution requirement;
- review required;
- review state;
- version.

Critical enforcement:

- production content must eventually block unsafe license statuses at packaging/release time.
- LearnCraft/books/PDFs should be represented as inspiration-only unless licensed.

### `content_pack_manifest.schema.json`

Validates Android/backend content pack manifests:

- pack type;
- version;
- minimum app version;
- included stage/unit/lesson/activity/rubric/prompt/source IDs;
- asset manifest;
- asset checksums;
- source safety summary;
- review state.

Critical enforcement:

- `source_safety_summary.publish_blocked` must be visible for release gating.

### `release_manifest.schema.json`

Validates release manifests:

- channel;
- version;
- enabled content packs;
- enabled stages;
- enabled gates;
- minimum app version;
- rollback manifest;
- go/no-go status;
- approval records;
- review state.

Use before:

- internal release;
- alpha;
- beta;
- production.

## 4. Validation completed

Validation steps performed:

1. Loaded all 14 JSON Schema files.
2. Validated each against JSON Schema Draft 2020-12 metaschema.
3. Validated canonical YAML data files against the matching schemas:
   - `data/program_map.yaml` → `program.schema.json`
   - `data/tracks.yaml` → `track.schema.json`
   - `data/stages.yaml` → `stage.schema.json`
   - `data/gates.yaml` → `gate.schema.json`
   - `data/release_phases.yaml` → `release_phase.schema.json`
4. Validated representative sample records against future-facing schemas:
   - `unit.schema.json`
   - `lesson_shell.schema.json`
   - `activity_template.schema.json`
   - `rubric.schema.json`
   - `prompt_template.schema.json`
   - `scenario_card.schema.json`
   - `source_record.schema.json`
   - `content_pack_manifest.schema.json`
   - `release_manifest.schema.json`

Validation result:

- passed.

## 5. Important correction made during validation

Initial validation exposed a mismatch:

- generic ID refs allowed only single-underscore `snake_case`;
- lesson-shell IDs intentionally use double separators:

`stage__unit__l001`

Fix applied:

- `unit.schema.json` now allows lesson-shell IDs with the double-separator pattern.
- `content_pack_manifest.schema.json` now allows lesson-shell IDs with the double-separator pattern.

This protects the stable lesson-shell ID format before lesson matrices are generated.

## 6. Review and publish policy encoded by schema design

Every production-facing content object should include:

- stable ID;
- version;
- source records;
- review state.

For lesson shells and scenario cards, source records are required.

For content packs, source safety summary is required.

For release manifests, approval records and go/no-go status are required.

This creates the path to block unsafe content before it ships.

## 7. Non-goals

This schema package does not yet create:

- full lesson matrix;
- final lesson scripts;
- vocabulary lists;
- SRS cards;
- dialogues;
- audio scripts;
- full rubric descriptors;
- final prompt templates;
- final privacy/legal policies;
- OpenAPI backend contracts.

Those are intentionally deferred to:

- `22-mvp-a1-lesson-matrix.md`
- `23-assessment-rubric-pack.md`
- `24-ai-tutor-contracts-and-prompt-schemas.md`
- `25-speech-session-validation-and-device-test-plan.md`
- `26-privacy-ip-legal-launch-pack.md`
- `27-openapi-and-backend-contracts.md`

## 8. Acceptance criteria status

Completed:

- JSON schema directory created.
- Program schema created.
- Track schema created.
- Stage schema created.
- Gate schema created.
- Release phase schema created.
- Unit schema created.
- Lesson shell schema created.
- Activity template schema created.
- Rubric schema created.
- Prompt template schema created.
- Scenario card schema created.
- Source record schema created.
- Content pack manifest schema created.
- Release manifest schema created.
- JSON Schema metaschema validation passed.
- Canonical YAML validation passed.
- Representative sample validation passed.
- Lesson-shell ID pattern issue caught and fixed.
- Source/license metadata is required for lesson shells and scenario cards.
- Review state is required for production-relevant entities.

## 9. Next required artifact

Next move:

- Create `22-mvp-a1-lesson-matrix.md`.

Purpose:

- Use the canonical IDs and schemas to define the first actual buildable lesson-shell matrix:
  - Pre-A/SoundStart;
  - A1.0/A1.1 MVP proof pack;
  - full A1 60-shell outline.

Constraints for next artifact:

- Shells only.
- No final lesson scripts.
- No copied examples.
- No copied vocabulary lists.
- No copied exercise sequencing.
- Every row should include source/license state.
- Every row should include AI tutor mode and speaking output.
- Every row should include Android/offline dependencies.

## 10. Bottom line

P0.1 made Eternal Speak’s program spine canonical.

P0.2 made the program spine enforceable.

The next step is to generate the first schema-aligned lesson matrix so the MVP can prove the core product loop:

> record → feedback → retry → portfolio → graduation path visible.
