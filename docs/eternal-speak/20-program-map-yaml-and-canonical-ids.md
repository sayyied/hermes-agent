# 20 — Eternal Speak Program Map YAML and Canonical IDs

Status: P0.1 canonical data package created  
Audience: product, curriculum, Android, backend, CMS, analytics, AI tutor, assessment, QA  
Source docs: `17-full-spanish-program-map.md`, `18-comprehensive-coverage-audit-and-gap-plan.md`, `19-next-phase-artifact-execution-plan.md`  
Scope: Machine-readable canonical program spine and stable ID registry for Eternal Speak Spanish.  
Product invariant: Mexican-first Spanish, Android-first, speaking-first, B1+/B2 Core Graduation, optional C1/C2 Mastery Studio, optional Alumni Mode, original/licensed content only.

## 1. Purpose

This artifact completes P0.1 from the next-phase artifact plan.

It converts the prose program map into canonical data files that later artifacts can depend on:

- CMS schemas.
- Lesson shell matrices.
- Rubrics.
- AI tutor prompt/scenario contracts.
- Android Academy and Graduation Map rendering.
- Backend content-pack delivery.
- Analytics stage/gate IDs.
- Portfolio artifact metadata.
- Launch dashboards.

This is now the source-of-truth layer for IDs and high-level program structure.

## 2. Files created

Canonical data files:

- `data/program_map.yaml`
- `data/tracks.yaml`
- `data/stages.yaml`
- `data/gates.yaml`
- `data/release_phases.yaml`
- `data/program_ids.md`

These files are intentionally still schema-light. The next artifact, `21-cms-schema-package-spec.md`, should formalize JSON Schemas and validators for these records.

## 3. Canonical program identity

Program ID:

- `spanish_en_mx_core`

Meaning:

- `spanish`: target language.
- `en`: primary learner-base language for launch.
- `mx`: Mexican-first flagship dialect.
- `core`: canonical Spanish program spine.

Program title:

- Eternal Speak Spanish — Mexican-First Core Program.

Core promise:

- Graduate into real-world Spanish independence, then keep training toward native-like mastery if you want.

Claim boundary:

- CEFR-informed and ACTFL-informed only.
- No official CEFR/ACTFL certification claim unless accreditation is obtained.
- No guaranteed native fluency claim.

## 4. Canonical tracks

Primary tracks:

- `core_graduation`
  - Required A→B2 path.
  - Contains Pre-A, A1, A2, B1, B2.

- `mastery_studio`
  - Optional C1/C2 post-graduation path.
  - Contains C1 and C2.

- `alumni_mastery`
  - Optional maintenance and specialization after graduation.
  - Contains Alumni maintenance.

Expansion/cross-cutting tracks:

- `regional_expansion`
- `professional_register`
- `pronunciation_voice`
- `media_club`

Important distinction:

- Only `core_graduation` is required for the product’s primary completion promise.
- C1/C2 and Alumni must never weaken the “you can graduate and leave” differentiator.

## 5. Canonical stages

Stages in order:

1. `pre_a_soundstart`
2. `a1_foundations`
3. `a2_daily_life_operator`
4. `b1_functional_operator`
5. `b2_core_graduation`
6. `c1_advanced_operator`
7. `c2_mastery_studio`
8. `alumni_maintenance`

Core Graduation required stages:

- `pre_a_soundstart`
- `a1_foundations`
- `a2_daily_life_operator`
- `b1_functional_operator`
- `b2_core_graduation`

Optional post-graduation stages:

- `c1_advanced_operator`
- `c2_mastery_studio`
- `alumni_maintenance`

## 6. Canonical gate IDs

Major gates:

- `gate_pre_a_baseline`
- `gate_a1_oral_board`
- `gate_a2_oral_board`
- `gate_b1_oral_board`
- `gate_b2_readiness_board`
- `gate_core_graduation_defense`
- `gate_c1_capstone_defense`
- `gate_c2_mastery_defense`
- `gate_alumni_quarterly_mini_defense`

Most important gate:

- `gate_core_graduation_defense`

Why:

- It carries the main brand promise.
- It must eventually have the strongest rubric, speech-evidence policy, certificate wording, human review triggers, and launch gate.

## 7. Lesson-count ranges encoded

The YAML preserves the approved program totals:

A-level:

- 165–170 shells.

B-level:

- 230–245 shells.

C-level:

- 190–235 shells.

Core Graduation path:

- A+B = 395–415 shells.

Full fixed path before Alumni:

- A+B+C = 585–650 shells.

