# Eternal Speak Validation and CI Plan

Status: post-audit validation plan  
Purpose: turn one-off audit checks into repeatable development guardrails.

## 1. CI command goal

Create one command that can run locally and in CI:

`python tools/validate_eternal_speak.py`

The command should fail fast and explain exactly which file or guardrail broke.

## 2. Required checks

### Artifact manifest check

- verify required files exist;
- verify required directories exist;
- verify `index.md` contains current phase artifacts.

### JSON/JSON Schema parse

- parse every `.json` file;
- validate schemas are syntactically valid JSON Schema;
- optionally validate sample data against schemas.

### YAML parse

- parse every `.yaml` and `.yml` file;
- fail on empty required data files;
- report top-level keys.

### OpenAPI check

- parse `api/openapi.yaml`;
- require OpenAPI `3.1.0`;
- require critical endpoints;
- require critical schemas;
- resolve `$ref` references;
- optionally run generated contract tests.

### Guardrail scanner

Required pass phrases/meaning:

- Mexican-first;
- raw audio is transient by default;
- model training requires explicit opt-in;
- ASR confidence is never sole speaking-score evidence;
- official CEFR/ACTFL certification claims are blocked unless externally accredited/legal-approved;
- original or properly licensed content only;
- children/minors are out of initial scope;
- Android never calls providers directly;
- provider keys stay server-side only.

Banned or review-required claims:

- official CEFR certificate;
- ACTFL-certified level;
- guaranteed fluency;
- fluent in 30 days;
- native accent guarantee;
- accent elimination;
- employment/school/immigration/exam guarantee;
- better than named competitor without substantiation.

Allow banned phrases only in explicit banned/prohibited/review-required sections.

### Android/provider secret scan

- scan Android resources/build files for provider keys;
- scan repo for known provider secret patterns;
- fail if provider SDK calls are added directly to Android outside approved abstraction.

### Content pack source/license check

- every content entity links source records;
- source/license status must be approved for target channel;
- blocked/questionable/pending/unknown statuses fail release builds.

## 3. Outputs

Validator should print:

- pass/fail summary;
- files checked;
- parse failures;
- missing artifacts;
- missing guardrails;
- banned claim locations;
- source/license blockers;
- recommended fix.

## 4. CI stages

Recommended CI stages:

1. docs/data validation;
2. backend contract validation;
3. Android unit tests;
4. content pack validation;
5. guardrail/secret scan;
6. package/release candidate validation.

## 5. Acceptance criteria

Validation/CI is accepted when:

- one local command reproduces the audit snapshot;
- CI fails on missing required artifact;
- CI fails on invalid JSON/YAML/OpenAPI;
- CI fails on missing provider-key guardrail;
- CI fails on unsafe claim outside banned/prohibited sections;
- CI fails on source/license unknown for public content;
- output is actionable enough for authors/engineers to fix without guessing.
