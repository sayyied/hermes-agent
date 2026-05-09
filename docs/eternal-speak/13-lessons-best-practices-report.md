# 13 — Eternal Speak Lesson Best Practices, Source Comparison, and A1 Shell Sprint

Status: Research synthesis / lesson shell planning  
Audience: product, curriculum, Android, speech AI, review operations  
Scope: Mexican-first Spanish, Android-first MVP, original lesson shells only  
IP policy: no copied text, examples, exercises, worksheets, vocabulary lists, audio, or sequencing from third-party books, LearnCraft Spanish, or competitors.

## 1. Executive answer

Yes: arXiv is useful here, especially for recent AI-tutor, LLM, multimodal pronunciation-assessment, and embodied-agent work. But the strongest lesson-design foundation should not rely on arXiv alone. For Eternal Speak, the best evidence mix is:

1. Second-language acquisition and instructed SLA: spaced retrieval, input flood with focus on form, pushed output, interaction, corrective feedback, task repetition with variation, and metalinguistic awareness.
2. Task-Based Language Teaching and task-based pronunciation research: lessons should culminate in real communicative tasks, not isolated drills.
3. Mobile-assisted pronunciation learning research: mobile pronunciation tools can help, especially as supplements, but effects are mixed and depend on feedback quality, target feature, and learner context.
4. AI/LLM tutor research, including arXiv: LLMs and multimodal models can personalize practice, simulate conversation, generate feedback, and support assessment, but need guardrails, reliability checks, human-reviewed content, and non-hallucinated feedback constraints.
5. Competitive/content inspiration: LearnCraft’s public positioning suggests a grammar-first, sentence-building, spoken-practice emphasis; the two cached books suggest real-life Mexican Spanish, slang/register education, planner-style routines, and practical topic categories. Eternal Speak should use these as market signals only, then author original content.

Practical conclusion: Eternal Speak lessons should use a repeatable loop:

- Notice: short, comprehensible Mexican Spanish input with one target form or sound.
- Understand: concise plain-English explanation when useful, especially for grammar contrasts.
- Shadow: listen-repeat with rhythm/stress focus.
- Produce: constrained output first, then freer output.
- Interact: AI roleplay with repair prompts and follow-up questions.
- Reflect: immediate feedback on pronunciation, grammar, vocabulary, register, and confidence.
- Retrieve: spaced review and later task repetition with variation.
- Demonstrate: oral checkpoint and portfolio artifacts toward graduation.

## 2. Research base used

### 2.1 arXiv and recent AI-tutor sources

- arXiv: “LLMs Can be Good Tutors in Foreign Language Education” (2025). Signal: LLMs can act as data enhancers, task predictors, and agents for personalized foreign-language education, but need reliability, bias, privacy, and pedagogical alignment controls.
- arXiv: “Exploring the Potential of Large Multimodal Models as Effective Alternatives for Pronunciation Assessment” (2025). Signal: multimodal models can generate pronunciation feedback and score at multiple granularities, but phoneme-level feedback remains weaker than higher-level utterance feedback; combining traditional speech scoring with LMM feedback is safer.
- arXiv: “Comuniqa: Exploring Large Language Models for Improving English Speaking Skills” (2024). Signal: AI speaking systems can provide scalable, non-judgmental, quick feedback; human empathy and trust are still differentiators to emulate through UX and tone.
- arXiv: “ELLMA-T: an Embodied LLM-agent for Supporting English Language Learning in Social VR” (2024). Signal: task-oriented roleplay, student-centered adaptation, and emotional support increase perceived usefulness.

How this changes Eternal Speak:

- Do not make the LLM the source of truth for curriculum. Use reviewed lesson shells, rubrics, and prompt constraints.
- Use hybrid scoring: ASR/alignment/on-device heuristics for timing and intelligibility, plus LLM/LMM for coaching language, summaries, and scenario adaptation.
- Treat phoneme-level feedback as helpful but uncertain; surface it as “try this” coaching, not definitive medical-style diagnosis.
- Make the AI mentor feel emotionally safe: encouraging, specific, never shaming, and always offering a retry path.

