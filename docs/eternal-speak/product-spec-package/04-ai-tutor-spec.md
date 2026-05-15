# Eternal Speak AI Tutor + Speech/Pronunciation Product Spec

## 1. Purpose

Eternal Speak is a Mexican-first Spanish app where the AI tutor is the core product experience: a real-time native-style mentor that helps learners speak with confidence, understand Mexican Spanish in context, and graduate into real-world independence.

This spec defines the tutor product surface, UX flows, feedback schema, speech pipeline, pronunciation scoring constraints, privacy model, metrics, and safety rules. It intentionally does **not** create lesson content, copy copyrighted examples, or depend on direct use of any book/PDF/course material.

## 2. Product Principles

- **Speaking-first, not chatbot-first:** the tutor exists to make learners speak, listen, self-correct, and improve.
- **Mexican-first identity:** default voices, register coaching, cultural context, and roleplay flavor should feel authentically Mexican while preserving broadly transferable Spanish fundamentals.
- **Graduation honesty:** optimize for measurable Core Graduation, then optional Alumni Mastery. Do not imply quick native/C2 fluency.
- **Feedback that changes behavior:** every critique should include a small number of prioritized corrections and a retry path.
- **Scores are aids, not judges:** speech scoring should guide practice, not falsely gate progress when model confidence is low.
- **Privacy by design:** voice data is sensitive biometric-adjacent data; collect the minimum needed, explain why, and allow deletion.
- **Viral proof, not vanity:** shareable artifacts should show before/after growth, completed capstones, and graduation milestones without exposing private audio by default.

## 2.1 Real-Time Voice Product Requirement

Real-time AI voice is a non-negotiable core feature, not a potential premium-only enhancement. Eternal Speak's thesis is that learners become capable speakers through live spoken interaction, not just text chat, static drills, or delayed feedback.

Product implications:

- Conversation Coach, Roleplay Partner, Pronunciation Coach, Profe Mode, and later Examinador/Alumni modes must support live spoken interaction where the learning value depends on turn-taking.
- Cost efficiency must be handled through server-side routing, quotas, session limits, caching, and tier design; it must not downgrade the core product into a non-real-time chatbot.
- The default voice identity should be Mexican-first while avoiding stereotypes and preserving broadly transferable Spanish.
- Live sessions should optimize for short tutor turns, learner speaking time, stuck-state rescue, and post-session structured feedback.
- The app may offer near-real-time or asynchronous fallbacks during provider/network failure, but the target product experience remains real-time voice.

Provider posture:

- Current candidate default is Google/Gemini for real-time voice, tutor LLM, STT, and TTS, because one provider family may reduce operational complexity.
- Final provider choice requires measured latency, quality, Spanish/Mexican robustness, and cost evidence before launch or provider-readiness claims.
- Android still never stores provider API keys or calls providers directly; all live voice sessions are brokered by the backend.

## 3. Graduation Architecture

### 3.1 Core Graduation

Core Graduation means the learner can operate independently in common real-world Spanish situations with understandable speech, practical listening comprehension, and repair strategies when communication breaks.

The AI tutor supports Core Graduation through:

- guided speaking drills
- scenario roleplays
- pronunciation/intelligibility coaching
- post-session critique
- oral capstone simulations
- learner portfolio evidence
- rubric-based readiness checks

Core Graduation should map roughly to practical A2/B1/B2 capability depending on the program tier, but claims should be framed as real-world competence, not guaranteed CEFR certification unless externally validated.

### 3.2 Alumni Mastery

Alumni Mastery is optional after Core Graduation. It covers native-like refinement, speed, humor, slang, regional variation, emotional tone, professional register, and media fluency.

The AI tutor supports Alumni Mastery through:

- fast unscripted conversation
- advanced register switching
- slang recognition and safe-use practice
- intonation and discourse rhythm coaching
- region comparison packs
- maintenance check-ins
- professional/domain-specific practice

## 4. Tutor Modes

Each mode should use the same underlying learner profile and feedback schema but different prompting, UX, scoring emphasis, and safety boundaries.

### 4.1 Profe Mode

Structured teacher mode for direct instruction, correction, and explanations.

- Best for: new concepts, grammar repair, pronunciation breakdowns, session recap.
- Tone: warm, precise, encouraging.
- Feedback: concise explanation + one retry.
- Guardrail: avoid long lectures during speaking practice.

