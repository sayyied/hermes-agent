# Eternal Speak — Risks, Resources, Timeline, and Testing Plan

## 1. Major Risks and Mitigations

### Risk: Overbuilding Before Product-Market Fit

Problem:

- The vision includes full AI tutor, graduation, social, offline, regional dialects, capstones, certificates, and future languages.

Mitigation:

- MVP focuses on A1 Latin American Spanish, daily lesson loop, basic AI tutor, voice practice, progress map, and subscription signal.
- Use roadmap gates before expanding.

### Risk: Graduation Promise Feels Fake

Problem:

- Certificates can feel like empty badges if not backed by assessments.

Mitigation:

- Use transparent CEFR/ACTFL-aligned can-do statements.
- Require capstone assessments.
- Build fluency portfolios.
- Offer optional human review later.
- Avoid official certification claims unless accredited.

### Risk: Speech Assessment Errors

Problem:

- ASR can mishear learner speech, penalize accents, or give false confidence.

Mitigation:

- Use confidence thresholds.
- Score intelligibility, not accent erasure.
- Provide fallback UX.
- Test across devices, microphones, noise, and learner accents.
- Do not block progression solely on a flaky ASR result.

### Risk: AI Tutor Hallucination or Bad Pedagogy

Problem:

- LLMs can produce incorrect grammar explanations or inappropriate roleplay.

Mitigation:

- Backend prompt/version control.
- Structured outputs.
- Pedagogical validator.
- Human-reviewed golden eval suite.
- Restrict tutor to lesson context for early levels.
- Use retrieval from approved curriculum.

### Risk: IP/Licensing Problems

Problem:

- User wants inspiration from LearnCraft PDFs/materials and competitors.

Mitigation:

- Use them only as references if legally obtained.
- Create original explanations, exercises, audio, UI, and sequencing.
- Keep source/license log.
- Legal review before launch.

### Risk: AI Costs Break Margins

Problem:

- STT, TTS, LLM, and pronunciation scoring can be expensive.

Mitigation:

- Quotas by tier.
- Caching.
- Pre-generated content.
- Model routing.
- Noisy/silent audio pre-checks.
- Cost dashboards.
- Premium gating for expensive features.

### Risk: Curriculum Quality Does Not Match Brand Promise

Problem:

- AI-generated content can be shallow, unnatural, or regionally inconsistent.

Mitigation:

- Hire/contract Spanish curriculum designer and native reviewers.
- Build content QA workflow.
- Tag region/register.
- Test lessons with real learners.

### Risk: Offline Mode Scope Creep

Problem:

- Full offline AI is hard.

Mitigation:

- v1 offline means downloaded lessons/audio/review/progress queue.
- Clearly label features that need network.

## 2. Timeline Estimates

Prototype:

- 6–10 weeks.
- Goal: prove lesson + speaking + feedback loop.

MVP v1.0:

- 4–6 months with a focused small team.
- Goal: polished Android launch with A1 path and subscription signal.

Commercial v1.1/v1.2:

- Additional 5–7 months.
- Goal: A2/B1 expansion, certificate beta, portfolio, stronger tutor memory.

Full robust graduation system:

- 12–24 months.
- Goal: credible B1/B2 graduation cohorts and advanced regional content.

Native-like mastery C1/C2:

- Multi-year content and assessment investment.
- Treat as long-term vision, not MVP claim.

## 3. Resource Needs

Minimum serious MVP team:

- Product lead/founder.
- Android engineer.
- Backend engineer.
- Curriculum designer / Spanish pedagogy lead.
- Native Latin American Spanish reviewer(s).
- UX/UI designer.
- QA tester.
- Part-time data/analytics support.
- Part-time legal/privacy review.

Strong v1 team:

- 2 Android engineers.
- 1 backend/platform engineer.
- 1 AI/speech engineer.
- 1 product designer.
- 1 curriculum lead.
- 2–4 part-time native reviewers across regions.
- 1 QA automation/manual tester.
- 1 growth/content marketer.

