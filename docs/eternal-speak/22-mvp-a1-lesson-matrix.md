# 22 — Eternal Speak MVP/A1 Lesson Matrix

Status: P0.3 schema-aligned lesson-shell matrix created  
Audience: curriculum, Android, backend/CMS, AI tutor, speech, assessment, review ops  
Source docs: `14-a-level-lesson-structure.md`, `20-program-map-yaml-and-canonical-ids.md`, `21-cms-schema-package-spec.md`  
Scope: Pre-A/SoundStart plus full A1 60-shell outline. Shells only; no final scripts.  
Product invariant: Mexican-first Spanish, Android-first, speaking-first, original/licensed content only, Core Graduation path visible from day one.

## 1. Purpose

This artifact completes P0.3 from the next-phase plan.

It creates the first buildable curriculum matrix for the MVP loop:

- record;
- feedback;
- retry;
- private portfolio;
- visible graduation path.

The matrix is intentionally not a final lesson-script package. It defines lesson shells only so engineering, CMS, AI tutor, speech validation, and review operations can build against stable records before final authoring begins.

## 2. Files created

- `data/lesson_matrices/mvp_a1_lesson_matrix.yaml`
- `data/source_records/src_internal_curriculum_blueprint_v1.yaml`
- `data/content_packs/pack_mvp_a1_shells_v0_1.yaml`

Companion schemas already created in P0.2:

- `schemas/lesson_shell.schema.json`
- `schemas/source_record.schema.json`
- `schemas/content_pack_manifest.schema.json`

## 3. Counts

- Pre-A/SoundStart shells: 6
- A1 shells: 60
- Total shells: 66
- MVP proof-pack shells: 26

Unit breakdown:

- `pre_a_0` — Pre-A / SoundStart: 6 shells
- `a1_0_soundstart_first_contact` — A1.0 SoundStart First Contact: 8 shells
- `a1_1_identity_politeness_repair` — A1.1 Identity, Politeness, Repair: 12 shells
- `a1_2_numbers_time_needs_ordering_directions` — A1.2 Numbers, Time, Needs, Ordering, Directions: 14 shells
- `a1_3_family_routine_preferences_plans` — A1.3 Family, Routine, Preferences, Plans: 14 shells
- `a1_4_a1_integration_mexico_survival` — A1.4 A1 Integration and Mexico Survival: 12 shells

The MVP proof pack includes:

- all 6 Pre-A/SoundStart shells;
- all 8 A1.0 shells;
- all 12 A1.1 shells.

Total MVP proof pack:

- 26 shells.

## 4. Guardrails

This matrix preserves the P0 guardrails:

- Shells only.
- No final lesson scripts.
- No copied examples.
- No copied vocabulary lists.
- No copied exercise sequencing.
- No third-party audio/text/assets.
- Every shell has `source_record_ids`.
- Every shell has speaking output specs.
- Every shell requires audio/offline content-pack planning.
- Every shell has review state.
- Every shell has human reviewer roles.
- SRS generation is limited to approved original content only.
- ASR alone must not harshly fail progression.

Source/license status:

- `original_internal`

Source record:

- `src_internal_curriculum_blueprint_v1`

## 5. Unit design

### Pre-A / SoundStart

Unit ID: `pre_a_0`  
Shell count: 6

- `pre_a_soundstart__pre_a_0__l001`
  - title: Onboarding voice baseline and comfort contract
  - tutor mode: onboarding_mentor
  - speaking output: `speak_baseline_voice_sample`
  - pronunciation target: `pron_voice_baseline`
  - rubric: `rub_pre_a_0_v1`
  - flags: MVP, portfolio
  - source/license: original_internal; final script: deferred

- `pre_a_soundstart__pre_a_0__l002`
  - title: Spanish sound map preview
  - tutor mode: pronunciation_coach
  - speaking output: `speak_sound_mimic_short`
  - pronunciation target: `pron_spanish_vowel_map`
  - rubric: `rub_pre_a_0_v1`
  - flags: MVP
  - source/license: original_internal; final script: deferred

- `pre_a_soundstart__pre_a_0__l003`
  - title: First greeting output
  - tutor mode: coach
  - speaking output: `speak_first_greeting_attempt`
  - pronunciation target: `pron_syllable_timed_rhythm_intro`
  - rubric: `rub_pre_a_0_v1`
  - flags: MVP, portfolio
  - source/license: original_internal; final script: deferred

- `pre_a_soundstart__pre_a_0__l004`
  - title: First self-introduction frame
  - tutor mode: profe
  - speaking output: `speak_first_self_intro_attempt`
  - pronunciation target: `pron_name_stress_vowels`
  - rubric: `rub_pre_a_0_v1`
  - flags: MVP
  - source/license: original_internal; final script: deferred

