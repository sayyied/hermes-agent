# Eternal Speak — Curriculum CMS, Content Model, and Build Backlog

Status: Draft product spec  
Audience: product, curriculum, engineering, design, review operations  
Scope: Mexican-first Spanish learning product, Android-first MVP  
Out of scope: full lesson scripts, copied examples, copied vocabulary lists, copied exercises, copied book/app sequencing

## 1. Product principles

- **Mexican-first, transferable Spanish:** default dialect, voices, scenarios, and culture are Mexican Spanish, while grammar foundations remain broadly useful across Latin America.
- **Speaking-first:** every content unit should lead to a spoken output, not only recognition or multiple-choice completion.
- **Original content only:** LearnCraft and the La Cucaracha Sara books may inform category-level inspiration and market gaps, but production content must be newly authored, reviewed, and licensed.
- **Android-first delivery:** content format must support offline caching, short mobile sessions, audio-first practice, low-latency tutor prompts, and progressive sync.
- **Composable curriculum:** lessons are assembled from versioned objectives, activities, source records, media assets, rubrics, and review states.
- **Reviewable by humans:** every published lesson must pass Spanish pedagogy, Mexican Spanish authenticity, safety/register, IP/licensing, and QA review gates.

## 2. CMS goals

The CMS should let the team:

1. Model a staged Spanish curriculum without hardcoding lesson order in the app.
2. Track source/license provenance for every objective, asset, prompt, activity, and cultural note.
3. Generate Android-ready lesson bundles with stable IDs, versions, hashes, and offline asset manifests.
4. Support human review workflows before publishing.
5. Keep detailed lesson authoring deferred until after the content architecture and backlog are approved.
6. Prevent accidental reuse of copyrighted text, vocabulary lists, exercise sequences, illustrations, and examples from third-party materials.

## 3. Core content entities

### 3.1 Curriculum hierarchy

- **Program**
  - Example: `spanish_en_mx_core`
  - Defines learner source language, target language, dialect strategy, release channel, certification promise, and graduation criteria.
- **Track**
  - Examples: `core_graduation`, `alumni_mastery`, `mexican_slang_safe_use`, `travel_survival`, `professional_register`.
  - Defines audience, prerequisites, assessment policy, and unlock rules.
- **Stage**
  - CEFR/ACTFL-inspired progression band, not a formal accreditation claim unless separately reviewed.
  - Suggested bands: Foundations, Survival, Social, Independent, Real-World Graduation, Alumni/Mastery.
- **Unit**
  - A thematic capability cluster, e.g. greetings, food ordering, directions, family, appointments, work, conflict repair, media listening.
- **Lesson shell**
  - A planned lesson container with objectives, targets, activity slots, assessment, source/license metadata, and review status.
  - Full lesson content is intentionally deferred.
- **Activity template**
  - Reusable interaction type: listen-and-repeat, roleplay, pronunciation compare, micro-dialogue, SRS review, dictation, grammar noticing, scenario mission, oral checkpoint.
- **Assessment checkpoint**
  - A rubric-backed task that gates stage/unit progress.
- **Capstone**
  - Real-world integrated performance task with portfolio artifact.

### 3.2 Pedagogical atoms

- **Can-do objective**
  - Learner-facing communicative outcome.
  - Example shape only: “I can introduce myself and ask someone’s name in a casual Mexican context.”
- **Grammar target**
  - One or more grammar concepts linked to examples authored inside Eternal Speak.
- **Vocabulary concept set**
  - Semantic set, not copied word list.
  - Stores original selected terms and reviewer notes after authoring.
- **Pronunciation target**
  - Sound, stress, rhythm, intonation, reduction, or intelligibility focus.
- **Listening input spec**
  - Describes required audio characteristics: speaker region, speed, register, noise level, transcript availability, and licensing.
- **Speaking output spec**
  - Defines expected learner response type, constraints, success criteria, recording requirement, and feedback mode.
- **Culture/register note**
  - Original explanation of context, politeness, risk, region, formality, and safe alternatives.
- **Slang/register item**
  - Metadata-rich item with region, formality, risk, who can say it, safe alternatives, and listener-vs-speaker distinction.
- **SRS item**
  - Flashcard or recall item derived from approved original lesson content.
- **Tutor prompt template**
  - Structured prompt for AI tutor mode with allowed feedback fields, safety constraints, and target language ratio.