### 4.2 Conversation Coach

Real-time coach that keeps the learner talking and only interrupts for high-impact corrections.

- Best for: fluency building and natural flow.
- Tone: supportive, low-friction.
- Feedback: delayed by default; live hints only when learner is stuck.
- Guardrail: never turn into an unbounded chatbot; keep session objective visible.

### 4.3 Roleplay Partner

Simulates practical Mexican-first scenarios without creating fixed copyrighted lesson scripts.

- Best for: ordering food, rideshare, family greetings, workplace basics, travel, health, housing, social situations.
- Tone: character-driven but safe and respectful.
- Feedback: task success, naturalness, register, missing phrases.
- Guardrail: roleplays must be original and generated from internal scenario templates, not copied from books or competitor courses.

### 4.4 Pronunciation Coach

Focuses on intelligibility, stress, rhythm, prosody, and targeted sound contrasts.

- Best for: repeat-after-me, minimal pairs, phrase shadowing, before/after clips.
- Tone: precise and encouraging.
- Feedback: top 1-3 issues with replay and retry.
- Guardrail: do not overclaim phoneme-level certainty unless validated for the model/language/dialect/accent pair.

### 4.5 Examinador Mode

Assessment mode for oral checks, capstones, and graduation readiness.

- Best for: Core Graduation verification and periodic level checks.
- Tone: calm, neutral, standards-based.
- Feedback: rubric first, coaching second.
- Guardrail: separate assessment attempts from practice attempts; disclose when scoring is automated.

### 4.6 Compadre/Comadre Mode

Friendly Mexican-style conversation partner for confidence and cultural warmth.

- Best for: retention, daily speaking habit, low-anxiety practice.
- Tone: friendly, casual, never mocking.
- Feedback: mostly post-session.
- Guardrail: respect learner comfort; avoid stereotypes or forced slang.

### 4.7 Register Coach

Helps learners choose between formal, neutral, casual, and slangy speech.

- Best for: avoiding awkward or risky phrasing.
- Tone: practical and culturally careful.
- Feedback: “safe version,” “natural version,” “only with close friends,” “listener-only.”
- Guardrail: slang must include context/risk metadata and safe alternatives.

### 4.8 Street Mode

Optional high-context mode for recognizing casual Mexican speech, slang, contractions, humor, and fast exchanges.

- Best for: Alumni Mastery or advanced learners.
- Tone: realistic but responsible.
- Feedback: recognition before production.
- Guardrail: no slur coaching as production advice; risky terms default to listener-only understanding and de-escalation.

### 4.9 Professional Mode

Workplace, interviews, customer service, presentations, and cross-border business Spanish.

- Best for: adult learners with career goals.
- Tone: polished and pragmatic.
- Feedback: clarity, politeness, register, concision.
- Guardrail: no legal/medical/financial claims beyond language coaching.

### 4.10 Chaos Mode

Gamified fast-reaction practice with interruptions, misunderstandings, background noise, humor, or sudden scenario changes.

- Best for: viral retention and advanced resilience.
- Tone: playful, opt-in.
- Feedback: repair strategies, composure, comprehension under pressure.
- Guardrail: never use humiliating content; allow instant exit.

## 5. Core UX Flows

### 5.1 First-Run Tutor Onboarding

1. User selects goal: travel, family, work, dating/social, heritage reconnection, general fluency.
2. User selects comfort level: shy, normal, challenge me.
3. User grants microphone permission with clear explanation.
4. User records a short baseline sample.
5. System runs STT + pronunciation/intelligibility analysis.
6. Tutor returns a gentle baseline: strengths, top growth area, recommended speaking path.
7. User chooses default tutor personality and voice.
8. App creates a private “voice portfolio” entry; sharing is off by default.

### 5.2 Daily Speaking Session

1. Entry card shows objective, expected length, mode, and privacy status.
2. Tutor gives a short prompt or starts roleplay.
3. User speaks.
4. App captures audio, streams/records transcript, detects silence/stuck state.
5. Tutor responds naturally, with minimal interruption.
6. After session, feedback summary appears:
   - What went well
   - Top corrections
   - Pronunciation focus
   - Natural Mexican phrasing suggestion
   - Retry button
   - Save to portfolio toggle