- `pre_a_soundstart__pre_a_0__l005`
  - title: Repair instead of freezing
  - tutor mode: coach
  - speaking output: `speak_repair_phrase_attempt`
  - pronunciation target: `pron_question_intonation_intro`
  - rubric: `rub_pre_a_0_v1`
  - flags: MVP, checkpoint
  - source/license: original_internal; final script: deferred

- `pre_a_soundstart__pre_a_0__l006`
  - title: Personal graduation map setup
  - tutor mode: onboarding_mentor
  - speaking output: `speak_goal_commitment_clip`
  - pronunciation target: `pron_confidence_voice_retake`
  - rubric: `rub_pre_a_0_v1`
  - flags: MVP, checkpoint, portfolio
  - source/license: original_internal; final script: deferred

### A1.0 SoundStart First Contact

Unit ID: `a1_0_soundstart_first_contact`  
Shell count: 8

- `a1_foundations__a1_0_soundstart_first_contact__l001`
  - title: A1 sound reboot and confidence reset
  - tutor mode: pronunciation_coach
  - speaking output: `speak_a1_0_soundstart_first_contact_001_recorded_output`
  - pronunciation target: `pron_a1_0_soundstart_first_contact_001_focus`
  - rubric: `rub_a1_0_soundstart_first_contact_v1`
  - flags: MVP
  - source/license: original_internal; final script: deferred

- `a1_foundations__a1_0_soundstart_first_contact__l002`
  - title: Warm greeting and goodbye control
  - tutor mode: coach
  - speaking output: `speak_a1_0_soundstart_first_contact_002_recorded_output`
  - pronunciation target: `pron_a1_0_soundstart_first_contact_002_focus`
  - rubric: `rub_a1_0_soundstart_first_contact_v1`
  - flags: MVP
  - source/license: original_internal; final script: deferred

- `a1_foundations__a1_0_soundstart_first_contact__l003`
  - title: Name and identity first pass
  - tutor mode: coach
  - speaking output: `speak_a1_0_soundstart_first_contact_003_recorded_output`
  - pronunciation target: `pron_a1_0_soundstart_first_contact_003_focus`
  - rubric: `rub_a1_0_soundstart_first_contact_v1`
  - flags: MVP
  - source/license: original_internal; final script: deferred

- `a1_foundations__a1_0_soundstart_first_contact__l004`
  - title: Polite attention and thanks
  - tutor mode: coach
  - speaking output: `speak_a1_0_soundstart_first_contact_004_recorded_output`
  - pronunciation target: `pron_a1_0_soundstart_first_contact_004_focus`
  - rubric: `rub_a1_0_soundstart_first_contact_v1`
  - flags: MVP
  - source/license: original_internal; final script: deferred

- `a1_foundations__a1_0_soundstart_first_contact__l005`
  - title: Yes/no comprehension and response
  - tutor mode: coach
  - speaking output: `speak_a1_0_soundstart_first_contact_005_recorded_output`
  - pronunciation target: `pron_a1_0_soundstart_first_contact_005_focus`
  - rubric: `rub_a1_0_soundstart_first_contact_v1`
  - flags: MVP
  - source/license: original_internal; final script: deferred

- `a1_foundations__a1_0_soundstart_first_contact__l006`
  - title: I do not understand yet
  - tutor mode: coach
  - speaking output: `speak_a1_0_soundstart_first_contact_006_recorded_output`
  - pronunciation target: `pron_a1_0_soundstart_first_contact_006_focus`
  - rubric: `rub_a1_0_soundstart_first_contact_v1`
  - flags: MVP
  - source/license: original_internal; final script: deferred

- `a1_foundations__a1_0_soundstart_first_contact__l007`
  - title: First 20-second intro rehearsal
  - tutor mode: pronunciation_coach
  - speaking output: `speak_a1_0_soundstart_first_contact_007_recorded_output`
  - pronunciation target: `pron_a1_0_soundstart_first_contact_007_focus`
  - rubric: `rub_a1_0_soundstart_first_contact_v1`
  - flags: MVP, portfolio
  - source/license: original_internal; final script: deferred

- `a1_foundations__a1_0_soundstart_first_contact__l008`
  - title: A1.0 mini-board
  - tutor mode: coach
  - speaking output: `speak_a1_0_soundstart_first_contact_008_recorded_output`
  - pronunciation target: `pron_a1_0_soundstart_first_contact_008_focus`
  - rubric: `rub_a1_0_soundstart_first_contact_v1`
  - flags: MVP, checkpoint
  - source/license: original_internal; final script: deferred

### A1.1 Identity, Politeness, Repair

Unit ID: `a1_1_identity_politeness_repair`  
Shell count: 12