- **Rubric**
  - Criteria and thresholds for pronunciation, comprehension, grammar, vocabulary, pragmatic fit, and confidence.

### 3.3 Media and asset entities

- **Audio asset**
  - Native-speaker recording, synthetic voice, learner recording, or comparison audio.
  - Must include speaker consent/licensing, region, voice profile, transcript, duration, loudness normalization, and usage rights.
- **Image/illustration asset**
  - Original, commissioned, generated with commercial rights, or licensed stock.
- **Transcript/caption**
  - Original transcript aligned to audio/video asset.
- **Offline bundle**
  - Android-deliverable package of lesson JSON, audio, images, checksums, and min app version.
- **Portfolio artifact**
  - Learner recording, oral-board attempt, capstone submission, certificate metadata.

### 3.4 Review and operations entities

- **Source record**
  - Tracks inspiration/reference/license status and prohibited-use flags.
- **Content version**
  - Immutable version of lesson shell, activity, asset, prompt, or rubric.
- **Review task**
  - Human review assignment with role, checklist, decision, timestamp, and comments.
- **Issue**
  - Blocking or non-blocking content defect: IP risk, dialect concern, grammar error, unsafe slang, ASR unreliability, Android performance, accessibility.
- **Release manifest**
  - Published set of content versions by app channel and locale.

## 4. Suggested CMS data model

### 4.1 Program

```yaml
program:
  id: spanish_en_mx_core
  title: Eternal Speak Spanish — Mexican First
  learner_language: en-US
  target_language: es-MX
  dialect_policy: mexican_first_transferable_latam
  default_voice_region: Mexico
  outcome_claim: practical_real_world_fluency
  accreditation_status: not_accredited
  tracks: []
  created_at: ISO-8601
  updated_at: ISO-8601
```

### 4.2 Lesson shell

```yaml
lesson_shell:
  id: les_mx_foundations_001
  slug: foundations-greetings-intros-shell
  status: planned
  program_id: spanish_en_mx_core
  track_id: core_graduation
  stage_id: foundations
  unit_id: introductions
  sequence_index: 1
  title_working: Greetings and first introductions
  can_do_objectives:
    - obj_intro_name_casual
  grammar_targets:
    - gram_ser_llamarse_intro
  vocabulary_sets:
    - vocab_greetings_basic_original
  pronunciation_targets:
    - pron_stress_basic_names
  listening_input_specs:
    - listen_native_mx_slow_clear_intro
  speaking_output_specs:
    - speak_self_intro_10_seconds
  culture_register_notes:
    - culture_tu_usted_intro_basic
  slang_register_items: []
  activity_slots:
    - slot: warmup_audio_recognition
      template_id: act_listen_choose
      required: true
    - slot: speaking_practice
      template_id: act_ai_roleplay_constrained
      required: true
    - slot: oral_checkpoint
      template_id: act_recorded_response_rubric
      required: true
  srs_generation_policy: generate_from_approved_original_content_only
  assessment_rubric_id: rub_intro_foundations_v1
  mastery_threshold:
    completion: required_activities_complete
    comprehension: 80
    speaking: intelligible_with_minor_support
    retry_policy: coach_then_retry
  offline_assets_required:
    audio: true
    images: optional
    model_prompts: true
  source_record_ids:
    - src_internal_curriculum_blueprint_v1
  review_state: not_started
  version: 0.1.0
```

### 4.3 Source record

```yaml
source_record:
  id: src_learncraft_market_scan
  source_type: competitor_reference
  title: LearnCraft market/pedagogy inspiration
  owner_or_author: third_party
  access_method: public_observation_or_user_reference
  license_status: not_licensed_for_content_reuse
  permitted_use:
    - market_gap_analysis
    - broad_pedagogical_category_inspiration
  prohibited_use:
    - copying_text
    - copying_examples
    - copying_vocabulary_lists
    - copying_lesson_sequence
    - copying_exercise_design
    - copying_ui_assets
  notes: Use only to identify what Eternal Speak should do differently or better.
  review_required: ip_legal
```

### 4.4 Review task