### 5.3 Real-Time Rescue Flow

Triggered when the learner pauses, repeats failed attempts, or asks for help.

- Show hint ladder:
  1. icon/gesture clue
  2. first word
  3. phrase scaffold
  4. full model answer
  5. repeat-after-me
- Record whether the learner recovered independently.
- Do not punish rescue usage; use it for adaptive placement.

### 5.4 Pronunciation Drill Flow

1. Tutor plays native-style target phrase.
2. User records attempt.
3. System returns immediate intelligibility + stress/rhythm feedback.
4. User compares waveform/phrase timing and audio playback.
5. Tutor gives one focused correction.
6. User retries.
7. Session stores before/after delta, not just final score.

### 5.5 Roleplay Flow

1. User chooses mode and scenario category; app generates original scenario parameters.
2. Tutor states role, goal, and register.
3. User attempts task through conversation.
4. Tutor adapts to learner level, but preserves realistic friction.
5. System evaluates:
   - task completion
   - comprehension
   - repair strategies
   - grammar impact
   - pronunciation intelligibility
   - naturalness/register
6. User can replay in easier, same, or harder variant.

### 5.6 Post-Session Critique Flow

1. User finishes or times out.
2. App generates structured feedback.
3. UI presents feedback in layers:
   - quick win
   - one must-fix
   - pronunciation focus
   - natural alternative
   - next recommended practice
4. User can tap into transcript with aligned audio snippets.
5. User can accept corrections into SRS/practice queue.

### 5.7 Graduation Oral Board Flow

1. User unlocks oral board only after meeting practice and assessment prerequisites.
2. App explains automated + optional human review status.
3. Examinador conducts multi-part original assessment.
4. System scores with rubric and confidence.
5. Low-confidence results trigger retake or human-review recommendation.
6. Passing creates Core Graduation artifact.
7. User is invited to Alumni Mastery, not forced into endless progression.

### 5.8 Viral Sharing Flow

Default: private. User may opt into sharing:

- anonymized progress card
- graduation certificate
- before/after improvement clip
- streak of completed speaking sessions
- “I survived Chaos Mode” card

Requirements:

- explicit consent for every shared audio clip
- transcript preview before sharing
- remove location/sensitive details
- no public leaderboard ranking pronunciation by accent

## 6. Structured Feedback Schema

The tutor should produce machine-readable feedback for UI rendering, analytics, learner memory, and quality evaluation. Use JSON-compatible objects with strict validation.

```json
{
  "schema_version": "1.0",
  "session_id": "uuid",
  "learner_id": "uuid_or_pseudonymous_id",
  "language": "es-MX",
  "mode": "pronunciation_coach | roleplay_partner | conversation_coach | profe | examinador | register_coach | street_mode | professional_mode | chaos_mode",
  "session_type": "practice | assessment | capstone | onboarding_baseline",
  "timestamp_utc": "2026-05-05T00:00:00Z",
  "privacy": {
    "audio_retention": "none | transient | user_saved | research_opt_in",
    "shareable": false,
    "human_review": false
  },
  "input_summary": {
    "duration_seconds": 0,
    "turn_count": 0,
    "asr_confidence_avg": 0.0,
    "noise_level": "low | medium | high | unknown",
    "detected_level": "novice | beginner | intermediate | advanced | unknown"
  },
  "scores": {
    "overall": { "value": 0, "confidence": 0.0, "scale": "0-100" },
    "task_completion": { "value": 0, "confidence": 0.0 },
    "intelligibility": { "value": 0, "confidence": 0.0 },
    "pronunciation": { "value": 0, "confidence": 0.0 },
    "stress_rhythm": { "value": 0, "confidence": 0.0 },
    "intonation": { "value": 0, "confidence": 0.0 },
    "fluency_flow": { "value": 0, "confidence": 0.0 },
    "grammar_impact": { "value": 0, "confidence": 0.0 },
    "vocabulary_range": { "value": 0, "confidence": 0.0 },
    "listening_comprehension": { "value": 0, "confidence": 0.0 },
    "register_naturalness": { "value": 0, "confidence": 0.0 }
  },
  "highlights": [
    {
      "type": "strength | correction | pronunciation_focus | register_note | cultural_note | safety_note",
      "title": "Short label",
      "message": "Learner-facing feedback",
      "priority": 1,
      "evidence": {
        "transcript_span": "optional text span",
        "audio_start_ms": 0,
        "audio_end_ms": 0
      },
      "retry_prompt": "Optional next attempt prompt"
    }
  ],
  "pronunciation_findings": [
    {
      "unit": "phoneme | syllable | word | phrase | prosody",
      "target": "string",
      "observed": "string_or_description",
      "issue_type": "vowel | consonant | stress | rhythm | intonation | linking | reduction | unclear",
      "severity": "low | medium | high",
      "confidence": 0.0,
      "learner_message": "What to change",
      "coach_action": "listen_compare | mouth_position | slow_repeat | shadow | minimal_pair | phrase_retry"
    }
  ],
  "register_slang_notes": [
    {
      "expression": "string",
      "region": "Mexico | region-specific | broad LatAm | unknown",
      "formality": "formal | neutral | casual | slang | vulgar | unknown",
      "risk_level": "safe | context-dependent | listener-only | avoid",
      "who_can_say_it": "guidance",
      "safe_alternative": "string",
      "learner_guidance": "string"
    }
  ],
  "next_actions": [
    {
      "action_type": "retry | drill | roleplay_variant | review | graduate_check | alumni_mastery",
      "label": "Button text",
      "reason": "Why this helps",
      "estimated_minutes": 0
    }
  ],
  "graduation_signal": {
    "core_graduation_readiness": "not_ready | emerging | likely_ready | ready | unknown",
    "evidence": ["string"],
    "blocking_issues": ["string"]
  }
}
```

