# Eternal Speak Customer Tiers and AI Quotas

Status: LLM access tier policy  
Purpose: map subscription tiers to AI/speech access without destroying margin or quality.

## 0. Real-time voice entitlement principle

Real-time AI voice is part of the core value proposition. Tiers should vary the amount, quality, and depth of live voice practice; they should not make the product feel like a text chatbot with voice bolted on.

Voice capacity should be expressed to users as guided speaking practice, live conversation time, oral-board/capstone access, and deeper feedback — not as raw tokens.

## 1. Tier principle

Never sell vague unlimited AI until measured usage proves it safe. Sell clear value: guided speaking practice, structured feedback, portfolio progress, and graduation support.

## 2. Free tier

Purpose:

- trust, activation, first speaking win.

Suggested monthly quota:

- limited live voice sessions sufficient for a first speaking win;
- tutor turns: 30–60;
- live/speech minutes: 5–10;
- dynamic TTS: very limited;
- escalation calls: none or tiny safety-only pool;
- pronunciation summaries: 3–5;
- portfolio saves: preview only or very limited.

Allowed routes:

- `llm_default_lite`;
- cheapest validated STT route;
- cached/pre-generated TTS;
- no premium escalation except safety fallback.

Hard stops:

- no high-stakes review;
- no unlimited live voice or roleplay;
- no heavy dynamic TTS;
- no graduation review.

## 3. Premium Core

Purpose:

- full Core Graduation path for normal users.

Suggested monthly quota:

- daily/weekly live speaking practice allowance;
- tutor turns: 600–1,500;
- live/speech minutes: 60–180;
- dynamic TTS minutes/characters: capped;
- escalation calls: 25–75;
- pronunciation summaries: 50–150;
- portfolio saves: enough for Core path.

Allowed routes:

- `llm_default_lite` by default;
- `llm_escalation_quality` within monthly budget;
- STT/TTS/pronunciation validated production routes;
- batch/delayed review for non-real-time summaries.

## 4. Premium Plus / Alumni

Purpose:

- advanced practice, Alumni/Mastery, heavier roleplay and register work.

Suggested monthly quota:

- heavier live voice practice allowance for Alumni/Mastery;
- tutor turns: 2,000–5,000;
- live/speech minutes: 240–600;
- higher dynamic TTS quota;
- escalation calls: 100–250;
- advanced feedback summaries;
- larger portfolio/history window.

Allowed routes:

- default Lite for routine work;
- quality escalation for advanced roleplay and pragmatic analysis;
- optional high-stakes pre-review assist;
- priority provider route if paid margin supports it.

## 5. Human Review Add-on

Purpose:

- monetize high-cost/high-trust review separately.

Offer:

- capstone review;
- pronunciation sample review;
- graduation-defense review;
- personal action plan.

Policy:

- human review requires explicit consent;
- raw/saved audio retention class must change from transient to portfolio/human-review retention;
- reviewers see only scoped learner artifacts.

## 6. Team/Institution Later

Not MVP.

Requires:

- admin controls;
- seat management;
- billing/invoicing;
- privacy/legal review;
- data processing terms;
- support SLA;
- stricter export/delete workflows.

## 7. Fair-use and abuse rules

Enforce:

- per-minute speech limits;
- per-day tutor turn limits;
- max output length;
- route escalation caps;
- repeated retry abuse throttles;
- bot/spam detection;
- account sharing detection where legal/appropriate;
- cost spike kill switches.

## 8. UX copy principle

Show user-friendly quotas as “guided practice capacity,” not raw tokens.

Good:

- “Includes daily AI speaking practice and feedback.”
- “Higher voice practice limits.”
- “Advanced roleplay and deeper feedback.”

Bad:

- “Unlimited AI forever.”
- “Guaranteed fluency.”
- “Official B2 certification.”