```yaml
review_task:
  id: rev_les_mx_foundations_001_pedagogy
  content_entity_type: lesson_shell
  content_entity_id: les_mx_foundations_001
  content_version: 0.1.0
  role: spanish_pedagogy_reviewer
  assignee: TBD
  checklist_id: chk_pedagogy_v1
  decision: pending
  blockers: []
  comments: []
  created_at: ISO-8601
  completed_at: null
```

## 5. Lesson matrix schema

This is the planning matrix for lesson shells. It should be created before full lesson authoring.

Required fields:

- **Matrix row ID:** stable row identifier.
- **Program ID:** e.g. `spanish_en_mx_core`.
- **Track:** core graduation, alumni/mastery, travel, professional, slang-safe-use.
- **Stage:** Foundations, Survival, Social, Independent, Real-World Graduation, Alumni/Mastery.
- **Unit:** thematic capability cluster.
- **Lesson shell ID:** stable CMS ID.
- **Sequence index:** order within unit.
- **Working title:** internal title, not final marketing copy.
- **Can-do objective IDs:** linked objectives.
- **Grammar target IDs:** linked grammar concepts.
- **Vocabulary set IDs:** original concept sets only.
- **Pronunciation target IDs:** sound/rhythm/stress/intelligibility targets.
- **Listening input spec IDs:** audio requirements, not copied transcripts.
- **Speaking output spec IDs:** expected learner production.
- **Reading/writing task spec IDs:** optional for Android-first short sessions.
- **Culture/register note IDs:** original cultural explanations.
- **Slang/register item IDs:** when relevant; includes risk metadata.
- **AI tutor mode:** Profe, Coach, Compadre/Comadre, Examinador, Cultural Guide, Professional Mode, Street Mode, Chaos Mode.
- **Tutor prompt template ID:** reviewed structured prompt.
- **SRS generation policy:** whether items are generated and from what approved source.
- **Assessment rubric ID:** linked rubric.
- **Mastery threshold:** pass criteria and retry policy.
- **Offline asset requirements:** audio/image/model prompt/caption flags.
- **Accessibility requirements:** captions, transcript, tap targets, dyslexia-friendly text, hearing-friendly alternatives.
- **Android feature dependency:** speech recording, ASR, TTS, offline audio, tutor chat, SRS, media cache, portfolio.
- **Source record IDs:** all references and inspiration records.
- **License status:** internal original, commissioned, licensed, public domain, not licensed for reuse, needs review.
- **Human review state:** not started, in authoring, pedagogy review, dialect review, IP review, safety review, QA review, approved, published, deprecated.
- **Reviewer assignments:** pedagogy, Mexican Spanish, IP/legal, safety/register, QA/accessibility.
- **Publish channel:** internal, alpha, beta, production.
- **Content version:** semantic version.
- **Last updated:** timestamp.

Example planning rows only; not full lessons:

```yaml
lesson_matrix:
  - row_id: mx_core_foundations_001
    track: core_graduation
    stage: Foundations
    unit: Introductions
    lesson_shell_id: les_mx_foundations_001
    working_title: Greetings and first introductions
    can_do_objectives: [obj_intro_name_casual]
    grammar_targets: [gram_ser_llamarse_intro]
    vocabulary_sets: [vocab_greetings_basic_original]
    pronunciation_targets: [pron_stress_basic_names]
    tutor_mode: Coach
    android_feature_dependency: [audio_playback, speech_recording, tutor_feedback]
    source_record_ids: [src_internal_curriculum_blueprint_v1]
    license_status: internal_original_planned
    human_review_state: not_started

  - row_id: mx_core_survival_001
    track: core_graduation
    stage: Survival
    unit: Food and ordering
    lesson_shell_id: les_mx_survival_food_001
    working_title: Ordering something simple
    can_do_objectives: [obj_order_simple_food]
    grammar_targets: [gram_quiero_pedir_polite_chunks]
    vocabulary_sets: [vocab_food_ordering_original]
    pronunciation_targets: [pron_polite_question_intonation]
    tutor_mode: Cultural Guide
    android_feature_dependency: [audio_playback, roleplay, speech_recording, srs]
    source_record_ids: [src_internal_curriculum_blueprint_v1]
    license_status: internal_original_planned
    human_review_state: not_started
```

## 6. Source and license status policy

### 6.1 Source types