### 2.2 SLA / pedagogy sources

Research-backed techniques identified from SLA and cognitive psychology sources:

- Spaced retrieval practice for durable vocabulary, grammar, and pronunciation memory.
- Input flood plus focus on form: repeat a target structure in meaningful input, then guide the learner to notice it.
- Pushed output: require learners to produce language, not just recognize correct answers.
- Interaction and corrective feedback: use clarification requests, recasts, prompts, and learner repair.
- Task repetition with variation: repeat a scenario under new constraints to build fluency without boredom.
- Lexical chunks/formulaic sequences: teach high-frequency chunks for natural flow, but with original content.
- Aural structured input: force learners to interpret meaning from audio, not read first.
- Metalinguistic awareness: concise grammar explanations help adults when tied to use.

### 2.3 Task-based pronunciation research

Task-based pronunciation teaching suggests pronunciation improves when attention to sounds, stress, rhythm, and intonation is embedded inside meaningful tasks. Eternal Speak should therefore avoid standalone sound drills as the whole lesson. Each pronunciation target should connect to a real speaking task:

- greeting with natural stress;
- confirming names/numbers clearly;
- ordering food with polite intonation;
- repairing misunderstanding;
- telling a short story with rhythm and pauses.

### 2.4 Mobile-assisted pronunciation research

Mobile-assisted pronunciation training shows promise but mixed outcomes. The strongest product implications:

- Make pronunciation tools supplementary to communicative speaking, not the entire pedagogy.
- Measure intelligibility, comprehensibility, stress, rhythm, and confidence; do not over-focus on native-like accent.
- Provide perception and production practice: hear the contrast, then say it.
- Track repeated attempts and improvement over time.
- Test across microphones, noise levels, Android devices, learner accents, and Spanish dialect voices.

## 3. IP-safe comparison: books, LearnCraft, and Eternal Speak adaptation

### 3.1 Cached book signals

Two cached PDFs were inspected safely at high level:

- Spanish in 60 Days: scanned/low-text PDF; OCR indicates a planner/workbook orientation, early alphabet/calendar/number material, Mexican slang emphasis, and daily/weekly practice framing.
- Spanish For Real: text metadata and table of contents indicate lesson-level categories including grammar, everyday Spanish, Mexican slang, relationships, wellbeing, home/family, personal routine/style, and shopping.

Permitted signals:

- real-life Mexican Spanish matters;
- learners want slang/register education;
- planner/checklist formats can support habit formation;
- practical categories like everyday interactions, family, wellbeing, shopping, and routines are market-relevant.

Prohibited uses:

- no book wording;
- no copied examples;
- no copied slang lists;
- no copied worksheets;
- no copied sequence;
- no copied typography or visual layouts.

### 3.2 LearnCraft Spanish public signals

Public LearnCraft pages and podcast descriptions emphasize:

- grammar and sentence-building as a foundation for fluency;
- high-frequency words and connecting words;
- spoken grammar exercises;
- practical conversation confidence;
- coaching and homework correction as premium value.

Permitted signals:

- adult learners appreciate clear grammar explanations;
- sentence-building practice is valuable;
- spoken drills help convert knowledge into automaticity;
- high-frequency connectors and function words deserve early attention;
- coaching/accountability can be a premium differentiator.

Eternal Speak adaptation:

- Convert “grammar-first” into “grammar-for-speaking”: every grammar target must unlock a speaking task that day.
- Use AI mentor feedback for homework-style correction, but bound it with human-authored rubrics.
- Teach connectors and sentence frames early, with original Mexican-first examples and roleplays.
- Add a graduation pathway that competitor courses/apps do not make central.

## 4. Recommended Eternal Speak lesson architecture