Alumni:

- recurring modular content, no fixed endpoint.

## 8. Release batches encoded

Release/content batches:

- `batch_0_program_scaffolding`
- `batch_1_mvp_proof_pack`
- `batch_2_a1_complete`
- `batch_3_a2_complete`
- `batch_4_b1_complete`
- `batch_5_b2_core_graduation`
- `batch_6_c1_studio`
- `batch_7_c2_mastery`
- `batch_8_alumni_mode`

The batch mapping intentionally supports staged implementation:

- MVP proof pack first.
- A1/A2 expansion next.
- B1/B2 Core Graduation after the foundation is validated.
- C/Alumni only after the core path is credible.

## 9. Product phases encoded

Product phases:

- `phase_0_foundations`
- `phase_1_first_speaking_loop`
- `phase_2_academy_cms`
- `phase_3_roleplays_missions`
- `phase_4_progress_portfolio`
- `phase_5_beta_hardening`
- `phase_6_a_level_content_expansion`
- `phase_7_b1_functional_operator`
- `phase_8_b2_core_graduation`
- `phase_9_c1_mastery_studio`
- `phase_10_c2_and_alumni`

This allows downstream issue tracking and analytics to tie features, content, and gates to the same roadmap vocabulary.

## 10. ID naming rules

Canonical rule:

- lowercase `snake_case` only.

Stable-ID rule:

- Once an ID is used by Android, backend, CMS, analytics, portfolio artifacts, or content records, display text may change but the ID should not change without a migration.

Level-claim rule:

- Stage IDs can use CEFR-inspired labels such as `a1`, `b2`, `c1`, but user-facing copy must remain claim-safe.

Future lesson-shell pattern:

`{stage_id}__{unit_id}__l{sequence}`

Examples:

- `pre_a_soundstart__pre_a_0__l001`
- `a1_foundations__a1_1_identity_politeness_repair__l001`
- `b2_core_graduation__b2_4_core_graduation_defense__l001`

## 11. Data consistency checks performed

Validation confirmed:

- Every `program_map.yaml` track ID exists in `tracks.yaml`.
- Every `program_map.yaml` stage ID exists in `stages.yaml`.
- Every `program_map.yaml` major gate ID exists in `gates.yaml`.
- Every stage references an existing track.
- Every stage prerequisite references an existing stage.
- Every stage entry/exit/secondary gate references an existing gate.
- Every stage release batch references an existing release batch.
- Every stage product phase references an existing product phase.
- Every gate references an existing stage.
- Every release batch references an existing product phase.
- Every release batch stage reference exists.
- YAML files parse successfully.

## 12. Non-goals

This package does not yet define:

- JSON Schemas.
- Full lesson matrices.
- Final lesson scripts.
- SRS cards.
- Dialogues.
- Audio scripts.
- OpenAPI contracts.
- Prompt schemas.
- Rubric score bands.
- Privacy policy copy.

Those belong to the next artifacts:

- `21-cms-schema-package-spec.md`
- `22-mvp-a1-lesson-matrix.md`
- `23-assessment-rubric-pack.md`
- `24-ai-tutor-contracts-and-prompt-schemas.md`
- `25-speech-session-validation-and-device-test-plan.md`
- `26-privacy-ip-legal-launch-pack.md`

## 13. Next required artifact

Next move:

- Create `21-cms-schema-package-spec.md`.
- Create executable JSON Schemas for the objects introduced here.

First schemas to create:

- `schemas/program.schema.json`
- `schemas/track.schema.json`
- `schemas/stage.schema.json`
- `schemas/gate.schema.json`
- `schemas/release_phase.schema.json`
- `schemas/unit.schema.json`
- `schemas/lesson_shell.schema.json`
- `schemas/source_record.schema.json`
- `schemas/content_pack_manifest.schema.json`
- `schemas/release_manifest.schema.json`

Why:

- The canonical YAML gives us IDs and structure.
- The schemas will make the structure enforceable.

## 14. Verification checklist

Completed:

- Canonical data directory created.
- Program map YAML created.
- Track YAML created.
- Stage YAML created.
- Gate YAML created.
- Release phase YAML created.
- Program IDs markdown created.
- YAML parse validation passed.
- Cross-reference validation passed.
- Core Graduation boundary preserved.
- C1/C2 optional Mastery preserved.
- Alumni optional maintenance preserved.
- IP/no-copying guardrails preserved.
- Privacy-first raw audio defaults preserved.

This P0.1 package is ready to be used by the CMS schema workstream.
