---
name: adr-build-ready-development-workflow
description: Use when turning a product/design idea into implementation work through a disciplined ADR-first, build-ready artifact, sketch/prototype, vertical-slice, and verification workflow before writing production code.
version: 1.0.0
author: Sayeeda
license: MIT
metadata:
  hermes:
    tags: [development-workflow, adr, build-ready, repo-artifacts, vertical-slice, design-first, verification, handoff]
    related_skills: [build-ready-repo-artifacts, android-premium-ui-design-gate, sketch, claude-design, design-md, code-verify-after-write]
---

# ADR + Build-Ready Development Workflow

## Overview

Use this skill when a product idea, UI concept, feature request, or app workflow needs to become real implementation work without drifting into premature coding.

The workflow is:

```text
Idea → decision record → build-ready artifacts → design/prototype proof → first vertical slice → implementation → verification → handoff
```

The goal is not to slow execution. The goal is to prevent the common failure mode where agents jump directly from chat intent into code, skip architecture decisions, invent contracts while coding, produce attractive but disconnected mockups, or hand off unverified artifacts.

This skill is especially useful for Eternal Speak, Majlis, Android app work, human+agent platform work, and any project where multiple agents/sessions will continue the build later.

## When to Use

Use when Travis says or implies:

- implement this flow in the real project
- add ADRs before building
- make it build-ready
- create repo artifacts first
- convert the plan into a development workflow
- prepare a vertical slice
- avoid drift between design, docs, and code
- create handoff docs/cards before implementation
- make sure future agents can build from repo truth, not chat memory

Do not use for:

- tiny one-file fixes
- pure bug fixes with already-established architecture
- exploratory throwaway sketches with no implementation path
- tasks where the repo already has current ADRs, contracts, handoffs, and verification for the exact slice

## Core Rule

Do not treat code as the first artifact.

For meaningful product work, the first artifact is a decision/contract/handoff that makes the code obvious enough to build safely.

Minimum order:

1. **Intent lock** — what user/job/surface/problem are we solving?
2. **ADR** — what decision are we making and what alternatives are rejected?
3. **Build-ready artifacts** — schemas, APIs/events, docs, skeletons, acceptance criteria.
4. **Design/prototype proof** — sketches/mockups/screenshots when UI is involved.
5. **Vertical slice plan** — one thin path that proves the architecture spine.
6. **Implementation** — build the selected slice only.
7. **Verification** — tests, lint, build, screenshots/device proof where relevant.
8. **Handoff/status update** — exact paths, commands, evidence, next slice, stop conditions.

If a step is intentionally skipped, label why and record the risk.

## Phase 1 — Intent Lock

Before ADRs or code, write a compact implementation brief:

- product objective
- user-facing promise
- primary actor(s)
- core path
- non-goals
- invariants that must not be violated
- risks
- expected proof

For UI-heavy work, include:

- target viewport/device
- design references
- required states
- banned visual patterns
- screenshot acceptance criteria

For backend/API work, include:

- actor model
- data ownership
- authorization boundary
- event/API contracts
- migration impact
- observability evidence

## Phase 2 — ADR First

Create or update `docs/adr/NNNN-<decision>.md` before implementation when the work changes architecture, data contracts, runtime boundaries, provider choices, UI architecture, privacy posture, or orchestration behavior.

ADR template:

```markdown
# ADR NNNN: <Decision Title>

Status: Proposed | Accepted | Superseded
Date: YYYY-MM-DD

## Context
What pressure or requirement forced this decision?

## Decision
What exactly are we choosing?

## Consequences
What gets easier, harder, safer, or riskier?

## Alternatives Considered
What did we reject and why?

## Verification Needed
What tests, screenshots, scripts, or runtime proof must pass before this is treated as real?

## Stop Conditions
What must cause implementation to stop and revisit the decision?
```

ADR triggers:

- new actor/user/agent identity model
- new provider/runtime selection
- Android/client boundary changes
- backend contract changes
- data retention/privacy/security decisions
- realtime/event stream decisions
- UI navigation architecture
- build/test/release gate changes
- multi-agent orchestration model

## Phase 3 — Build-Ready Repo Artifacts

Load and apply `build-ready-repo-artifacts` when the feature needs repository structure, contracts, or handoff packets.

Create/update the relevant artifact classes:

```text
docs/adr/
docs/api/
docs/events/ or schemas/events/
docs/design/
docs/status/current.md
docs/phases/
docs/handoffs/
schemas/sql/ or migrations/
schemas/openapi/ or generated API spec
scripts/verify.py or project verify target
```

A build-ready slice should have:

- exact files to create/edit
- acceptance criteria
- verification commands
- stop conditions
- non-goals
- fake/demo examples if useful
- links to source ADRs/docs

Do not leave the future builder with only prose. Give them repo paths and commands.

## Phase 4 — Design / Prototype Proof

If the work affects UI/UX, design must happen before production implementation.

Use:

- `sketch` for 2–3 divergent HTML mockup variants.
- `claude-design` for high-fidelity artifact refinement and anti-slop review.
- `popular-web-designs` for real-product visual vocabulary.
- `design-md` after a direction wins and needs durable tokens.
- `android-premium-ui-design-gate` for Android mobile app UI/UX.

Design proof should include:

- mobile/target viewport screenshots when relevant
- required states, not only the idle screen
- explicit rejected patterns
- chosen direction and trade-offs
- implementation mapping notes