Default MVP lesson length: 7–12 minutes for core lessons; 3–5 minutes for review drills; 15–20 minutes for weekly checkpoints.

Recommended lesson loop:

1. Goal card: “By the end, I can…” with one measurable spoken outcome.
2. Native input: short Mexican Spanish audio/video, slow first, natural later.
3. Noticing: one grammar, pronunciation, or register pattern.
4. Micro explanation: concise English support for adult learners.
5. Shadowing: repeat after native voice, record, compare rhythm/stress.
6. Sentence builder: construct original utterances with substitutions.
7. AI roleplay: constrained conversation with adaptive follow-ups.
8. Feedback: pronunciation, rhythm, grammar, vocabulary, register, naturalness.
9. Retry: learner repairs one issue and records again.
10. SRS seed: only from approved original content.
11. Graduation signal: portfolio/checkpoint progress updated.

Mastery thresholds:

- comprehension: 80% minimum for normal lessons;
- speaking: intelligible, task-complete, and repair-capable;
- unit checkpoint: 85% overall plus at least one recorded output;
- graduation milestones: 90% on capstone rubric plus human/auditor review for certificate quality if monetized.

## 5. Comparison matrix

- Practice: spaced retrieval
  - Research signal: strong support for long-term retention.
  - Book/LearnCraft signal: planner/routine and repeated spoken grammar are market-aligned.
  - Eternal Speak adaptation: daily SRS plus weekly oral retrieval, not only flashcards.

- Practice: pushed output
  - Research signal: learners notice gaps when forced to produce.
  - Book/LearnCraft signal: sentence-building and practical phrases are desired.
  - Eternal Speak adaptation: every lesson requires recorded speech or typed-to-spoken conversion.

- Practice: task-based roleplay
  - Research signal: real tasks improve transfer.
  - Book/LearnCraft signal: everyday Spanish categories are market-relevant.
  - Eternal Speak adaptation: AI roleplays for restaurant, family, transport, appointments, small talk, and repair.

- Practice: pronunciation feedback
  - Research signal: mobile pronunciation tools help as supplements; multimodal AI is promising but imperfect.
  - Book/LearnCraft signal: pronunciation and naturalness are under-addressed in static materials.
  - Eternal Speak adaptation: hybrid scoring, replay, waveform, shadowing, and coaching tips.

- Practice: grammar explanation
  - Research signal: focus on form and metalinguistic awareness help adults when tied to meaning.
  - Book/LearnCraft signal: grammar foundation is a strong differentiator.
  - Eternal Speak adaptation: grammar cards are short and immediately used in speech.

- Practice: slang/register safety
  - Research signal: pragmatic competence is part of real communication.
  - Book signal: Mexican slang demand exists.
  - Eternal Speak adaptation: teach “understand first, use carefully” with region, formality, risk, safe alternatives, and who-can-say-it metadata.

- Practice: graduation artifacts
  - Research signal: performance assessment and portfolios align with measurable competence.
  - Competitor gap: most apps optimize streaks, not completion.
  - Eternal Speak adaptation: oral portfolio, capstones, certificates, alumni mode.

## 6. First 30 A1 Foundations lesson shells

These are original planning shells, not final lesson scripts. They intentionally avoid copied examples, copied vocabulary lists, or third-party exercise sequencing.

### SoundStart / Foundations 001–010

1. les_mx_foundations_001 — First greeting and name exchange
   - Unit: introductions
   - Can-do: greet someone, say name, ask for name in casual/polite contexts.
   - Grammar: first-person identity frame; question-answer order.
   - Pronunciation: basic Spanish vowel clarity; name stress.
   - AI tutor: Coach + constrained roleplay.
   - Output: 10-second self-introduction recording.

2. les_mx_foundations_002 — Spanish vowels that stay stable
   - Unit: soundstart
   - Can-do: pronounce core vowels clearly in short words and names.
   - Grammar: none/minimal; sound-to-spelling awareness.
   - Pronunciation: five-vowel system; avoid English vowel drift.
   - AI tutor: Pronunciation Coach.
   - Output: read-shadow-record comparison.