- `internal_original`: created by Eternal Speak team.
- `commissioned_original`: created by contractor under work-for-hire or assignment agreement.
- `licensed_third_party`: explicit license permits the planned use.
- `public_domain`: verified public domain in all target markets.
- `open_license`: license such as CC BY, CC BY-SA, etc.; terms tracked.
- `competitor_reference`: observed only for product inspiration; not content reuse.
- `book_reference`: legally acquired reference material; not content reuse unless licensed.
- `user_uploaded_reference`: high risk; must be treated as inspiration only until rights are verified.
- `generated_asset`: AI-generated or synthetic asset; must track provider terms and prompt provenance.

### 6.2 License statuses

- `approved_original`
- `approved_commissioned`
- `approved_licensed`
- `approved_public_domain`
- `approved_open_license_with_attribution`
- `not_licensed_for_reuse`
- `rights_unknown`
- `needs_ip_review`
- `blocked_do_not_use`

### 6.3 LearnCraft and La Cucaracha Sara guardrails

Permitted:

- Identify broad market categories, such as conversational practice, story-based learning, grammar explanations, cultural notes, or gamified review.
- Note product gaps that Eternal Speak can solve with original methods.
- Compare high-level user experience patterns.

Prohibited without explicit license:

- Copying text, dialogues, examples, jokes, stories, prompts, tables, chapter structure, vocabulary/slang lists, grammar explanations, worksheets, exercise order, audio, art, screenshots, or UI assets.
- Using uploaded books/PDFs as production source material.
- Paraphrasing distinctive examples or story beats closely enough to be derivative.

Required controls:

- Every lesson shell must list source records.
- Every lesson draft must pass IP review before beta or production release.
- Any source marked `not_licensed_for_reuse`, `rights_unknown`, or `blocked_do_not_use` must not be used to generate learner-facing content.
- If a third-party work becomes central to the product thesis, pursue licensing or partnership before content production.

## 7. Human review workflow

### 7.1 Workflow states

1. **Planned**
   - Lesson shell exists with objectives, targets, and source records.
   - No full lesson content required.
2. **Authoring**
   - Original examples, dialogue, audio scripts, activities, and prompts are drafted.
   - Authors must cite only approved source records.
3. **Self-check**
   - Author completes originality, dialect, level, and Android fit checklist.
4. **Spanish pedagogy review**
   - Checks progression, grammar accuracy, learner load, practice design, assessment alignment.
5. **Mexican Spanish authenticity review**
   - Native/near-native Mexican Spanish reviewer checks naturalness, regional fit, transferability, and overgeneralization.
6. **Safety/register review**
   - Checks slang risk, politeness, identity-sensitive content, harassment/sexual/violent content, and who-should-say-it metadata.
7. **IP/license review**
   - Confirms source records, permissions, attribution, originality, and no copying from LearnCraft/books/uploads.
8. **Audio/media QA**
   - Checks rights, audio quality, transcript alignment, captions, file size, loudness, and offline manifest.
9. **Android QA/accessibility**
   - Checks rendering, offline cache, session length, tap targets, captions, screen reader labels, low-bandwidth behavior.
10. **Approved**
   - Content version locked and ready for internal release manifest.
11. **Published**
   - Included in a channel-specific release manifest.
12. **Deprecated/retired**
   - Replaced due to quality, licensing, pedagogy, or product changes.

### 7.2 Review roles

- **Curriculum owner:** owns scope, progression, graduation criteria, and publish readiness.
- **Content author:** creates original lesson content after lesson shells are approved.
- **Spanish pedagogy reviewer:** validates instructional quality.
- **Mexican Spanish reviewer:** validates naturalness, region, and culture.
- **Safety/register reviewer:** validates slang and sensitive content.
- **IP/legal reviewer:** validates licensing and originality.
- **Audio producer/reviewer:** validates recordings and media assets.
- **Android QA reviewer:** validates app delivery and accessibility.
- **Release manager:** owns manifests, rollback, and versioning.

### 7.3 Review checklists

Minimum approval gates:

- **Originality:** no copied/proprietary learner-facing content.
- **Source traceability:** all references and assets have source records.
- **License clarity:** no `rights_unknown` or `not_licensed_for_reuse` content in learner-facing fields.
- **Mexican-first quality:** natural Mexican Spanish where intended; no false claim that one Mexican variety represents all speakers.
- **Transferability:** core grammar and basic vocabulary remain broadly useful.
- **Speaking alignment:** every lesson has a speaking output or intentional exception.
- **Assessment alignment:** rubric measures the can-do objective.
- **Android fit:** feasible in short mobile sessions, with offline and accessibility requirements documented.
- **AI tutor containment:** prompts are structured, safe, reviewable, and versioned.

