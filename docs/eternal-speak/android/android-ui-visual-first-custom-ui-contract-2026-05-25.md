# Eternal Speak Android Visual-First Custom UI Contract

Date: 2026-05-25  
Status: Canonical Android learner UI rebuild contract. Supersedes the 2026-05-24 full-reset blueprint for implementation sequence and acceptance gates.  
Decision: Do not write Android UI code until the visual product direction is approved. No more code-first Compose rebuilds.

## 1. Why this document exists

The 2026-05-24 reset correctly identified the old shell/status-card UI as unacceptable, but the first rebuild attempt still failed at APK level. It replaced the old shell with route-specific Compose names, gradients, an orb, and cleaner copy, but the dominant visual language remained stacked rounded cards/sections. Travis correctly rejected it as the same app with different colors.

This is the corrected process contract. It exists to prevent the next agent from repeating the same failure.

## 2. Governing rule

No MainActivity, theme, APK, Gradle implementation, or five-tab build may be created until there is an approved visual product direction.

The next artifact is not code. The next artifact is a visual-first product spec with sketches, interaction states, non-card layout rules, competitor-mechanic mappings, and screenshot acceptance criteria.

If an agent writes Compose before producing and reviewing that visual spec, the process has failed.

## 3. Current implementation posture

The learner-facing Android UI is intentionally destroyed again.

Destroyed source/artifacts:

- `android/app/src/main/kotlin/com/eternalspeak/MainActivity.kt`
- `android/app/src/main/kotlin/com/eternalspeak/theme/Color.kt`
- `android/app/src/main/kotlin/com/eternalspeak/theme/Theme.kt`
- `android/app/src/main/kotlin/com/eternalspeak/theme/Type.kt`
- rejected APK artifact from the card-like rebuild

The Android build is expected to be broken until a new visual direction is approved and implemented.

## 4. What went wrong

### 4.1 Architecture was mistaken for product design

Typed state, route-specific function names, clean copy, and passing tests are plumbing. They do not make a premium product UI.

### 4.2 Android skills were used as compliance receipts

The skills were loaded and build/lint/test gates were run, but they did not force visual product proof before APK handoff. That made the process look diligent while still producing the wrong product.

### 4.3 Competitor research was translated into adjectives, not mechanics

The failed rebuild mentioned Duolingo, Memrise, Babbel/Busuu, ELSA, Speak/Jumpspeak/Praktika through copy and state names. It did not actually build the interaction mechanics those products use.

### 4.4 Compose defaulted to stacked panels

One large `MainActivity.kt` encouraged columns of rounded sections. That is the same failure class as the old shell/status-card UI even when the component names change.

### 4.5 Visual proof came too late

The APK was handed off before screenshots proved the app looked visibly different. That must never happen again.

## 5. Non-negotiable design bans

These are banned as dominant learner-facing structures, regardless of component names:

- stacked rounded rectangles
- repeated title/subtitle/body panels
- generic Material card stacks
- metric tiles as the main progress surface
- pill/chip rows as primary navigation
- bullet-wall screens
- one reusable layout primitive across all tabs
- text-first pages decorated with icons, gradients, or a single orb
- route-specific names wrapped around the same generic section layout
- any UI that could be described as “a list of boxes”

A screen fails if its dominant pattern is a vertical list of panels.

## 6. Required product mechanics by competitor source

The rebuild must borrow mechanics, not visual assets or copied designs.

### Duolingo adult translation

Mechanic to adopt:

- guided path
- obvious next action
- visible forward progress
- low decision fatigue

Eternal Speak translation:

- Academy is a spatial route/path map, not a lesson list.
- Today presents one speaking win and one obvious action.
- Progress is visible as movement toward real-world speaking ability, not XP tile sludge.

### Memrise adult translation

Mechanic to adopt:

- native-speaker feel
- regional/lived language context
- Learn / Immerse / Communicate rhythm

Eternal Speak translation:

- Speak and Missions must surface Mexican-specific settings, model lines, register, and lived scenarios as the environment, not as explanatory copy.

### Babbel / Busuu adult translation

Mechanic to adopt:

- adult course credibility
- structured practical outcomes
- level/goals framing
- useful review

Eternal Speak translation:

- Academy communicates a serious course spine visually.
- Progress communicates can-do ability growth and next focus without fake dashboards.

### ELSA adult translation

Mechanic to adopt:

- low-stakes pronunciation diagnostic
- one actionable correction
- retry loop
- confidence/intelligibility framing

Eternal Speak translation:

- Speak feedback shows one win, one correction, one Mexican-natural alternative, one retry action.
- Feedback must not become a report card or clinical wall.

### Speak / Jumpspeak / Praktika adult translation

Mechanic to adopt:

- central conversation cockpit
- fast tutor access
- scenario roleplay
- rescue prompts
- post-conversation coaching

Eternal Speak translation:

- Speak is the flagship object of the app, not a tab containing another card.
- Missions are scenario journeys, not a flat list of mission cards.

## 7. Required non-card spatial patterns

### Today

Required feel: premium speaking coach home.

Allowed spatial directions:

- editorial cover layout
- large action stage
- coach-style session brief
- single dominant speaking target
- subtle secondary context around the main action

Must show:

- one speaking-win objective
- one dominant voice action
- weak phrase / pronunciation focus as supporting material
- privacy as a quiet badge, not a warning block

Must not show:

- multiple equal panels
- card list of tasks
- backend/provider/operator copy

### Academy

Required feel: serious guided course path.

Allowed spatial directions:

- route map
- vertical path with connected nodes
- subway-line / trail / milestone spine
- staged progression with locks/current/completed geography

Must show:

- Pre-A SoundStart → A1 → A2 → B1 → B2 Core Completion
- current lesson node
- can-do outcome
- speaking output
- pronunciation focus
- mission bridge