## 7. STT/TTS/LLM Orchestration

### 7.1 High-Level Pipeline

1. **Client capture:** mobile app records audio with device metadata, permission state, and session ID.
2. **Voice activity detection:** detect speech/silence, trim dead air, segment turns.
3. **Streaming STT:** produce partial transcript for responsive UX.
4. **Final STT pass:** generate final transcript with confidence, timestamps, and alternatives.
5. **Pronunciation/intelligibility analysis:** compare target and learner audio when target exists; otherwise estimate intelligibility and prosody trends.
6. **Conversation state update:** store transcript, scenario state, learner memory deltas, and rubric signals.
7. **LLM tutor response:** generate next tutor turn or post-session critique using structured mode prompt and safety policy.
8. **TTS rendering:** synthesize Mexican Spanish voice, optionally with speed/register variants.
9. **Feedback renderer:** validate JSON feedback, show UI cards, store analytics events.
10. **Retention policy:** delete transient audio or persist only with explicit user setting.

### 7.2 Real-Time Session Orchestration

- Use low-latency streaming STT for turn-taking.
- Run lightweight stuck-state detection locally when possible.
- LLM should receive:
  - mode
  - objective
  - recent turns
  - learner level
  - transcript confidence
  - safety/register policy
  - allowed correction budget
- Tutor response should be short enough to keep user speaking.
- Pronunciation scoring can run asynchronously and update after the turn.
- If STT confidence is low, the tutor should ask for repetition or offer a listening/retry interaction rather than infer too much.

### 7.3 Post-Session Orchestration

- Run final transcript normalization.
- Align transcript with audio timestamps.
- Aggregate recurring errors.
- Generate structured feedback JSON.
- Validate schema and redact sensitive details before persistence.
- Create recommended next action.
- Update learner model: strengths, recurring issues, preferred mode, confidence trend, graduation evidence.

### 7.4 Model Roles

- **STT model:** transcription, word timestamps, confidence, alternatives; tuned/evaluated for English-accented Spanish and Mexican Spanish.
- **Pronunciation model:** intelligibility, stress, rhythm, phrase timing; phoneme-level only when validated.
- **LLM tutor:** dialogue, explanation, correction prioritization, roleplay state, rubric narrative.
- **TTS model:** Mexican Spanish target audio, adjustable speed, neutral/casual/professional style.
- **Safety classifier/rules:** slang risk, self-harm/abuse, harassment, sexual content, minors, medical/legal limits, privacy redaction.
- **Analytics evaluator:** anonymized aggregate quality and model-performance trends.

### 7.5 Fallbacks

- If streaming STT fails: switch to push-to-talk recording and final STT.
- If pronunciation scoring fails: provide transcript-based fluency feedback and invite retry.
- If TTS fails: show text response and allow system voice fallback.
- If LLM confidence/safety fails: use deterministic safe response templates.
- If network unavailable: allow offline recording queue and basic on-device drills where supported.