## 8. Android-first content delivery requirements

- Use compact JSON bundles with stable IDs and semantic versions.
- Keep media references separate from lesson metadata so Android can lazy-download or offline-cache.
- Include content hash and min app version in each release manifest.
- Support partial bundle updates for typo fixes, prompt updates, and audio replacements.
- Store tutor prompt template IDs instead of raw unversioned prompts in app code.
- Allow the app to hide content that depends on unavailable features, e.g. ASR or network tutor.
- Include transcript/caption fallback for audio-first tasks.
- Do not make progression depend solely on ASR confidence; combine self-check, rubric, retries, and tutor coaching.

## 9. Build backlog structure

### Epic A — CMS foundation and content graph

User stories:

- As a curriculum owner, I can create programs, tracks, stages, units, and lesson shells so curriculum structure is explicit before full lesson writing.
- As a content author, I can link objectives, grammar targets, vocabulary concept sets, pronunciation targets, and activity slots to a lesson shell.
- As an engineer, I can export a versioned lesson shell as JSON for Android consumption.
- As a release manager, I can generate a release manifest containing approved content versions and asset hashes.

Acceptance criteria:

- CMS supports all core hierarchy entities.
- Entity IDs are stable and human-readable.
- Content versions are immutable after approval.
- Export validates required fields before manifest inclusion.

### Epic B — Lesson matrix planner

User stories:

- As a curriculum owner, I can view and edit the lesson matrix by stage, unit, and track.
- As a reviewer, I can see review state, source/license status, and Android dependencies for each row.
- As a product manager, I can filter lessons by release phase, channel, risk, and missing assets.

Acceptance criteria:

- Matrix includes the schema listed in this document.
- Rows can exist as shells without full lesson content.
- Matrix blocks production release for missing source/license or review status.

### Epic C — Source/license provenance and IP guardrails

User stories:

- As an IP reviewer, I can inspect every source record linked to a lesson shell, activity, asset, prompt, and rubric.
- As a content author, I am warned when attempting to use a source marked `not_licensed_for_reuse`, `rights_unknown`, or `blocked_do_not_use`.
- As a release manager, I cannot publish content with unresolved license states.

Acceptance criteria:

- Source records are mandatory for lesson shells and media assets.
- License status appears in matrix and release validation.
- LearnCraft/books/uploads are represented as inspiration-only references unless licensed.

### Epic D — Human review workflow

User stories:

- As a curriculum owner, I can assign review tasks by role.
- As a reviewer, I can approve, request changes, or block content with structured comments.
- As a release manager, I can see which gates are incomplete before publishing.

Acceptance criteria:

- Review state machine matches Section 7.
- Approval requires pedagogy, Mexican Spanish, safety/register, IP/license, media QA, and Android QA gates as applicable.
- Blocking issues prevent release manifest inclusion.

### Epic E — Android content bundle integration

User stories:

- As an Android learner, I can download lesson metadata and required assets efficiently.
- As an Android learner, I can continue eligible activities offline.
- As an engineer, I can validate bundle schema compatibility with the installed app version.

Acceptance criteria:

- Bundle includes lesson JSON, asset manifest, hashes, content version, and min app version.
- App can gracefully hide or defer network-required tutor activities.
- Captions/transcripts are available for listening activities.

### Epic F — AI tutor prompt template library

User stories:

- As a curriculum owner, I can choose a tutor mode for each lesson shell.
- As a prompt reviewer, I can review versioned prompt templates before release.
- As a learner, I receive feedback aligned to the lesson objective and rubric.

Acceptance criteria:

- Prompt templates are versioned and linked by ID.
- Prompts specify allowed feedback fields and safety constraints.
- Prompts do not contain copied third-party examples.

### Epic G — Audio and pronunciation asset pipeline

User stories:

- As an audio producer, I can upload or register audio with rights, speaker region, transcript, and quality metadata.
- As a learner, I can compare my recording to approved native/synthetic audio.
- As a QA reviewer, I can flag audio quality, transcript, or licensing defects.

