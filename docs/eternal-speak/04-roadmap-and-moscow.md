# Eternal Speak — Roadmap and MoSCoW Prioritization

## 1. Roadmap Philosophy

Build the smallest product that proves the core thesis:

> Learners will trust and pay for a structured, speaking-first Spanish academy with an AI tutor and a real graduation pathway.

Do not attempt full native-like mastery in v1. Launch with a polished A1/A2 wedge and a visible graduation map that shows the complete journey.

## 2. Version Roadmap

### Prototype — 6 to 10 Weeks

Goal:

- Validate the core loop: learn, speak, receive feedback, progress toward graduation.

Build:

- Android Compose prototype.
- Onboarding and diagnostic stub.
- 5–10 A1 lessons.
- Audio playback and recording.
- Basic AI text tutor.
- Cloud STT proof-of-concept.
- Basic pronunciation scoring proof-of-concept.
- Progress map mock.
- Internal CMS/content JSON pipeline.

Exit criteria:

- Users can complete a lesson and speak within first session.
- Tutor feedback feels helpful.
- Content pipeline can ship lesson updates without app rebuilds.

### v1.0 MVP — 4 to 6 Months with Small Team

Goal:

- Launch a polished Android app that proves activation, retention, and willingness to pay.

Scope:

- Mexican-first Latin American Spanish A1 core.
- Placement diagnostic.
- Daily lesson loop.
- Structured Academy map.
- AI tutor limited sessions.
- Speaking practice and basic pronunciation feedback.
- 20–40 high-quality lessons.
- 10–15 real-world missions.
- A1 milestone assessment.
- Progress dashboard.
- Freemium/paywall/subscription foundation.
- Offline access for downloaded lessons/audio.
- Analytics, crash reporting, remote config.
- Privacy controls for voice.

Exit criteria:

- D1/D7 retention above benchmark.
- Majority of active learners complete first speaking exercise.
- Users understand graduation promise.
- Paid conversion signal exists.
- Crash-free session target met.

### v1.1 Core Academy — 2 to 3 Months After v1.0

Goal:

- Make the academy credible beyond early novelty.

Scope:

- A2 curriculum expansion.
- Better review/SRS.
- Improved pronunciation feedback UI.
- Tutor memory summaries.
- Weakness-based recommendations.
- More missions: travel, shopping, lodging, pharmacy, social basics.
- Voice playback comparison.
- Certificate beta for A1.
- Push notification lifecycle.
- Experimentation framework.

Exit criteria:

- Users reach and pass A1 milestone.
- D30 retention improves.
- Pronunciation retry loop is used without frustration spike.
- AI cost per active paid user stays within margin target.

### v1.2 Graduation Beta — 3 to 4 Months After v1.1

Goal:

- Turn graduation into a concrete product event.

Scope:

- B1 foundations.
- Capstone assessment engine.
- Fluency portfolio.
- Shareable certificates with verification page.
- Regional starter packs: Mexico and Colombia.
- Roleplay expansion.
- Listening lab with speed controls.
- Alumni mode preview.
- Optional human review pilot for capstones.

Exit criteria:

- First users complete A1/A2 capstones.
- Shareable portfolio drives organic installs.
- Certificate feels credible and not gimmicky.

### v2.0 Spanish Independence — 9 to 12+ Months

Goal:

- Deliver a complete A1–B1/B2 pathway for motivated learners.

Scope:

- Full B1 curriculum.
- B2 modules for professional/travel/social independence.
- Regional packs: Mexico, Colombia, Caribbean, Argentina.
- Advanced speech/intonation feedback.
- Group conversation simulation.
- Alumni mode full release.
- More robust CMS and educator review workflow.
- iOS planning if Android traction supports it.

Exit criteria:

- First meaningful graduate cohorts.
- B1/B2 capstones produce credible real-world performance.
- Retention and revenue support continued content expansion.

### v3.0 Platform Expansion

Scope:

- Castilian track.
- Professional Spanish tracks.
- School/business plans.
- iOS app.
- Web companion.
- Additional languages using content-pack architecture.
- Optional human tutor marketplace or live conversation clubs.

## 3. MoSCoW Prioritization

### Must Have for v1.0

Product:

- Clear graduation map and promise.
- Spanish-first learning path for English-speaking learners.
- Mexican Spanish flagship with Latin American transferability.
- Onboarding and diagnostic.
- Daily lesson loop.
- A1 structured curriculum.
- Speaking from first session.
- Basic AI tutor.
- Basic pronunciation feedback.
- Progress dashboard.
- Real-world missions.
- Subscription/paywall.
- Privacy consent for microphone/audio.
- Analytics and crash reporting.

Android/technical:

- Kotlin + Jetpack Compose app.
- Room local data.
- WorkManager sync.
- Media3 playback.
- Audio recording.
- Backend API for content/progress/tutor.
- Provider abstraction for STT/TTS/LLM/pronunciation.
- Offline downloaded lessons/audio.
- Secure token storage.
- Remote config.

Curriculum:

- 20–40 original A1 lessons.
- Pronunciation bootcamp.
- Food, greetings, directions, transportation, numbers, family, likes/needs.
- Ser/estar/tener/ir/querer basics.
- Capstone and A1 certificate beta.
- Human educator review.

### Should Have for v1.0 or v1.1

- A2 starter units.
- Spaced repetition engine.
- Weakness tracking.
- Tutor memory summaries.
- Voice comparison playback.
- Word-level pronunciation feedback.
- Push notifications.
- Streaks and XP.
- Daily quests.
- Better placement test.
- Mexico regional depth pack / CDMX starter city map.
- Basic shareable progress card.
- Offline review queue.
- In-app content bug reporting.

### Could Have

- Leaderboards.
- Avatars/themes.
- Virtual city travel map.
- Friend challenges.
- Alumni community preview.
- Human capstone review add-on.
- Castilian teaser lessons.
- News/song/film interactive content.
- Computer vision for context/gesture.
- Web companion.
- Advanced waveform visualizations.
- Parent/student reports.

### Won't Have in Initial MVP

- Full A1–C2 curriculum.
- Guaranteed native-like fluency claims.
- Full offline AI tutor.
- Unmoderated social recording feed.
- Multi-language platform launch.
- Human tutor marketplace.
- Enterprise admin dashboard.
- Official CEFR certification claims without legal/accreditation review.
- Proprietary competitor content copied into app.

## 4. Quality Gates by Release

Prototype gate:

- End-to-end lesson works.
- Recording and playback stable.
- AI feedback is understandable.
- First speaking win achieved.

v1.0 gate:

- Crash-free sessions at 99%+ target.
- Low-end Android performance acceptable.
- All A1 lessons educator-reviewed.
- Voice consent and deletion path implemented.
- Payment edge cases tested.
- Offline lesson mode works.
- No copied/licensed content issues.

v1.1 gate:

- SRS and progress accuracy validated.
- Tutor feedback quality eval suite exists.
- Pronunciation false positives/negatives measured.
- Push notification experiments comply with respectful UX.

v1.2 gate:

- Capstone rubrics validated.
- Certificate wording legally reviewed.
- Portfolio privacy controls tested.
- Share flows tested.

v2.0 gate:

- First graduate cohorts reviewed qualitatively.
- Learning gains measured by pre/post assessment.
- Regional content reviewed by native speakers from target regions.