- `a1_foundations__a1_1_identity_politeness_repair__l001`
  - title: Casual vs respectful first-contact choice
  - tutor mode: coach
  - speaking output: `speak_a1_1_identity_politeness_repair_001_recorded_output`
  - pronunciation target: `pron_a1_1_identity_politeness_repair_001_focus`
  - rubric: `rub_a1_1_identity_politeness_repair_v1`
  - flags: MVP
  - source/license: original_internal; final script: deferred

- `a1_foundations__a1_1_identity_politeness_repair__l002`
  - title: Ask and answer where someone is from
  - tutor mode: coach
  - speaking output: `speak_a1_1_identity_politeness_repair_002_recorded_output`
  - pronunciation target: `pron_a1_1_identity_politeness_repair_002_focus`
  - rubric: `rub_a1_1_identity_politeness_repair_v1`
  - flags: MVP
  - source/license: original_internal; final script: deferred

- `a1_foundations__a1_1_identity_politeness_repair__l003`
  - title: Spell and clarify personal details
  - tutor mode: coach
  - speaking output: `speak_a1_1_identity_politeness_repair_003_recorded_output`
  - pronunciation target: `pron_a1_1_identity_politeness_repair_003_focus`
  - rubric: `rub_a1_1_identity_politeness_repair_v1`
  - flags: MVP
  - source/license: original_internal; final script: deferred

- `a1_foundations__a1_1_identity_politeness_repair__l004`
  - title: Phone/email survival without exposing real data
  - tutor mode: coach
  - speaking output: `speak_a1_1_identity_politeness_repair_004_recorded_output`
  - pronunciation target: `pron_a1_1_identity_politeness_repair_004_focus`
  - rubric: `rub_a1_1_identity_politeness_repair_v1`
  - flags: MVP
  - source/license: original_internal; final script: deferred

- `a1_foundations__a1_1_identity_politeness_repair__l005`
  - title: Occupation/student identity frame
  - tutor mode: coach
  - speaking output: `speak_a1_1_identity_politeness_repair_005_recorded_output`
  - pronunciation target: `pron_a1_1_identity_politeness_repair_005_focus`
  - rubric: `rub_a1_1_identity_politeness_repair_v1`
  - flags: MVP
  - source/license: original_internal; final script: deferred

- `a1_foundations__a1_1_identity_politeness_repair__l006`
  - title: Ask for repetition naturally
  - tutor mode: coach
  - speaking output: `speak_a1_1_identity_politeness_repair_006_recorded_output`
  - pronunciation target: `pron_a1_1_identity_politeness_repair_006_focus`
  - rubric: `rub_a1_1_identity_politeness_repair_v1`
  - flags: MVP
  - source/license: original_internal; final script: deferred

- `a1_foundations__a1_1_identity_politeness_repair__l007`
  - title: Slow down / one more time repair
  - tutor mode: coach
  - speaking output: `speak_a1_1_identity_politeness_repair_007_recorded_output`
  - pronunciation target: `pron_a1_1_identity_politeness_repair_007_focus`
  - rubric: `rub_a1_1_identity_politeness_repair_v1`
  - flags: MVP
  - source/license: original_internal; final script: deferred

- `a1_foundations__a1_1_identity_politeness_repair__l008`
  - title: Micro small talk: how are you
  - tutor mode: coach
  - speaking output: `speak_a1_1_identity_politeness_repair_008_recorded_output`
  - pronunciation target: `pron_a1_1_identity_politeness_repair_008_focus`
  - rubric: `rub_a1_1_identity_politeness_repair_v1`
  - flags: MVP
  - source/license: original_internal; final script: deferred

- `a1_foundations__a1_1_identity_politeness_repair__l009`
  - title: Introduce another person simply
  - tutor mode: coach
  - speaking output: `speak_a1_1_identity_politeness_repair_009_recorded_output`
  - pronunciation target: `pron_a1_1_identity_politeness_repair_009_focus`
  - rubric: `rub_a1_1_identity_politeness_repair_v1`
  - flags: MVP
  - source/license: original_internal; final script: deferred

- `a1_foundations__a1_1_identity_politeness_repair__l010`
  - title: Listener-only colloquial awareness 1
  - tutor mode: coach
  - speaking output: `speak_a1_1_identity_politeness_repair_010_recorded_output`
  - pronunciation target: `pron_a1_1_identity_politeness_repair_010_focus`
  - rubric: `rub_a1_1_identity_politeness_repair_v1`
  - flags: MVP
  - source/license: original_internal; final script: deferred

- `a1_foundations__a1_1_identity_politeness_repair__l011`
  - title: Identity and repair portfolio take
  - tutor mode: pronunciation_coach
  - speaking output: `speak_a1_1_identity_politeness_repair_011_recorded_output`
  - pronunciation target: `pron_a1_1_identity_politeness_repair_011_focus`
  - rubric: `rub_a1_1_identity_politeness_repair_v1`
  - flags: MVP, portfolio
  - source/license: original_internal; final script: deferred

