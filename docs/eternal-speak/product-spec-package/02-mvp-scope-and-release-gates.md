# 02 — MVP Scope and Release Gates

## MVP Objective

Prove that learners want and trust a Mexican-first AI Spanish academy where the first-session win is speaking, the core loop is feedback, and the long-term promise is graduation.

## MVP Must-Haves

Product:

- Android app foundation.
- Mexican-first brand/onboarding.
- Goal selection and diagnostic.
- Structured Academy shell.
- Graduation map preview.
- Today screen with daily plan.
- AI Tutor live speech interface: real-time backend-brokered voice is core MVP behavior, not a text-chat/TTS substitute.
- Voice recording, playback, and feedback.
- Roleplay mission engine.
- Review queue.
- Progress dashboard.
- Basic portfolio/milestone recordings.
- Subscription/paywall foundation.
- Privacy/voice consent.

Content:

- Content architecture and sample lesson shells only.
- Original content policy.
- Human review workflow.
- Mexican-first style guide.
- Slang/register safety taxonomy.

AI:

- Profe mode.
- Coach mode.
- Roleplay Partner.
- Examinador basics.
- Structured feedback schema.
- Real-time backend-brokered voice for core tutor modes, with near-real-time/asynchronous fallback only for degradation — not as the target experience.
- STT/TTS/LLM provider abstraction.
- Tutor memory summary.
- AI safety and grammar QA.

Technical:

- Kotlin + Jetpack Compose.
- Room local storage.
- WorkManager sync.
- Media3 playback.
- AudioRecord or suitable recording layer.
- Backend tutor orchestration.
- Analytics/events.
- Cost tracking.

## Should-Haves

- Native audio comparison.
- Waveform/energy visual.
- Before/after voice sample.
- Streaks and XP tied to meaningful speaking.
- Mexico city map prototype.
- Shareable milestone card.
- Offline downloaded lessons/review.
- Register labels.

## Could-Haves

- Chaos Mode prototype.
- Street Mode preview.
- Advanced alumni teaser.
- Friend challenge.
- Human review waitlist.
- Castilian teaser.

## Won't-Haves for MVP

- Full lesson library.
- Full A1–B2 course content.
- Native-like fluency guarantee.
- C2 endpoint claim.
- Human tutor marketplace.
- Unmoderated social feed.
- Direct copied book/course content.

## Release Gates

### Prototype Gate

- Onboarding works.
- User can record voice.
- Tutor returns structured feedback.
- One roleplay works end-to-end.
- Content schema can render sample shell.

### Alpha Gate

- Daily loop works: learn → speak → feedback → retry → review.
- AI feedback passes internal grammar/safety review.
- Voice privacy controls present.
- Analytics capture key events.
- No direct copied content present.

### Private Beta Gate

- 50–200 learners complete sessions.
- D1 retention signal exists.
- Speech failure fallback works.
- AI cost per session tracked.
- Users understand graduation map.
- Content review workflow operational.

### Public MVP Gate

- Crash-free target met.
- Payment flow stable if monetized.
- Feedback quality acceptable.
- Privacy policy/terms ready.
- Support/feedback channel ready.
- Product can honestly claim Mexican-first AI Spanish academy with graduation pathway.