3. les_mx_foundations_003 — Polite hello, goodbye, and repair
   - Unit: introductions
   - Can-do: open and close a short interaction and ask for repetition.
   - Grammar: polite chunks as unanalyzed formulas.
   - Pronunciation: rising intonation for clarification.
   - AI tutor: Compadre/Comadre gentle retry.
   - Output: mini-dialogue with one repair request.

4. les_mx_foundations_004 — Numbers for phone and prices
   - Unit: numbers-survival
   - Can-do: understand and say basic numbers for contact info and simple prices.
   - Grammar: number-noun awareness only.
   - Pronunciation: rhythm in digit strings.
   - AI tutor: Coach + noisy audio challenge.
   - Output: record a fake phone number and confirm it.

5. les_mx_foundations_005 — Days, plans, and “today/tomorrow”
   - Unit: time-basics
   - Can-do: say when a simple plan happens.
   - Grammar: time expressions without tense overload.
   - Pronunciation: word stress in weekdays.
   - AI tutor: Profe.
   - Output: state a simple weekly plan.

6. les_mx_foundations_006 — I am / I’m from / I live in
   - Unit: identity
   - Can-do: state origin and current city.
   - Grammar: identity/location contrast at beginner level.
   - Pronunciation: linking and pauses.
   - AI tutor: Coach.
   - Output: 15-second identity card recording.

7. les_mx_foundations_007 — The rhythm of a Mexican Spanish sentence
   - Unit: soundstart
   - Can-do: shadow a short sentence with natural syllable timing.
   - Grammar: sentence chunks.
   - Pronunciation: syllable timing, stress, final vowel clarity.
   - AI tutor: Pronunciation Coach.
   - Output: before/after recording comparison.

8. les_mx_foundations_008 — Asking “what is this?” and naming objects
   - Unit: classroom-world
   - Can-do: ask what something is and answer with a noun.
   - Grammar: demonstrative question frame; gender awareness intro.
   - Pronunciation: question intonation.
   - AI tutor: Profe + optional camera/object mode later.
   - Output: identify three personal objects with original prompts.

9. les_mx_foundations_009 — Likes and dislikes safely
   - Unit: preferences
   - Can-do: say one thing liked/disliked and ask someone else.
   - Grammar: preference frame as chunk; pronoun awareness deferred.
   - Pronunciation: stress on preference words.
   - AI tutor: Compadre/Comadre.
   - Output: short preference exchange.

10. les_mx_foundations_010 — Checkpoint: meet someone new
   - Unit: checkpoint-1
   - Can-do: complete a 60-second first-meeting simulation.
   - Grammar: identity, name, origin, preference recycling.
   - Pronunciation: intelligibility over accent perfection.
   - AI tutor: Examinador + Coach retry.
   - Output: portfolio recording 001.

### Survival / Daily Life 011–020

11. les_mx_foundations_011 — Ordering one item politely
   - Unit: food-survival
   - Can-do: order one drink/snack politely in Mexico.
   - Grammar: polite request chunk.
   - Pronunciation: polite intonation and final vowels.
   - AI tutor: roleplay cashier.
   - Output: order + confirm.

12. les_mx_foundations_012 — “I want / I need” for basic needs
   - Unit: needs
   - Can-do: express a simple need in travel/daily context.
   - Grammar: want/need + infinitive as sentence builder.
   - Pronunciation: consonant-vowel flow.
   - AI tutor: Profe.
   - Output: three need statements in different contexts.

13. les_mx_foundations_013 — Asking where something is
   - Unit: directions
   - Can-do: ask location of bathroom, exit, station, or place category.
   - Grammar: location question frame.
   - Pronunciation: question melody.
   - AI tutor: Cultural Guide.
   - Output: roleplay asking a staff member.