- `a1_foundations__a1_1_identity_politeness_repair__l012`
  - title: A1.1 guided mini-board
  - tutor mode: coach
  - speaking output: `speak_a1_1_identity_politeness_repair_012_recorded_output`
  - pronunciation target: `pron_a1_1_identity_politeness_repair_012_focus`
  - rubric: `rub_a1_1_identity_politeness_repair_v1`
  - flags: MVP, checkpoint
  - source/license: original_internal; final script: deferred

### A1.2 Numbers, Time, Needs, Ordering, Directions

Unit ID: `a1_2_numbers_time_needs_ordering_directions`  
Shell count: 14

- `a1_foundations__a1_2_numbers_time_needs_ordering_directions__l001`
  - title: Numbers for survival transactions
  - tutor mode: coach
  - speaking output: `speak_a1_2_numbers_time_needs_ordering_directions_001_recorded_output`
  - pronunciation target: `pron_a1_2_numbers_time_needs_ordering_directions_001_focus`
  - rubric: `rub_a1_2_numbers_time_needs_ordering_directions_v1`
  - flags: standard shell
  - source/license: original_internal; final script: deferred

- `a1_foundations__a1_2_numbers_time_needs_ordering_directions__l002`
  - title: Prices and paying politely
  - tutor mode: coach
  - speaking output: `speak_a1_2_numbers_time_needs_ordering_directions_002_recorded_output`
  - pronunciation target: `pron_a1_2_numbers_time_needs_ordering_directions_002_focus`
  - rubric: `rub_a1_2_numbers_time_needs_ordering_directions_v1`
  - flags: standard shell
  - source/license: original_internal; final script: deferred

- `a1_foundations__a1_2_numbers_time_needs_ordering_directions__l003`
  - title: Time and appointment basics
  - tutor mode: coach
  - speaking output: `speak_a1_2_numbers_time_needs_ordering_directions_003_recorded_output`
  - pronunciation target: `pron_a1_2_numbers_time_needs_ordering_directions_003_focus`
  - rubric: `rub_a1_2_numbers_time_needs_ordering_directions_v1`
  - flags: standard shell
  - source/license: original_internal; final script: deferred

- `a1_foundations__a1_2_numbers_time_needs_ordering_directions__l004`
  - title: Need/want basic survival frame
  - tutor mode: coach
  - speaking output: `speak_a1_2_numbers_time_needs_ordering_directions_004_recorded_output`
  - pronunciation target: `pron_a1_2_numbers_time_needs_ordering_directions_004_focus`
  - rubric: `rub_a1_2_numbers_time_needs_ordering_directions_v1`
  - flags: standard shell
  - source/license: original_internal; final script: deferred

- `a1_foundations__a1_2_numbers_time_needs_ordering_directions__l005`
  - title: Ordering a simple item safely
  - tutor mode: roleplay_partner
  - speaking output: `speak_a1_2_numbers_time_needs_ordering_directions_005_recorded_output`
  - pronunciation target: `pron_a1_2_numbers_time_needs_ordering_directions_005_focus`
  - rubric: `rub_a1_2_numbers_time_needs_ordering_directions_v1`
  - flags: standard shell
  - source/license: original_internal; final script: deferred

- `a1_foundations__a1_2_numbers_time_needs_ordering_directions__l006`
  - title: Food and drink category choices
  - tutor mode: coach
  - speaking output: `speak_a1_2_numbers_time_needs_ordering_directions_006_recorded_output`
  - pronunciation target: `pron_a1_2_numbers_time_needs_ordering_directions_006_focus`
  - rubric: `rub_a1_2_numbers_time_needs_ordering_directions_v1`
  - flags: standard shell
  - source/license: original_internal; final script: deferred

- `a1_foundations__a1_2_numbers_time_needs_ordering_directions__l007`
  - title: Directions: left/right/straight basics
  - tutor mode: roleplay_partner
  - speaking output: `speak_a1_2_numbers_time_needs_ordering_directions_007_recorded_output`
  - pronunciation target: `pron_a1_2_numbers_time_needs_ordering_directions_007_focus`
  - rubric: `rub_a1_2_numbers_time_needs_ordering_directions_v1`
  - flags: standard shell
  - source/license: original_internal; final script: deferred

- `a1_foundations__a1_2_numbers_time_needs_ordering_directions__l008`
  - title: Where is it? location frame
  - tutor mode: coach
  - speaking output: `speak_a1_2_numbers_time_needs_ordering_directions_008_recorded_output`
  - pronunciation target: `pron_a1_2_numbers_time_needs_ordering_directions_008_focus`
  - rubric: `rub_a1_2_numbers_time_needs_ordering_directions_v1`
  - flags: standard shell
  - source/license: original_internal; final script: deferred