## 4. Testing Plan

### Curriculum Testing

Validate:

- CEFR/ACTFL alignment.
- Grammar progression.
- Vocabulary frequency and utility.
- Lesson clarity.
- Cultural accuracy.
- Regional tags.
- Assessment fairness.

Methods:

- Expert review.
- Learner comprehension interviews.
- Pre/post assessments.
- Lesson completion analytics.
- Error reports.

### Speech Testing

Test across:

- Learner native accents.
- Android devices and microphones.
- Quiet rooms, cars, cafes, outdoors.
- Slow, normal, and anxious speech.
- Regional target dialects.
- Children/teens only if product allows minors.

Metrics:

- STT word error rate by scenario.
- Pronunciation false positive rate.
- Pronunciation false negative rate.
- Retry rate.
- User frustration rate.
- Feedback helpfulness rating.
- Latency.

### AI Tutor Testing

Golden eval categories:

- Grammar correction accuracy.
- Level appropriateness.
- Cultural accuracy.
- Register appropriateness.
- Safety boundaries.
- No hallucinated rules.
- Encouraging tone.
- Structured JSON validity.
- Latency.
- Cost.

Methods:

- Automated prompt eval suite.
- Human educator review.
- Red-team roleplays.
- Regression tests for common mistakes.
- A/B tests on correction style.

### Android App Testing

Unit tests:

- ViewModels.
- Repositories.
- SRS scheduler.
- Sync conflict logic.
- Content parsing.
- Cache keys.
- Scoring normalization.

Integration tests:

- Room migrations.
- WorkManager jobs.
- Offline/online sync.
- Billing entitlement refresh.
- Media playback.
- Audio recording pipeline.

UI tests:

- Onboarding.
- Lesson completion.
- Recording and retry.
- Tutor conversation.
- Offline mode.
- Paywall.
- Certificate display.

Device matrix:

- Low-end Android phones.
- Mid-range popular Android phones.
- Tablets if supported.
- Android versions based on target minSdk.
- Different microphone quality.

### Accessibility Testing

Validate:

- TalkBack labels.
- Font scaling.
- High contrast.
- Captions/transcripts.
- Large tap targets.
- Reduced motion.
- Colorblind-safe progress visuals.

### Monetization Testing

Validate:

- Google Play Billing edge cases.
- Trial conversion.
- Grace period.
- Restore purchases.
- Subscription cancellation state.
- Refund handling.
- Entitlement sync offline/online.

### Privacy/Security Testing

Validate:

- Mic consent.
- Raw audio retention/deletion.
- Account deletion.
- Data export.
- Secure auth token storage.
- No transcripts/audio in crash logs.
- Vendor data processing terms.
- GDPR/CCPA flows.

## 5. A/B Test Backlog

- Onboarding length.
- First speaking exercise timing.
- Tutor personality.
- Correction strictness.
- Paywall timing.
- Free AI quota.
- Lesson length.
- Streak loss framing.
- Graduation map visualization.
- Pronunciation feedback UI.
- Push notification copy.
- Regional content surfacing.

## 6. Launch Readiness Checklist

Product:

- First-session speaking win works.
- Graduation map is understandable.
- A1 lessons complete and reviewed.
- Real-world missions feel useful.
- Paywall does not interrupt too early.

Technical:

- Crash-free target met.
- Offline downloaded lessons verified.
- Sync reliable.
- Billing verified.
- AI rate limits in place.
- Monitoring dashboards live.

AI/Speech:

- Tutor eval suite passing.
- Pronunciation feedback calibrated.
- Low-confidence fallback implemented.
- Latency acceptable.
- Cost tracking live.

Legal/Privacy:

- Privacy policy complete.
- Terms complete.
- Voice consent clear.
- Source/license log complete.
- Certificate wording reviewed.

Growth:

- Play Store assets ready.
- Landing page ready.
- Email capture ready.
- Creator launch list ready.
- Beta feedback channel ready.