14. les_mx_foundations_014 — Understanding simple directions
   - Unit: directions
   - Can-do: understand left/right/straight/near/far in slow speech.
   - Grammar: command recognition only.
   - Pronunciation/listening: distinguish similar direction words.
   - AI tutor: Coach.
   - Output: repeat and act on directions.

15. les_mx_foundations_015 — Paying and confirming price
   - Unit: shopping
   - Can-do: ask how much, understand price, confirm payment.
   - Grammar: question frame + number recycling.
   - Pronunciation: numbers under pressure.
   - AI tutor: market vendor roleplay.
   - Output: price-confirmation exchange.

16. les_mx_foundations_016 — Describing routine with “I go / I work / I study”
   - Unit: daily-routine
   - Can-do: say three basic routine facts.
   - Grammar: present-tense first-person pattern awareness.
   - Pronunciation: verb ending clarity.
   - AI tutor: Profe.
   - Output: 20-second daily routine.

17. les_mx_foundations_017 — Family basics with respect
   - Unit: family
   - Can-do: mention immediate family and ask a simple family question.
   - Grammar: possessive intro as chunks.
   - Pronunciation: stress in family terms.
   - AI tutor: Compadre/Comadre.
   - Output: family intro without oversharing.

18. les_mx_foundations_018 — Feeling okay, sick, tired, or happy
   - Unit: wellbeing
   - Can-do: state a basic feeling and respond empathetically.
   - Grammar: state expression chunks.
   - Pronunciation: intonation for concern.
   - AI tutor: Shallow wellbeing roleplay with safety boundaries.
   - Output: check-in exchange.

19. les_mx_foundations_019 — Asking for help and slowing speech
   - Unit: repair-strategies
   - Can-do: ask someone to repeat, slow down, or write it.
   - Grammar: imperatives as fixed polite chunks.
   - Pronunciation: clear repair phrases.
   - AI tutor: Coach with increasing speed.
   - Output: repair strategy roleplay.

20. les_mx_foundations_020 — Checkpoint: first day in Mexico simulation
   - Unit: checkpoint-2
   - Can-do: handle arrival, order, ask location, and repair misunderstanding.
   - Grammar: recycled A1 chunks.
   - Pronunciation: comprehensibility under scenario pressure.
   - AI tutor: Examinador.
   - Output: portfolio recording 002.

### Speaking Confidence Missions 021–025

21. les_mx_foundations_021 — Survive a fast greeting
   - Unit: listening-speed
   - Can-do: recognize a natural-speed greeting and respond calmly.
   - Grammar: formulaic response.
   - Pronunciation: natural reply rhythm.
   - AI tutor: native-speed toggle.
   - Output: fast-greeting response.

22. les_mx_foundations_022 — Make one small-talk bridge
   - Unit: small-talk
   - Can-do: ask one follow-up question after a basic answer.
   - Grammar: question-word intro.
   - Pronunciation: friendly rising intonation.
   - AI tutor: Compadre/Comadre.
   - Output: two-turn small talk.

23. les_mx_foundations_023 — Say “I don’t understand” without freezing
   - Unit: confidence-repair
   - Can-do: use a repair phrase and continue.
   - Grammar: negative chunk.
   - Pronunciation: calm pacing.
   - AI tutor: Coach with anxiety-safe tone.
   - Output: misunderstanding recovery.

24. les_mx_foundations_024 — Listener-first slang awareness
   - Unit: slang-safe-use
   - Can-do: recognize that some Mexican slang is high-risk and choose safe alternatives.
   - Grammar: none; pragmatics.
   - Pronunciation: listening recognition only.
   - AI tutor: Cultural Guide.
   - Output: classify context: safe, casual-only, avoid.

25. les_mx_foundations_025 — Tell a tiny story in three beats
   - Unit: storytelling
   - Can-do: say a simple past-like sequence using beginner-safe chunks without formal past-tense mastery.
   - Grammar: sequence connectors.
   - Pronunciation: pauses and flow.
   - AI tutor: Story Coach.
   - Output: 20-second story.