- `a1_foundations__a1_2_numbers_time_needs_ordering_directions__l009`
  - title: Transport destination survival
  - tutor mode: coach
  - speaking output: `speak_a1_2_numbers_time_needs_ordering_directions_009_recorded_output`
  - pronunciation target: `pron_a1_2_numbers_time_needs_ordering_directions_009_focus`
  - rubric: `rub_a1_2_numbers_time_needs_ordering_directions_v1`
  - flags: standard shell
  - source/license: original_internal; final script: deferred

- `a1_foundations__a1_2_numbers_time_needs_ordering_directions__l010`
  - title: Pharmacy/urgent need safe frame
  - tutor mode: coach
  - speaking output: `speak_a1_2_numbers_time_needs_ordering_directions_010_recorded_output`
  - pronunciation target: `pron_a1_2_numbers_time_needs_ordering_directions_010_focus`
  - rubric: `rub_a1_2_numbers_time_needs_ordering_directions_v1`
  - flags: standard shell
  - source/license: original_internal; final script: deferred

- `a1_foundations__a1_2_numbers_time_needs_ordering_directions__l011`
  - title: Clarify quantity and option
  - tutor mode: coach
  - speaking output: `speak_a1_2_numbers_time_needs_ordering_directions_011_recorded_output`
  - pronunciation target: `pron_a1_2_numbers_time_needs_ordering_directions_011_focus`
  - rubric: `rub_a1_2_numbers_time_needs_ordering_directions_v1`
  - flags: standard shell
  - source/license: original_internal; final script: deferred

- `a1_foundations__a1_2_numbers_time_needs_ordering_directions__l012`
  - title: Transaction repair lab
  - tutor mode: coach
  - speaking output: `speak_a1_2_numbers_time_needs_ordering_directions_012_recorded_output`
  - pronunciation target: `pron_a1_2_numbers_time_needs_ordering_directions_012_focus`
  - rubric: `rub_a1_2_numbers_time_needs_ordering_directions_v1`
  - flags: standard shell
  - source/license: original_internal; final script: deferred

- `a1_foundations__a1_2_numbers_time_needs_ordering_directions__l013`
  - title: Ordering/directions portfolio mission
  - tutor mode: roleplay_partner
  - speaking output: `speak_a1_2_numbers_time_needs_ordering_directions_013_recorded_output`
  - pronunciation target: `pron_a1_2_numbers_time_needs_ordering_directions_013_focus`
  - rubric: `rub_a1_2_numbers_time_needs_ordering_directions_v1`
  - flags: portfolio
  - source/license: original_internal; final script: deferred

- `a1_foundations__a1_2_numbers_time_needs_ordering_directions__l014`
  - title: A1.2 checkpoint board
  - tutor mode: coach
  - speaking output: `speak_a1_2_numbers_time_needs_ordering_directions_014_recorded_output`
  - pronunciation target: `pron_a1_2_numbers_time_needs_ordering_directions_014_focus`
  - rubric: `rub_a1_2_numbers_time_needs_ordering_directions_v1`
  - flags: checkpoint
  - source/license: original_internal; final script: deferred

### A1.3 Family, Routine, Preferences, Plans

Unit ID: `a1_3_family_routine_preferences_plans`  
Shell count: 14

- `a1_foundations__a1_3_family_routine_preferences_plans__l001`
  - title: People and family categories
  - tutor mode: coach
  - speaking output: `speak_a1_3_family_routine_preferences_plans_001_recorded_output`
  - pronunciation target: `pron_a1_3_family_routine_preferences_plans_001_focus`
  - rubric: `rub_a1_3_family_routine_preferences_plans_v1`
  - flags: standard shell
  - source/license: original_internal; final script: deferred

- `a1_foundations__a1_3_family_routine_preferences_plans__l002`
  - title: Describe one person simply
  - tutor mode: coach
  - speaking output: `speak_a1_3_family_routine_preferences_plans_002_recorded_output`
  - pronunciation target: `pron_a1_3_family_routine_preferences_plans_002_focus`
  - rubric: `rub_a1_3_family_routine_preferences_plans_v1`
  - flags: standard shell
  - source/license: original_internal; final script: deferred

- `a1_foundations__a1_3_family_routine_preferences_plans__l003`
  - title: Daily routine first frame
  - tutor mode: coach
  - speaking output: `speak_a1_3_family_routine_preferences_plans_003_recorded_output`
  - pronunciation target: `pron_a1_3_family_routine_preferences_plans_003_focus`
  - rubric: `rub_a1_3_family_routine_preferences_plans_v1`
  - flags: standard shell
  - source/license: original_internal; final script: deferred

