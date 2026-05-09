# Eternal Speak STT, TTS, and Pronunciation Strategy

Status: speech provider strategy  
Purpose: keep speech quality high while controlling cost at paid-user scale.

## 1. Separate speech from general LLM routing

Speech is not just “LLM.” Eternal Speak needs separate routes for:

- STT/transcription;
- dynamic TTS;
- static/pre-generated lesson audio;
- pronunciation/intelligibility feedback;
- audio quality preflight.

## 2. STT strategy

MVP:

- evaluate cheap transcription providers against the speech validation matrix;
- use backend signed upload/session orchestration;
- return confidence/uncertainty and retry reasons;
- never use ASR confidence as sole speaking-score evidence.

Selection criteria:

- Spanish accuracy for beginners;
- Mexican Spanish phrase handling;
- robustness to noisy Android recordings;
- latency;
- cost;
- provider retention/training terms.

## 3. TTS strategy

Use pre-generated/cached audio for:

- lesson prompts;
- common explanations;
- native comparison phrases;
- onboarding scripts;
- repeated roleplay intros.

Use dynamic TTS only for:

- personalized roleplay turns;
- tutor responses that need audio;
- premium/alumni advanced practice.

Cache key should include:

- text;
- voice_id;
- speed;
- dialect/region;
- provider;
- version;
- safety status.

## 4. Native audio strategy

Use human/native-reviewed audio for high-value assets:

- pronunciation reference;
- Mexican-first cultural scenarios;
- capstone/listening material;
- Play Store/marketing demos if used.

Must include:

- speaker consent;
- usage rights;
- transcript;
- region metadata;
- loudness normalization;
- source/license record.

## 5. Pronunciation strategy

MVP feedback scope:

- intelligibility;
- stress;
- rhythm;
- phrase clarity;
- repair coaching.

Advanced feedback only after validation:

- phoneme-level hints;
- prosody/intonation;
- discourse rhythm;
- fast-speech reduction.

Blocked claims:

- accent elimination;
- native accent guarantee;
- accent-origin detection;
- provider score proves fluency.

## 6. Degraded modes

If speech providers fail or cost spikes:

- allow text-only tutor mode;
- allow delayed feedback;
- allow local recording saved for retry only with consent;
- use cached TTS;
- reduce dynamic TTS;
- pause pronunciation scoring;
- never fake a confident score.