### Pronunciation / Listening Drills 026–030

26. les_mx_foundations_026 — R awareness: tap vs. stronger R
   - Unit: pronunciation-r
   - Can-do: hear and attempt beginner R contrasts without shame.
   - Grammar: none.
   - Pronunciation: tap/strong R awareness.
   - AI tutor: Pronunciation Coach.
   - Output: practice set with confidence score, not perfection score.

27. les_mx_foundations_027 — B/V intelligibility in Mexican Spanish
   - Unit: pronunciation-consonants
   - Can-do: pronounce common B/V spelling words intelligibly.
   - Grammar: spelling-sound mapping.
   - Pronunciation: bilabial sound awareness.
   - AI tutor: Pronunciation Coach.
   - Output: minimal controlled recording.

28. les_mx_foundations_028 — Stress: the syllable that carries the word
   - Unit: pronunciation-stress
   - Can-do: identify and produce stressed syllables in beginner words.
   - Grammar: accent mark awareness.
   - Pronunciation: stress placement.
   - AI tutor: Coach with waveform visualization.
   - Output: stress repair recording.

29. les_mx_foundations_029 — Listening in noise
   - Unit: real-world-listening
   - Can-do: understand known phrases with mild background noise.
   - Grammar: recycled chunks.
   - Pronunciation/listening: signal extraction and confidence.
   - AI tutor: noisy café / street simulation.
   - Output: respond to noisy prompt.

30. les_mx_foundations_030 — A1 Foundations oral board
   - Unit: foundations-capstone-lite
   - Can-do: complete a 3-minute guided oral board covering greetings, identity, numbers, needs, directions, ordering, repair, and small talk.
   - Grammar: recycled A1 foundations.
   - Pronunciation: comprehensible, paced, repair-capable.
   - AI tutor: Examinador + graduation coach.
   - Output: portfolio recording 003 and A1 Foundations badge recommendation.

## 7. Implementation recommendations

- CMS: represent these as lesson_shell rows first; do not write final scripts until review.
- Android: cache audio, captions, prompt templates, and basic SRS offline; require online/cloud only for richer AI conversation and advanced pronunciation critique.
- Speech: use on-device or low-cost STT for transcription where possible; use cloud/multimodal models only when feedback value exceeds cost.
- Tutor prompts: every prompt must include target lesson ID, allowed corrections, dialect policy, learner level, tone, and safety/register rules.
- Analytics: track meaningful speaking session completion, retry rate, feedback helpfulness, pronunciation improvement, oral checkpoint pass rate, and dropout after difficult speaking tasks.
- Review gates: pedagogy, Mexican authenticity, speech/ASR feasibility, accessibility, IP/legal, and safety/register.

## 8. Testing plan for lesson shells

- Pedagogy QA: each lesson has one primary can-do outcome and one required speaking output.
- IP QA: no third-party wording, examples, lists, exercise sequences, or audio.
- Speech QA: test each pronunciation target on at least low-end Android, midrange Android, wired mic, Bluetooth mic, and noisy room.
- Accent QA: test with US English, heritage Spanish, Indian English, Nigerian English, and Filipino English learner accents if possible.
- Dialect QA: Mexican default voice first; later add Colombia/Argentina/Castilian variants as contrast, not confusion.
- UX QA: learner can complete a lesson one-handed with captions, replay, and retry.
- A/B tests: explicit grammar card vs. discovery-first; immediate feedback vs. delayed summary; short roleplay vs. longer roleplay; score-first vs. encouragement-first.

## 9. Bottom line

Use arXiv for the AI-tutor frontier, but build Eternal Speak’s lessons on the broader, more established SLA foundation. The winning product pattern is not “chat with an AI forever.” It is a structured, speaking-first academy where the AI mentor helps users practice, repair, and prove competence until they can graduate.