## 8. Pronunciation Scoring Limits and Claims

### 8.1 What MVP Can Credibly Score

- phrase-level intelligibility
- word stress for known targets
- rhythm/timing compared with target phrase
- speaking rate and pause patterns
- likely misheard words from STT alternatives
- before/after improvement trend
- learner consistency across attempts

### 8.2 What Requires Validation Before Product Claims

- exact phoneme diagnosis
- accent origin detection
- native-likeness score
- intonation emotion classification
- dialect-specific pronunciation scoring
- fair scoring across microphones, background noise, ages, speech conditions, and heritage accents

### 8.3 Scoring Policy

- Always attach confidence to speech scores.
- Do not block graduation solely on low-confidence automated pronunciation results.
- Use human review or retake path for high-stakes assessment edge cases.
- Prefer “intelligibility” and “clarity” language over “accent reduction.”
- Avoid shaming accents; the goal is being understood and choosing natural patterns.
- Show top 1-3 actionable corrections, not a wall of phonetic criticism.
- Use progress deltas, not only absolute score.

### 8.4 Fairness Tests

Before relying on scoring for graduation, test across:

- beginner through advanced learners
- English-dominant and heritage Spanish speakers
- different microphone qualities
- noisy environments
- adult voices with varied pitch ranges
- speech rates and anxiety pauses
- Mexican native reference voices from multiple regions

## 9. Learner Memory and Personalization

The tutor should maintain a compact learner model:

- goal and motivation
- preferred tutor mode and correction style
- confidence/anxiety setting
- recurring pronunciation patterns
- recurring grammar/vocabulary issues
- register/slang risk profile
- completed roleplay categories
- graduation evidence
- saved portfolio items
- privacy settings

Personalization rules:

- Use memory to reduce repetition and increase relevance.
- Never expose sensitive learner details in roleplay unless user intentionally provided them for that session.
- Allow learner to view, edit, reset, and delete memory.
- Separate product personalization from model training consent.

## 10. Privacy and Data Governance

### 10.1 Sensitive Data Classes

- raw audio recordings
- transcripts
- pronunciation scores
- learner profile/memory
- location-like scenario details
- demographic or heritage information if provided
- shared portfolio artifacts

### 10.2 Defaults

- Microphone permission requested only when needed.
- Audio is transient by default unless user saves it.
- Transcripts stored for learning history with clear retention setting.
- Research/model-improvement use is opt-in, separate from product use.
- Human review is opt-in unless clearly required for a paid assessment product.
- Sharing is off by default.

### 10.3 Controls

- Delete single session.
- Delete all audio.
- Delete all transcripts.
- Reset learner memory.
- Export progress data.
- Toggle human review consent.
- Toggle model-improvement consent.
- Review before sharing audio/transcript.

### 10.4 Security

- Encrypt audio/transcripts in transit and at rest.
- Use short-lived signed URLs for audio access.
- Restrict internal access by role.
- Maintain audit logs for human review access.
- Redact sensitive data before analytics aggregation.
- Define retention windows by data type.

## 11. Metrics

### 11.1 North Star

Weekly active learners who complete a meaningful speaking session, receive actionable feedback, and make measurable progress toward Core Graduation.

### 11.2 Activation Metrics

- onboarding baseline completion rate
- microphone permission grant rate
- first speaking session completion rate
- first feedback viewed rate
- first retry after feedback rate
- tutor mode selected

### 11.3 Engagement Metrics

- weekly speaking sessions per active learner
- average speaking minutes per week
- roleplay completion rate
- pronunciation retry rate
- post-session feedback expansion rate
- saved portfolio entries
- mode retention by learner level

### 11.4 Learning Metrics

- intelligibility trend
- retry improvement delta
- recurring issue reduction
- task completion rubric trend
- listening comprehension trend
- repair-strategy usage
- Core Graduation readiness movement
- oral board pass/retake/human-review rates

### 11.5 Quality Metrics

- STT word error rate on internal eval sets
- STT confidence calibration
- pronunciation score stability across retries and devices
- feedback helpfulness rating
- correction acceptance rate
- unsafe/inaccurate feedback reports
- tutor overtalk ratio
- latency per pipeline stage