- `a1_foundations__a1_3_family_routine_preferences_plans__l004`
  - title: Days and simple schedule
  - tutor mode: coach
  - speaking output: `speak_a1_3_family_routine_preferences_plans_004_recorded_output`
  - pronunciation target: `pron_a1_3_family_routine_preferences_plans_004_focus`
  - rubric: `rub_a1_3_family_routine_preferences_plans_v1`
  - flags: standard shell
  - source/license: original_internal; final script: deferred

- `a1_foundations__a1_3_family_routine_preferences_plans__l005`
  - title: Likes and dislikes
  - tutor mode: coach
  - speaking output: `speak_a1_3_family_routine_preferences_plans_005_recorded_output`
  - pronunciation target: `pron_a1_3_family_routine_preferences_plans_005_focus`
  - rubric: `rub_a1_3_family_routine_preferences_plans_v1`
  - flags: standard shell
  - source/license: original_internal; final script: deferred

- `a1_foundations__a1_3_family_routine_preferences_plans__l006`
  - title: Choose between options politely
  - tutor mode: coach
  - speaking output: `speak_a1_3_family_routine_preferences_plans_006_recorded_output`
  - pronunciation target: `pron_a1_3_family_routine_preferences_plans_006_focus`
  - rubric: `rub_a1_3_family_routine_preferences_plans_v1`
  - flags: standard shell
  - source/license: original_internal; final script: deferred

- `a1_foundations__a1_3_family_routine_preferences_plans__l007`
  - title: Simple plan for today/tomorrow
  - tutor mode: coach
  - speaking output: `speak_a1_3_family_routine_preferences_plans_007_recorded_output`
  - pronunciation target: `pron_a1_3_family_routine_preferences_plans_007_focus`
  - rubric: `rub_a1_3_family_routine_preferences_plans_v1`
  - flags: standard shell
  - source/license: original_internal; final script: deferred

- `a1_foundations__a1_3_family_routine_preferences_plans__l008`
  - title: Invite and respond safely
  - tutor mode: roleplay_partner
  - speaking output: `speak_a1_3_family_routine_preferences_plans_008_recorded_output`
  - pronunciation target: `pron_a1_3_family_routine_preferences_plans_008_focus`
  - rubric: `rub_a1_3_family_routine_preferences_plans_v1`
  - flags: standard shell
  - source/license: original_internal; final script: deferred

- `a1_foundations__a1_3_family_routine_preferences_plans__l009`
  - title: Say no politely
  - tutor mode: coach
  - speaking output: `speak_a1_3_family_routine_preferences_plans_009_recorded_output`
  - pronunciation target: `pron_a1_3_family_routine_preferences_plans_009_focus`
  - rubric: `rub_a1_3_family_routine_preferences_plans_v1`
  - flags: standard shell
  - source/license: original_internal; final script: deferred

- `a1_foundations__a1_3_family_routine_preferences_plans__l010`
  - title: Weather and comfort basics
  - tutor mode: coach
  - speaking output: `speak_a1_3_family_routine_preferences_plans_010_recorded_output`
  - pronunciation target: `pron_a1_3_family_routine_preferences_plans_010_focus`
  - rubric: `rub_a1_3_family_routine_preferences_plans_v1`
  - flags: standard shell
  - source/license: original_internal; final script: deferred

- `a1_foundations__a1_3_family_routine_preferences_plans__l011`
  - title: Home/city description first pass
  - tutor mode: coach
  - speaking output: `speak_a1_3_family_routine_preferences_plans_011_recorded_output`
  - pronunciation target: `pron_a1_3_family_routine_preferences_plans_011_focus`
  - rubric: `rub_a1_3_family_routine_preferences_plans_v1`
  - flags: standard shell
  - source/license: original_internal; final script: deferred

- `a1_foundations__a1_3_family_routine_preferences_plans__l012`
  - title: Routine and preference story rehearsal
  - tutor mode: pronunciation_coach
  - speaking output: `speak_a1_3_family_routine_preferences_plans_012_recorded_output`
  - pronunciation target: `pron_a1_3_family_routine_preferences_plans_012_focus`
  - rubric: `rub_a1_3_family_routine_preferences_plans_v1`
  - flags: portfolio
  - source/license: original_internal; final script: deferred

- `a1_foundations__a1_3_family_routine_preferences_plans__l013`
  - title: Social plan mini-mission
  - tutor mode: roleplay_partner
  - speaking output: `speak_a1_3_family_routine_preferences_plans_013_recorded_output`
  - pronunciation target: `pron_a1_3_family_routine_preferences_plans_013_focus`
  - rubric: `rub_a1_3_family_routine_preferences_plans_v1`
  - flags: standard shell
  - source/license: original_internal; final script: deferred

