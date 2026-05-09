# Eternal Speak MVP Sequence and Release Gates

Status: post-audit release sequencing plan  
Purpose: define the safest order from implementation start to beta.

## 1. Sequence principle

Build the spine before the muscles. Do not write full lesson content or public marketing until contracts, validators, app shell, provider boundaries, and rollback paths exist.

## 2. Foundation milestone

Milestone: Build Foundation Green.

Required:

- repo/app skeleton;
- validation CLI;
- schema/YAML/OpenAPI checks;
- required artifact manifest check;
- guardrail/banned-claim scanner;
- no provider keys in Android or repo;
- content pack validator prototype.

Gate: implementation can proceed to app/backend integration.

## 3. Speaking-loop milestone

Milestone: First Speaking Win Green.

Required:

- Android shell loads content pack;
- first lesson renders;
- mic permission and denied fallback work;
- recording preflight works;
- fake speech provider returns result;
- low-confidence retry/coaching UI works;
- tutor feedback schema validates;
- raw audio transient behavior verified.

Gate: internal alpha can begin.

## 4. Provider validation milestone

Milestone: Provider Evidence Green.

Required:

- STT/TTS/LLM/pronunciation provider routes server-side;
- measured latency/cost/quality data;
- noisy/device matrix run;
- fallback/degrade path tested;
- no hard progression gate based solely on ASR confidence.

Gate: closed beta speech scoring can begin with caution labels.

## 5. Content beta milestone

Milestone: Content Pack Beta Green.

Required:

- source/license records complete;
- originality review passed;
- Mexican Spanish/native review passed;
- pedagogy review passed;
- audio rights complete;
- Android package checksum/offline test passed;
- rollback version tested.

Gate: closed beta content release allowed.

## 6. Public launch milestone

Milestone: Public Launch Candidate Green.

Required:

- privacy/TOS/certificate claims legal-reviewed;
- go/no-go dashboard green or explicitly waived;
- support macros ready;
- provider outage/cost spike/bad AI output/privacy/content rollback/app hotfix runbooks tested;
- Play Store/landing/paywall copy claim scan passed;
- analytics excludes raw audio/full transcripts by default;
- pricing/provider cost assumptions replaced with measured beta data.

Gate: staged public launch allowed.

## 7. Do-not-cross lines

Do not enter public launch if:

- legal/privacy review is incomplete;
- provider keys are exposed to Android;
- content source/license status is unknown;
- raw audio retention behavior is unverified;
- official CEFR/ACTFL certification claims appear;
- guaranteed fluency/native accent claims appear;
- rollback has not been tested.