Acceptance criteria:

- Audio assets require license/consent metadata.
- Pronunciation activities include fallback behavior when ASR confidence is low.
- Offline bundle size budgets are visible before release.

### Epic H — Assessment, mastery, and graduation records

User stories:

- As a learner, I can complete oral checkpoints and capstones that prove real-world skill.
- As a curriculum owner, I can define mastery thresholds per lesson, unit, stage, and capstone.
- As a product manager, I can distinguish Core Graduation from Alumni/Mastery outcomes.

Acceptance criteria:

- Rubrics link to can-do objectives.
- Progression does not rely only on multiple-choice or ASR confidence.
- Graduation record includes portfolio artifacts and assessment versions.

### Epic I — Admin analytics and quality operations

User stories:

- As a content ops lead, I can see stale reviews, blocked IP items, high-failure lessons, and retry hotspots.
- As a curriculum owner, I can identify lessons with poor speaking completion or low confidence.
- As a release manager, I can roll back a problematic content version.

Acceptance criteria:

- Dashboard tracks review throughput, blocked content, publish readiness, and learner performance signals.
- Release manifests support rollback to prior approved content versions.
- Analytics avoid storing unnecessary sensitive learner audio data.

## 10. Release phases

### Phase 0 — Alignment and guardrails

Deliverables:

- Product principles approved.
- Source/license policy approved.
- Lesson matrix schema approved.
- Human review workflow approved.
- Decision made on CMS build vs headless CMS adaptation.

Exit criteria:

- No full lesson writing begins until IP guardrails and matrix fields are accepted.

### Phase 1 — CMS/content model MVP

Deliverables:

- Program/track/stage/unit/lesson shell entities.
- Source record and license status tracking.
- Lesson matrix view.
- Basic review tasks.
- JSON export prototype.

Exit criteria:

- A small set of lesson shells can be planned, reviewed at shell level, and exported without full lesson content.

### Phase 2 — Internal curriculum planning alpha

Deliverables:

- Core Graduation stage/unit map.
- First batch of lesson shells across Foundations and Survival.
- Source records for all inspiration/reference materials.
- Review checklist templates.
- Android dependency mapping per lesson shell.

Exit criteria:

- Curriculum owner and reviewers can use the CMS to approve lesson shells for authoring.

### Phase 3 — Original content authoring pilot

Deliverables:

- Original authored content for a very small pilot set only after shell approval.
- Audio pipeline test.
- Tutor prompt template test.
- IP/legal review of pilot.
- Android bundle integration test.

Exit criteria:

- Pilot content passes all review gates and runs on Android internal build.

### Phase 4 — Closed alpha

Deliverables:

- Expanded Foundations content.
- Speaking practice and oral checkpoint loop.
- Offline bundle support.
- Learner feedback instrumentation.
- Rollbackable release manifests.

Exit criteria:

- Closed alpha learners can complete a coherent mini-path without manual intervention.

### Phase 5 — Beta

Deliverables:

- Foundations plus initial Survival path.
- Review operations scaled to multiple reviewers.
- Quality dashboards.
- Accessibility pass.
- Clear non-accredited graduation language.

Exit criteria:

- Beta content quality, originality, Android stability, and learner outcomes meet launch thresholds.

### Phase 6 — Public launch

Deliverables:

- Production Core Graduation starter path.
- Marketing-safe claims.
- Support and issue triage workflow.
- Content update/rollback playbook.
- Alumni/Mastery roadmap, but not required for launch.

Exit criteria:

- Production release manifest contains only approved, licensed/original, reviewed content versions.

## 11. Deferred: detailed lesson design

Detailed lesson scripts, dialogues, exercises, vocabulary entries, SRS cards, AI tutor interactions, and audio scripts should be created **last**, after the CMS model, matrix schema, source/license workflow, review gates, and Android delivery pipeline are approved.

When detailed lesson design begins, each lesson must:

- Use original examples, explanations, dialogue, and activities.
- Avoid copying or close paraphrasing from LearnCraft, La Cucaracha Sara, uploaded books, or any unlicensed source.
- Start from approved lesson shells and source records.
- Include review-ready rationale for objective, grammar, vocabulary, pronunciation, culture/register, speaking output, assessment, and Android fit.
- Pass all human review gates before learner-facing release.

No full lessons are included in this document by design.