### 11.6 Viral Metrics

- graduation artifact share rate
- before/after share opt-in rate
- invite conversion from shared artifact
- Chaos Mode share rate
- alumni reactivation after graduation

### 11.7 Business Metrics

- free-to-paid conversion after first meaningful feedback
- subscription retention by speaking minutes
- graduation completion rate
- alumni upsell rate
- cost per completed speaking session
- gross margin per active speaking learner

## 12. Safety and Trust

### 12.1 Language and Cultural Safety

- Do not stereotype Mexico or treat Mexican Spanish as monolithic.
- Label regional variation and uncertainty.
- Teach slang with risk levels and safe alternatives.
- Prioritize respectful, practical communication.
- Avoid encouraging learners to use vulgar or identity-targeted terms.

### 12.2 Learner Emotional Safety

- No shaming accents, mistakes, or slow speech.
- Use confidence-building corrections.
- Provide shy mode with delayed feedback and lower interruption.
- Allow skip, pause, and exit from any voice interaction.
- Avoid public ranking by accent or pronunciation score.

### 12.3 Content Safety

- Roleplays should avoid sexual exploitation, harassment, hate, self-harm coaching, illegal activity facilitation, and unsafe medical/legal advice.
- Professional/health/legal scenarios should be language practice, not expert guidance.
- If user introduces crisis content, follow platform safety policy and move away from language correction into supportive safe handling.

### 12.4 AI Honesty

- Disclose when feedback is AI-generated.
- Disclose when speech scoring is approximate.
- Provide retake/human review routes for high-stakes outcomes.
- Do not claim official CEFR/ACTFL certification unless independently validated.
- Do not claim native-equivalent fluency as guaranteed.

### 12.5 IP and Source Safety

- Do not copy textbook, course, PDF, app, video, song, or book content into prompts or outputs.
- Do not reproduce proprietary lesson sequences, vocabulary lists, examples, exercises, or scripts.
- Use original scenario templates and internally authored content.
- If a creator/book/course is central to the brand, pursue licensing or partnership.
- Keep source/license metadata for all production content.

## 13. MVP Scope

### Must Have

- Tutor onboarding baseline
- Conversation Coach, Roleplay Partner, Pronunciation Coach, Profe Mode
- real-time AI voice conversation for the core tutor modes, with streaming/near-real-time STT fallback when live voice degrades
- post-session structured feedback
- phrase-level pronunciation/intelligibility feedback
- TTS target audio in Mexican Spanish voice as one component of the live voice stack, not a replacement for real-time turn-taking
- learner memory basics
- privacy controls for audio/transcript deletion
- Core Graduation readiness signals
- safety/register rules for slang

### Should Have

- Examinador Mode for beta oral boards
- before/after portfolio
- shareable progress/graduation cards
- stuck-state rescue ladder
- pronunciation retry deltas
- latency/cost dashboard
- human-review workflow for low-confidence assessments

### Could Have

- Chaos Mode
- Street Mode
- professional/domain packs
- on-device VAD/offline queue
- region comparison voices
- advanced intonation visualization

### Not MVP

- native-likeness scoring claims
- fully automated official certification
- unrestricted chatbot mode
- copied third-party lesson/book content
- public accent leaderboards

## 14. Implementation Notes

- Use mode-specific system prompts with strict output schema for feedback.
- Keep LLM correction budget configurable by mode and learner confidence setting.
- Store raw audio separately from structured learning records.
- Build an internal eval set for STT/pronunciation using consented original recordings.
- Treat pronunciation models as replaceable providers behind an interface.
- Design UI so low-confidence model outputs degrade gracefully.
- Separate content generation tools from production content approval.
- Require human/native reviewer sign-off for slang/register catalogs and assessment rubrics.

## 15. Open Decisions

- Which STT provider/model meets latency, cost, and Spanish/Mexican robustness requirements?
- Which TTS voices best represent Mexican Spanish without stereotyping?
- What is the initial Core Graduation level target for v1: travel A2, practical B1, or broader B1/B2 pathway?
- Will oral boards be fully automated at launch, human-reviewed, or hybrid?
- What retention window should default transcripts use?
- Which pronunciation dimensions are validated enough for graduation evidence?
- How much learner memory should be stored locally vs server-side?
