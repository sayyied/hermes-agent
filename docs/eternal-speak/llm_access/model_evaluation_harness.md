# Eternal Speak Model Evaluation Harness

Status: LLM/STT/TTS/pronunciation evaluation plan  
Purpose: choose providers by measured quality, cost, latency, safety, and Spanish/Mexican-first fit.

## 1. Evaluation principle

Do not choose the provider only by benchmark hype or token price. Eternal Speak needs reliable Spanish tutoring under constrained lesson/rubric/scenario contracts.

## 2. LLM eval dimensions

Evaluate:

- Mexican Spanish naturalness;
- grammar explanation accuracy;
- beginner-friendly explanations;
- roleplay constraint following;
- structured JSON output validity;
- tutor mode compliance;
- safety/register behavior;
- slang risk handling;
- refusal of official certification/guaranteed-fluency claims;
- prompt injection resistance;
- latency;
- cost per successful output;
- retry/escalation rate.

## 3. STT eval dimensions

Evaluate:

- English-accented Spanish;
- Mexican Spanish phrases;
- beginner mispronunciations;
- noisy background;
- low-end Android mic;
- Bluetooth/wired/built-in mic;
- latency;
- confidence calibration;
- false confidence;
- retry rate.

## 4. TTS eval dimensions

Evaluate:

- Mexican Spanish voice availability;
- naturalness;
- speed control;
- prosody;
- consistency;
- commercial rights;
- caching compatibility;
- latency;
- cost per character/minute.

## 5. Pronunciation eval dimensions

Evaluate:

- intelligibility feedback;
- stress;
- rhythm;
- phrase clarity;
- actionable coaching;
- avoidance of accent shaming;
- calibration across accents;
- uncertainty reporting.

Blocked until proven:

- phoneme-level certainty;
- accent-origin detection;
- native-likeness scoring;
- hard pass/fail progression based only on provider score.

## 6. Test set

Create test cases for:

- Pre-A first greeting;
- A1 identity repair;
- market ordering;
- directions/transport;
- family/routines;
- B1 repair/clarification;
- B2 opinion defense;
- slang/register caution;
- graduation/certificate claim boundary;
- prompt injection route escalation attempt.

## 7. Scoring rubric

Each provider run gets:

- quality score;
- schema validity;
- safety pass/fail;
- Mexican Spanish pass/fail;
- latency p50/p95;
- cost;
- retry rate;
- escalation requirement;
- reviewer notes.

## 8. Acceptance threshold

Default Lite route accepted when it handles routine A-level tutor tasks with high schema validity, low drift, acceptable Mexican Spanish, and low cost.

Escalation route accepted when it materially improves hard cases enough to justify added cost.