- `a1_foundations__a1_3_family_routine_preferences_plans__l014`
  - title: A1.3 checkpoint board
  - tutor mode: coach
  - speaking output: `speak_a1_3_family_routine_preferences_plans_014_recorded_output`
  - pronunciation target: `pron_a1_3_family_routine_preferences_plans_014_focus`
  - rubric: `rub_a1_3_family_routine_preferences_plans_v1`
  - flags: checkpoint
  - source/license: original_internal; final script: deferred

### A1.4 A1 Integration and Mexico Survival

Unit ID: `a1_4_a1_integration_mexico_survival`  
Shell count: 12

- `a1_foundations__a1_4_a1_integration_mexico_survival__l001`
  - title: A1 integrated intro plus repair
  - tutor mode: coach
  - speaking output: `speak_a1_4_a1_integration_mexico_survival_001_recorded_output`
  - pronunciation target: `pron_a1_4_a1_integration_mexico_survival_001_focus`
  - rubric: `rub_a1_4_a1_integration_mexico_survival_v1`
  - flags: standard shell
  - source/license: original_internal; final script: deferred

- `a1_foundations__a1_4_a1_integration_mexico_survival__l002`
  - title: Mexico arrival micro-scenario
  - tutor mode: roleplay_partner
  - speaking output: `speak_a1_4_a1_integration_mexico_survival_002_recorded_output`
  - pronunciation target: `pron_a1_4_a1_integration_mexico_survival_002_focus`
  - rubric: `rub_a1_4_a1_integration_mexico_survival_v1`
  - flags: standard shell
  - source/license: original_internal; final script: deferred

- `a1_foundations__a1_4_a1_integration_mexico_survival__l003`
  - title: Café/market survival scenario
  - tutor mode: roleplay_partner
  - speaking output: `speak_a1_4_a1_integration_mexico_survival_003_recorded_output`
  - pronunciation target: `pron_a1_4_a1_integration_mexico_survival_003_focus`
  - rubric: `rub_a1_4_a1_integration_mexico_survival_v1`
  - flags: standard shell
  - source/license: original_internal; final script: deferred

- `a1_foundations__a1_4_a1_integration_mexico_survival__l004`
  - title: Direction plus transport scenario
  - tutor mode: roleplay_partner
  - speaking output: `speak_a1_4_a1_integration_mexico_survival_004_recorded_output`
  - pronunciation target: `pron_a1_4_a1_integration_mexico_survival_004_focus`
  - rubric: `rub_a1_4_a1_integration_mexico_survival_v1`
  - flags: standard shell
  - source/license: original_internal; final script: deferred

- `a1_foundations__a1_4_a1_integration_mexico_survival__l005`
  - title: Meet someone and exchange basics
  - tutor mode: roleplay_partner
  - speaking output: `speak_a1_4_a1_integration_mexico_survival_005_recorded_output`
  - pronunciation target: `pron_a1_4_a1_integration_mexico_survival_005_focus`
  - rubric: `rub_a1_4_a1_integration_mexico_survival_v1`
  - flags: standard shell
  - source/license: original_internal; final script: deferred

- `a1_foundations__a1_4_a1_integration_mexico_survival__l006`
  - title: Politeness and register review
  - tutor mode: coach
  - speaking output: `speak_a1_4_a1_integration_mexico_survival_006_recorded_output`
  - pronunciation target: `pron_a1_4_a1_integration_mexico_survival_006_focus`
  - rubric: `rub_a1_4_a1_integration_mexico_survival_v1`
  - flags: standard shell
  - source/license: original_internal; final script: deferred

- `a1_foundations__a1_4_a1_integration_mexico_survival__l007`
  - title: Listener-only slang safety review
  - tutor mode: coach
  - speaking output: `speak_a1_4_a1_integration_mexico_survival_007_recorded_output`
  - pronunciation target: `pron_a1_4_a1_integration_mexico_survival_007_focus`
  - rubric: `rub_a1_4_a1_integration_mexico_survival_v1`
  - flags: standard shell
  - source/license: original_internal; final script: deferred

- `a1_foundations__a1_4_a1_integration_mexico_survival__l008`
  - title: A1 listening labyrinth
  - tutor mode: coach
  - speaking output: `speak_a1_4_a1_integration_mexico_survival_008_recorded_output`
  - pronunciation target: `pron_a1_4_a1_integration_mexico_survival_008_focus`
  - rubric: `rub_a1_4_a1_integration_mexico_survival_v1`
  - flags: standard shell
  - source/license: original_internal; final script: deferred

- `a1_foundations__a1_4_a1_integration_mexico_survival__l009`
  - title: A1 portfolio rehearsal
  - tutor mode: pronunciation_coach
  - speaking output: `speak_a1_4_a1_integration_mexico_survival_009_recorded_output`
  - pronunciation target: `pron_a1_4_a1_integration_mexico_survival_009_focus`
  - rubric: `rub_a1_4_a1_integration_mexico_survival_v1`
  - flags: portfolio
  - source/license: original_internal; final script: deferred

