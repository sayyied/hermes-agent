# Eternal Speak Content Throughput Model

Status: P2.3 throughput planning model  
Purpose: define realistic production capacity, review bottlenecks, and scaling rules.

## 1. Unit of production

Track output by accepted content unit, not raw drafts.

Production units:

- lesson shell completed into lesson content;
- activity payload;
- scenario card;
- audio script;
- audio asset;
- rubric/checkpoint;
- content pack manifest entry;
- release pack.

Accepted output means reviewed, fixed, versioned, and ready for target channel.

## 2. Pilot phase

Goal:

- prove the pipeline with 3–5 lessons end-to-end.

Expected cadence:

- 1 week for setup and role calibration;
- 1–2 weeks for first 3–5 reviewed lessons;
- high rework expected.

Exit criteria:

- every role understands checklist;
- source/license records created correctly;
- review blockers are visible;
- Android package test passes;
- cost/time per accepted lesson measured.

## 3. Alpha content pack

Goal:

- 10–15 lessons with audio and tutor scenarios.

Expected cadence:

- 2–4 weeks depending reviewer availability and audio complexity.

Exit criteria:

- less than 20% severe rework after first review;
- no IP/source unknowns;
- native review queue stable;
- QA board accurately predicts release readiness.

## 4. Beta content pack

Goal:

- 20–30 lessons plus required audio/assets.

Expected cadence:

- 4–6 weeks for a small team;
- faster only after defect rate and review capacity are proven.

Exit criteria:

- content pack rollback test passes;
- learner analytics show first speaking win and lesson completion;
- support macros prepared;
- cost and cycle time within target range.

## 5. Public cadence

Recommended operating rhythm:

- weekly patch packs for fixes, small improvements, and safe additions;
- monthly content packs for new units, scenarios, and audio;
- quarterly graduation/capstone calibration review.

## 6. Metrics

Track:

- drafts started;
- drafts accepted;
- accepted lessons per week;
- reviewer cycle time by role;
- severe blocker rate;
- rework hours;
- IP/source defects;
- native/cultural defects;
- audio defects;
- Android packaging defects;
- post-release support tickets;
- rollback incidents;
- cost per accepted lesson.

## 7. Scaling rule

Do not add more authors until reviewer throughput is stable. Adding authors before review capacity is proven creates IP debt, inconsistent Mexican Spanish, and expensive rework.