Do not implement a UI from an uninspected mockup if screenshot/browser/device proof is available.

## Phase 5 — First Vertical Slice

Pick one thin path that proves the hardest assumptions.

A good vertical slice includes:

- one user path
- one data path
- one API/event path if backend exists
- one UI surface/state if frontend exists
- one verification path
- one evidence artifact

Bad vertical slices:

- five disconnected screens
- schemas with no route
- UI with no contract
- backend route with no test
- broad feature batches that cannot be reviewed as one product behavior

## Phase 6 — Implementation Discipline

Implementation must follow the artifacts, not improvise a new product.

Rules:

- Start from repo truth: `docs/status/current.md`, phase docs, ADRs, handoffs.
- Check git status before edits.
- Keep the slice bounded.
- Use existing architecture and tokens unless the ADR changes them.
- Add tests with the code.
- Do not claim completion without verification.
- If implementation contradicts the ADR/contract, stop and update the decision path first.

For Android:

- use Gradle/Android workflow from the Android project root
- use Compose state models and theme tokens deliberately
- preserve privacy/provider boundaries
- produce device/emulator/screenshot proof when available
- if no device is available, say `not launch-verified on device`

## Phase 7 — Verification Gate

Minimum closeout:

- file existence and expected paths
- syntax/compile checks
- tests/lint/build commands relevant to the repo
- JSON/schema/OpenAPI validation where relevant
- screenshot/device proof for UI work when available
- `git diff --check`
- exact pass/fail output recorded in final handoff

For Android closeout, prefer:

```bash
./gradlew :app:testDebugUnitTest :app:lintDebug :app:assembleDebug
```

Then install/launch/screenshot if a device/emulator is available.

For repo foundation work, prefer:

```bash
python scripts/verify.py
python -m compileall -q backend scripts
python -m pytest -q
python -m json.tool schemas/openapi/openapi.json >/dev/null
git diff --check
```

Adjust commands to the actual stack. Do not run irrelevant commands just for theater.

## Phase 8 — Handoff / Status Update

Every meaningful slice should end with a repo-resident handoff or status update, not only a chat summary.

Update one or more:

```text
docs/status/current.md
docs/phases/phase-XX-<name>.md
docs/handoffs/<NNN>-<slice>.md
docs/audits/<date>-<topic>.md
```

Handoff must include:

- objective
- artifacts changed
- decisions used
- commands run
- results
- known limitations
- next slice
- stop conditions

## Eternal Speak Application

For Eternal Speak, combine this workflow with `android-premium-ui-design-gate`.

When Travis explicitly says to pause implementation or restart from repo truth because Eternal Speak is drifting again, treat that as a hard process reset, not as permission to continue the latest approved implementation handoff. Inspect the actual repo/Wiki first, record pre-existing dirty implementation paths, add/update ADRs and build-ready anchors (`docs/status/current.md`, `docs/phases/`, `docs/handoffs/`, safe `scripts/verify.py`), and define only one thin next docs/design slice. Do not create Compose/backend implementation, broad Kanban cards, provider activation, or APK handoff work in that reset phase.

Correct order for major UI/UX or app-flow work:

```text
Eternal Speak objective
→ ADR for the app/product/runtime decision
→ build-ready docs/contracts/handoff packet
→ reference swipe-file or existing screenshot pack review
→ 2–3 mobile mockup variants
→ screenshot/contact-sheet review
→ selected direction + DESIGN.md/tokens if needed
→ Compose implementation of only the selected slice
→ Gradle verification
→ emulator/device or Travis phone proof
→ APK handoff with hash and proof status
```

Eternal Speak hard constraints:

- screenshot/design-first for premium UI
- Speak cockpit before broad Home/Today expansion unless explicitly approved
- no dominant generic card stacks
- no developer/status shell as learner UI
- Android never receives provider keys
- backend owns provider/runtime privacy boundary
- no APK visual-success claim without device/emulator/Travis phone proof
- repo docs and handoffs must drive Kanban cards, not chat memory

## Common Pitfalls

1. **ADR after the code.** That records what happened instead of shaping what should happen.
2. **Prose-only build plan.** If there are no paths, commands, schemas, or acceptance criteria, it is not build-ready.
3. **Prototype-to-code drift.** The implementation silently ignores the approved mockup.
4. **Too-wide first slice.** Broad work creates review fog and hides integration failure.
5. **No stop conditions.** Agents continue through contradictions instead of pausing.
6. **No verification evidence.** “Looks good” is not a closeout.
7. **Chat-memory dependency.** Future sessions should resume from repo docs, not from what Travis remembers.
8. **Android proof gap.** Gradle pass is not visual/device proof.

## Verification Checklist

- [ ] Intent brief exists or is clearly represented in the handoff.
- [ ] ADR exists for architectural/product/runtime decisions.
- [ ] Build-ready artifacts exist for contracts, schemas, APIs/events, handoff, and status where relevant.
- [ ] UI work has inspected mockups/screenshots before production code.
- [ ] First vertical slice is thin and end-to-end.
- [ ] Implementation follows selected artifacts and ADRs.
- [ ] Tests/lint/build/schema checks pass.
- [ ] UI/device proof exists, or lack of device proof is explicitly stated.
- [ ] Handoff/status docs updated with exact paths and commands.
- [ ] Final report separates done, verified, blocked, and next slice.