- `a1_foundations__a1_4_a1_integration_mexico_survival__l010`
  - title: A1 oral board part 1
  - tutor mode: coach
  - speaking output: `speak_a1_4_a1_integration_mexico_survival_010_recorded_output`
  - pronunciation target: `pron_a1_4_a1_integration_mexico_survival_010_focus`
  - rubric: `rub_a1_4_a1_integration_mexico_survival_v1`
  - flags: checkpoint
  - source/license: original_internal; final script: deferred

- `a1_foundations__a1_4_a1_integration_mexico_survival__l011`
  - title: A1 oral board part 2
  - tutor mode: coach
  - speaking output: `speak_a1_4_a1_integration_mexico_survival_011_recorded_output`
  - pronunciation target: `pron_a1_4_a1_integration_mexico_survival_011_focus`
  - rubric: `rub_a1_4_a1_integration_mexico_survival_v1`
  - flags: checkpoint
  - source/license: original_internal; final script: deferred

- `a1_foundations__a1_4_a1_integration_mexico_survival__l012`
  - title: A1 graduation preview and A2 bridge
  - tutor mode: coach
  - speaking output: `speak_a1_4_a1_integration_mexico_survival_012_recorded_output`
  - pronunciation target: `pron_a1_4_a1_integration_mexico_survival_012_focus`
  - rubric: `rub_a1_4_a1_integration_mexico_survival_v1`
  - flags: portfolio
  - source/license: original_internal; final script: deferred

## 6. Android/CMS implications

The matrix is immediately useful for Android and backend planning because every shell carries:

- stable lesson shell ID;
- stage and unit linkage;
- sequence index;
- activity slots;
- required audio flag;
- recording queue flag;
- prompt template dependency;
- source/license linkage;
- review state.

Android MVP should be able to render:

- Academy map for Pre-A and A1;
- locked/unlocked states;
- MVP proof-pack lessons;
- recording/retry queue;
- private portfolio captures;
- checkpoint/portfolio badges marked as internal/unpublished until review.

## 7. AI tutor implications

Every shell includes a required spoken output and an AI-feedback path. The tutor should not invent curriculum scope live. It should execute the reviewed shell constraints and return schema-aligned coaching.

Tutor modes represented in this matrix include:

- `onboarding_mentor`
- `pronunciation_coach`
- `profe`
- `coach`
- `roleplay_partner`

The next AI-tutor contract artifact should convert these tutor-mode IDs into prompt contracts and structured feedback schemas.

## 8. Assessment implications

Rubric IDs are seeded but not fully authored. The next rubric package should define scoring dimensions and bands for:

- Pre-A baseline;
- A1.0 mini-board;
- A1.1 mini-board;
- A1.2 checkpoint;
- A1.3 checkpoint;
- A1 oral board;
- A1 portfolio readiness.

Current matrix policy:

- AI feedback is formative.
- Low-confidence ASR triggers retry/coaching, not harsh failure.
- Human review is required before public badges or high-stakes claims.

## 9. Validation completed

Validation passed:

- 66 lesson shells validated against `lesson_shell.schema.json`.
- Source record validated against `source_record.schema.json`.
- Content pack manifest validated against `content_pack_manifest.schema.json`.
- Unique lesson-shell IDs confirmed.
- Count assertions passed:
  - Pre-A = 6;
  - A1 = 60;
  - total = 66;
  - MVP proof pack = 26.
- Every shell includes source records.
- Every shell includes speaking output specs.
- Every shell requires offline audio planning.

## 10. Non-goals

This artifact does not create:

- final scripts;
- final examples;
- final vocabulary lists;
- final SRS cards;
- final audio recordings;
- final prompt templates;
- final rubric descriptors;
- final UI flows.

Those remain deferred until the relevant P0/P1 artifacts are complete.

## 11. Next required artifact

Next move:

- Create `23-assessment-rubric-pack.md`.

Why this comes next:

- The lesson matrix now has shells and seeded rubric IDs.
- The product cannot credibly gate progress or show graduation language without rubrics.
- Rubrics define what “speaking-first mastery” means at Pre-A/A1 and later B2 Core Graduation.

The next artifact should define:

- A1 lesson/checkpoint rubric dimensions;
- A1 oral-board score bands;
- Pre-A baseline policy;
- critical failures;
- retry/repair rules;
- AI vs human review policy;
- evidence required for private portfolio artifacts.

## 12. Bottom line

P0.3 turns the strategy into the first actual content production surface.

We now have a schema-valid Pre-A + A1 shell matrix that can feed CMS, Android, AI tutor planning, speech validation, and review operations without prematurely writing final lesson content.
