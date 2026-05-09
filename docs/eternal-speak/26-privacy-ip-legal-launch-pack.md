# 26 — Eternal Speak Privacy/IP/Legal Launch Pack

Status: P0.7 privacy, IP, and legal launch pack created  
Audience: product, Android, backend, AI/speech engineering, curriculum, content, legal/privacy, support, growth, launch ops  
Source docs: `07-source-and-ip-notes.md`, `09-ai-tutor-speech-pronunciation-spec.md`, `21-cms-schema-package-spec.md`, `22-mvp-a1-lesson-matrix.md`, `23-assessment-rubric-pack.md`, `24-ai-tutor-contracts-and-prompt-schemas.md`, `25-speech-session-validation-and-device-test-plan.md`  
Scope: privacy policy draft, terms outline, data inventory, retention schedule, consent copy, vendor/subprocessor checklist, source/license registry template, originality checklist, certificate/claim review packet.  
Product invariant: Eternal Speak protects voice data, uses original/licensed content only, and makes graduation claims as internal CEFR-aligned/ACTFL-informed evidence — not official certification unless externally accredited.

## 1. Purpose

This artifact completes P0.7 from the next-phase plan.

Eternal Speak is Android-first, speaking-first, Mexican-first Spanish. That creates three launch-sensitive surfaces:

- voice and speech data, which can be sensitive and biometric-adjacent;
- AI providers and speech vendors, which may process learner content externally;
- curriculum, examples, slang, certificates, and marketing claims, which must remain original, licensed, reviewed, and claim-safe.

P0.7 converts the privacy/IP/legal posture from scattered notes into a launch pack that backend, Android, content, growth, support, and legal review can actually use.

## 2. Files created

Legal/privacy directory:

`legal/`

Created:

- `privacy_policy_draft.md`
- `terms_of_service_draft.md`
- `data_inventory.md`
- `retention_schedule.md`
- `consent_copy.md`
- `vendor_subprocessor_checklist.md`
- `source_license_registry_template.md`
- `content_originality_checklist.md`
- `certificate_claim_review_packet.md`

Total launch-pack artifacts:

- 9 legal/privacy files plus this index document.

## 3. Launch gates

P0.7 is not a substitute for attorney review. It is a build-and-launch control pack.

Required gates before public beta:

- Privacy policy reviewed against actual backend, Android, provider routing, analytics, and retention behavior.
- Terms reviewed for subscriptions, cancellations, acceptable use, AI limitations, content ownership, and certificate claim limits.
- Data inventory mapped to backend schemas, Android local storage, logs, analytics, crash reporting, AI providers, and support tooling.
- Retention jobs implemented and tested, especially raw audio transient-by-default behavior.
- Consent copy implemented in Android UX before microphone or cloud speech processing.
- Vendor/subprocessor checklist completed for every STT, TTS, LLM, pronunciation, analytics, crash, payment, email, hosting, storage, and support vendor.
- Source/license registry required for every curriculum input and content pack.
- Content originality checklist completed before any production lesson, slang item, audio, image, or exercise ships.
- Certificate/claim review completed before Play Store copy, landing page copy, social posts, share cards, badges, certificates, or graduation claims go public.

## 4. Privacy baseline

Baseline rule:

> Raw learner audio is transient by default. Saving, sharing, portfolio inclusion, model training, research use, or human review requires explicit scoped consent.

MVP rules:

- The app must request microphone permission only when needed and must explain why.
- The app must disclose when audio, transcripts, pronunciation signals, or tutor messages are sent to cloud providers.
- Raw audio must be deleted after processing unless the learner explicitly saves it to a portfolio or support/review workflow.
- Account deletion and export paths must include speech portfolio, transcripts, learner progress, subscription/account data, and support records where legally required.
- The product must not use learner voice data for model training without explicit opt-in.
- Children/minors are out of initial scope unless child-specific compliance is implemented.

## 5. IP and content originality baseline

Allowed:

- Study legally obtained books, competitor apps, public websites, and public curricula for broad pedagogical inspiration.
- Use public frameworks such as CEFR and ACTFL as alignment references with clear non-affiliation language.
- Create original Eternal Speak lessons, examples, audio, exercises, images, slang notes, rubrics, roleplays, and sequencing.
- License or commission content from creators, native Mexican Spanish reviewers, voice talent, and curriculum writers with written terms.

Blocked without explicit rights:

- Copying book/PDF text, vocabulary lists, slang lists, examples, tables, exercises, lesson order, audio, diagrams, UI, brand language, or proprietary sequences.
- Importing questionable-source PDFs or pirated material into production content workflows.
- Marketing Eternal Speak as affiliated with LearnCraft, La Cucaracha Sara, ACTFL, CEFR bodies, universities, or competitors without written permission.
- Claiming official CEFR/ACTFL certification unless externally accredited and legally approved.

## 6. Certificate and claim baseline

Safe default language:

- CEFR-aligned.
- ACTFL-informed.
- Internal Eternal Speak graduation pathway.
- Can-do portfolio.
- Speaking portfolio evidence.
- B1+/B2 Core Graduation target.
- Optional C-level Mastery Studio.

Unsafe unless externally accredited/legal-approved:

- Official CEFR certificate.
- ACTFL-certified level.
- University-equivalent credential.
- Guaranteed fluency.
- Guaranteed employment, school admission, immigration outcome, or exam result.
- Native-like accent guarantee.
- Accent elimination.

## 7. Cross-functional implementation notes

Android:

- Implement consent screens before microphone capture and before portfolio save/share.
- Surface clear local/offline vs cloud-processing states.
- Provide delete/export routes from account settings.

Backend:

- Enforce provider routing through backend only; Android must not store STT/TTS/LLM/provider keys.
- Implement retention jobs for raw audio, transcripts, derived pronunciation signals, logs, and exports.
- Tag every AI/speech request with retention class, consent state, provider, source lesson, and learner context scope.

Content/CMS:

- Require source/license metadata before content approval.
- Preserve original/licensed-only review state on content packs.
- Block unreviewed slang, culture, and claim-heavy materials from production release.

Growth:

- Route app-store copy, certificate share cards, influencer copy, and comparison claims through certificate/claim review.
- Avoid competitor names in public marketing unless reviewed.

Support:

- Prepare deletion/export and speech privacy support macros.
- Do not request unnecessary audio uploads from learners.
- Escalate privacy, youth/minor, copyright, and certification complaints.

## 8. Acceptance criteria

P0.7 is accepted when:

- all nine legal/privacy files exist under `legal/`;
- every artifact explicitly preserves transient-by-default raw audio;
- model training requires explicit opt-in;
- minors are out of initial scope unless child compliance exists;
- source/license registry blocks copied third-party content;
- certificate review blocks official CEFR/ACTFL claims unless externally accredited;
- consent copy includes microphone, cloud speech processing, portfolio save, human review, export/delete, and optional model-training language;
- vendor checklist covers speech, AI, analytics, crash, payments, hosting/storage, email/support, and human review vendors;
- this index links the pack back to P0.5/P0.6 AI tutor and speech validation guardrails.

## 9. Next move

P0.8/P1.1 should create the OpenAPI and backend contracts:

- `27-openapi-and-backend-contracts.md`
- `api/openapi.yaml`
- `api/error_codes.md`
- `api/auth_session_spec.md`
- `api/signed_upload_download_spec.md`
- `api/sync_protocol_spec.md`
- `api/provider_abstraction_spec.md`

The backend contracts should enforce the privacy/legal decisions here: consent state, retention class, provider routing, portfolio save/share flags, source/license status, and claim-safe certificate evidence.