Must not show:

- lesson cards stacked as a list
- generic status cards
- raw content-pack manifests

### Speak

Required feel: flagship voice cockpit.

Allowed spatial directions:

- full-screen cockpit
- central mic/orb/waveform object
- bottom control deck
- transcript confirmation overlay
- coaching/retry overlay
- rescue controls as cockpit affordances

Must show:

- tutor/scenario/objective
- push-to-talk safe default
- start/stop/cancel/replay/hear-example/help controls
- listening/processing/coaching/retry/fallback states
- one win, one correction, one natural alternative, one retry CTA

Must not show:

- a text page with a mic button
- a card containing “Speak” copy
- provider/auth status

### Missions

Required feel: Mexican city/passport scenario journey.

Allowed spatial directions:

- city map
- district route
- passport stamps
- scenario locations
- chain progression

Must show:

- real-world goal
- phrases unlocked
- register/politeness focus
- difficulty
- mission-chain progress

Must not show:

- flat roleplay list
- generic mission cards as the whole screen

### Progress

Required feel: earned ability growth.

Allowed spatial directions:

- ability trajectory
- radial growth rings
- skill constellation
- can-do ladder
- progress river from attempts to outcomes

Must show:

- speaking minutes
- scenarios handled
- pronunciation trend
- confidence trend
- phrases used without hints
- can-do outcomes
- next focus
- private portfolio entry

Must not show:

- metric-card dashboard sludge
- XP-only progress
- fake hardcoded progress presented as truth

## 8. Correct execution path

### Phase V0 — visual product direction only

No Android code.

Deliverables:

- one visual thesis for the whole app
- per-tab layout sketches or diagrams
- non-card spatial pattern per tab
- competitor mechanic mapping per tab
- banned/rejected layout examples
- screenshot acceptance rubric

Exit gate:

- Travis approves the visual direction, or it is revised. No code before approval.

### Phase V1 — Speak cockpit prototype only

Build only the Speak surface first.

Reason: if Speak is not premium, the product has no soul. Building all five tabs first creates shallow versions of everything.

Deliverables:

- standalone Compose prototype route for Speak
- mic permission lifecycle preserved
- start/stop/cancel/replay controls represented
- transcript confirmation state
- coaching/retry state
- fallback state
- screenshot/device proof

Exit gate:

- Speak screenshot looks like a flagship voice cockpit, not cards.

### Phase V2 — Today entry surface

Build the premium daily entry around one speaking win and one voice action.

Exit gate:

- Today screenshot clearly shows one obvious action and no card-list home.

### Phase V3 — Academy path map

Build the guided course map/timeline as a spatial route.

Exit gate:

- Academy screenshot looks like a path/map, not stacked lessons.

### Phase V4 — Missions city/passport journey

Build the Mexican city scenario journey.

Exit gate:

- Missions screenshot looks spatial and scenario-driven, not like a list.

### Phase V5 — Progress ability dashboard

Build ability growth visualization.

Exit gate:

- Progress screenshot shows ability trajectory/can-do growth, not metric tiles.

### Phase V6 — integrated five-tab Android app

Only after each surface passes visually.

Deliverables:

- integrated navigation
- adaptive layout pass
- accessibility/font-scale pass
- forbidden learner-copy tests
- Gradle unit/lint/assemble
- device/emulator screenshots for all five tabs when available

## 9. Android skills usage contract

Before any Android implementation phase, load and use:

- `android-cli`
- `android-cli-kb`
- `adaptive`
- `edge-to-edge`
- `testing-setup`
- `code-verify-after-write`
- `navigation-3` only if routing/back-stack architecture is replaced

Correct use:

- `android-cli`: docs lookup, install/launch, screenshots, layout inspection, APK proof.
- `android-cli-kb`: premium language-learning full reset lesson and Android docs grounding.
- `adaptive`: phone vs tablet/rail layout planning before coding.
- `edge-to-edge`: immersive full-screen surfaces and safe controls, not boxed content.
- `testing-setup`: screenshot/visual tests and route behavior tests after visual direction is approved.
- `code-verify-after-write`: Gradle gates plus artifact proof after each implementation slice.

Incorrect use:

- loading skills as a ritual while still building card stacks
- running Gradle gates as a substitute for screenshot review
- handing off APKs before visual proof

## 10. Screenshot and APK handoff rule

No APK may be handed to Travis unless one of these is true:

1. There are fresh screenshots/device captures proving the relevant surface passes its visual acceptance gate.
2. Travis explicitly asks for a broken/prototype APK despite missing visual proof, and the limitation is stated clearly.

For integrated app handoff, required proof:

- Today screenshot
- Academy screenshot
- Speak screenshot
- Missions screenshot
- Progress screenshot
- `adb devices` result
- `./gradlew :app:testDebugUnitTest`
- `./gradlew :app:lintDebug`
- `./gradlew :app:assembleDebug`
- APK path, size, SHA-256

If no device/emulator is attached, report exactly: `not launch-verified on device`.

## 11. Documentation authority

This document is now the controlling UI implementation process.

Superseded/provenance-only:

- `docs/implementation/android-ui-full-reset-blueprint-2026-05-24.md`
- old premium UI/UX briefs
- old operation receipts
- old handoffs that say to rebuild all five tabs immediately
- `ShellScreensTest` and shell/status-card test names
- any APK receipt from the rejected card-like rebuild

Those documents may be archived for history, but they must not guide implementation.

## 12. Next action

Do not code.

Next action is Phase V0:

Create a visual product direction packet for Eternal Speak, starting with Speak as the flagship surface. The packet must show how the UI will avoid card stacks and how each competitor mechanic becomes an actual interaction or spatial layout.
