---
name: android-premium-ui-design-gate
description: Use when designing, rebuilding, or rescuing premium Android app UI/UX before Compose implementation. Forces reference-first, screenshot-first, mobile-specific design gates, mockup variants, typography/spacing checks, and no-ugly-APK handoff discipline.
version: 1.0.0
author: Sayeeda
license: MIT
metadata:
  hermes:
    tags: [android, ui, ux, premium, mobile-design, compose, mockups, screenshot-gate]
    related_skills: [sketch, claude-design, popular-web-designs, design-md, android-cli, adaptive, edge-to-edge, testing-setup]
---

# Android Premium UI Design Gate

## Overview

Use this skill when an Android app must look premium before code is treated as progress. It exists because Android engineering skills can produce technically valid Compose screens that still look cheap, generic, or ugly.

This skill makes design a hard gate before Compose implementation. The deliverable is not “a build that passes.” The deliverable is a visually credible mobile product surface that survives screenshot/device review.

For Eternal Speak specifically, this skill is mandatory before another Android learner UI APK is built. The failed pattern is known: a single Compose activity with gradients/orbs, route-specific names, and card-like sections can still read as the old reskinned shell. Do not repeat that.

## When to Use

Use for:

- Android UI rebuilds, rescues, or premium polish work
- any request to make an Android app “fantastic,” “premium,” “purchase-worthy,” or “not ugly”
- language-learning app surfaces such as Today, Speak, Academy, Missions, Progress, Portfolio, Privacy
- Compose implementation after a visual direction failed on-device
- creating a home screen, flagship screen, onboarding flow, cockpit, coach interface, audio/speaking interface, or paid-user first impression

Do not use this for:

- pure Android build/lint/runtime fixes with no UI/design requirement
- minor copy edits inside an already-approved screen
- non-visual backend/provider/privacy contract work

## Hard Rule

Do not write or modify Compose UI first.

The order is:

1. product objective
2. reference/swipe file
3. mobile design brief
4. 2–3 visual mockup variants
5. screenshot review
6. selected design direction
7. DESIGN.md/tokens if needed
8. Compose implementation
9. emulator/device screenshot proof
10. APK handoff only after visual proof, unless the user explicitly requests a prototype despite missing proof

If the user asks for immediate code but the prior APK was rejected as ugly or only slightly different, push back and run the design gate first.

## Required Companion Skills

Load these based on phase:

- `sketch`: first divergent HTML/mobile mockup variants.
- `claude-design`: high-fidelity prototype refinement and anti-slop design process.
- `popular-web-designs`: visual vocabulary from real premium products; transform principles, do not clone.
- `design-md`: persistent token spec after a direction wins.
- `android-cli`: Android build/device/screenshot proof after implementation.
- `android-compose-material3-mobile`: phone/tablet Material 3 Compose implementation without card relapse.
- `android-app-architecture`: typed UI state, ViewModel/repository boundaries, and no giant Activity relapse.
- `android-release-engineering`: exact APK/AAB artifact, signing, stale-artifact, and handoff checks.
- `android-accessibility-i18n`: TalkBack, semantics, dynamic type, contrast, strings, RTL, and locale screenshots.
- `android-security-privacy`: runtime permission, exported component, backup, secret, and privacy-surface checks.
- `adaptive`: phone/tablet/foldable planning before Compose.
- `edge-to-edge`: immersive/system-bar-safe Android surfaces.
- `testing-setup`: screenshot tests and UI behavior gates after implementation.

## Phase 0 — Reference / Swipe File

Before designing, collect or list references. Prefer actual screenshots when available. If screenshots are unavailable, use product names and the specific mechanic to borrow.

For premium Android language/speaking apps, inspect references across these categories:

- Core category: Speak, Praktika, Jumpspeak, ELSA, Duolingo, Babbel, Busuu, Memrise.
- Premium audio/coaching mood: Headspace, Calm, Endel, Spotify, Apple Fitness.
- Mobile command/cockpit density: Superhuman, Raycast, Linear mobile-inspired patterns.
- Premium visual restraint: Apple, BMW, Revolut, Stripe, Vercel.
- Android-specific rules: Material 3, custom design systems in Compose, adaptive layouts, edge-to-edge, touch target guidance.

For each reference, extract mechanics, not skins:

- What is the dominant object?
- What is the single next action?
- What is the navigation burden?
- How does the screen create trust?
- How does it use type scale?
- What does it avoid showing?
- What motion/state transition matters?
- How does it handle correction, confirmation, or retry?

Save findings in a short reference matrix. Use `references/mobile-reference-swipe-file.md` as the format.

When Travis asks to “get these references,” create an actual local reference pack, not only a list of URLs: download source-attributed screenshots into the project docs/design area, generate a README/index with source URLs and mechanics to study, create a contact sheet for fast visual review, zip the pack, verify image count/dimensions, and deliver the path or media attachment. Treat the images as internal reference only; borrow mechanics, not proprietary skins.

## Phase 1 — Product Design Brief

Write a short mobile-first brief before mockups. Use `templates/mobile-design-brief.md`.

Required sections:

- surface and phase scope
- user promise
- primary action
- dominant visual object
- emotional standard
- references and mechanics borrowed
- content/copy constraints
- non-negotiable bans
- states that must be visually distinct
- typography/scale guardrails
- screenshot acceptance criteria

For Eternal Speak V1 Speak cockpit, the brief must explicitly say it is not the home screen and not integrated navigation.

After Travis approves the Hybrid state pack for Compose implementation, use `references/eternal-speak-v1-compose-implementation-lessons.md`: wire one launcher Speak Cockpit surface only, use neutral UI field names such as `learnerCue` instead of privacy-scanner-sensitive names like `prompt`, assert the six approved states and Coach Console shape, run `tools/validate_project.py` before Android closeout, and label source-level visual match separately from device screenshot proof.

## Phase 2 — Mockup Variants

Generate 2–3 variants before choosing one. Use `sketch` first, then `claude-design` for polish.

Variant stances should differ structurally, not just color:

- Studio cockpit: central live voice object, sparse controls, atmospheric environment.
- Scenario stage: place/objective dominates, voice object embedded in a lived scene.
- Coach console: central conversation/retry loop with strong feedback motion.

Each variant must be mobile-viewport-first, typically 393×852 or 430×932. Include at least:

- idle state
- active/listening state
- coaching/retry state
- fallback/permission state if relevant

HTML mockups must be opened or screenshot-inspected when tools permit. If not inspected, say so. Do not implement Android from unviewed HTML.

## Phase 3 — Visual Gate Review

Before any Compose code, score each variant:

- Premium first impression: would a paying adult trust it?
- Shape recognition: can the surface be recognized before reading labels?
- Primary action: obvious within three seconds?
- Product signature: is there a memorable object or interaction?
- Typography: no cramped, tiny, oversized, or awkward scaling.
- Mobile ergonomics: thumb reach, safe areas, touch targets, bottom action placement.
- State clarity: idle/listening/processing/coaching/retry/fallback differ visually.
- Content discipline: minimal copy; no doc pasted into UI.
- No generic cards: cannot be honestly described as stacked boxes or a dashboard.
- Reference mechanic visible: borrowed interaction mechanics are visible, not just described.

If none pass, do not code. Iterate mockups.

## Phase 4 — Tokenization

After a variant wins, formalize the visual system before Compose:

- color roles: background, surface, foreground, muted, accent, danger/success if needed
- type scale: display/headline/title/body/label with sizes and line heights
- spacing scale: 4/8/12/16/24/32/48 or equivalent
- shape policy: where radii are allowed and where boxes are banned
- motion posture: state transitions and reduced-motion fallback
- component rules: primary action, secondary action, quiet badge, overlay, rescue affordance

Use `design-md` when the spec should persist as `DESIGN.md` or feed multiple agents.

## Phase 5 — Compose Implementation Gate

Only after visual selection:

- implement the selected design, not a fresh Compose improvisation
- map visual tokens to Compose theme values
- preserve Android safe areas and edge-to-edge rules
- use custom layout geometry when cards/panels would recreate the failure pattern
- add screenshot/test tags for the dominant object, primary action, state overlay, and privacy/capture seam
- keep copy minimal and product-facing

If implementation drifts from the mockup, stop and fix the mockup/code mismatch before APK handoff.

## Phase 6 — Proof Before APK Handoff

Before building or handing off an APK, run an Android environment preflight and report whether visual proof is possible:

- `android info` or equivalent SDK path check
- `adb devices -l`
- SDK package inventory for platforms, build-tools, cmdline-tools, platform-tools, emulator, and system-images
- availability of `android`, `adb`, `emulator`, `sdkmanager`, `avdmanager`, `apksigner`, `aapt`, `zipalign`
- availability of browser/design prototype helpers when this task used HTML mockups, especially Chrome/Playwright and Node/npm/npx if required
- explicit verdict: `device screenshot proof possible`, `emulator screenshot proof possible`, or `not launch-verified on device`

Required proof ladder:

1. Gradle unit tests
2. lint
3. assemble exact APK with `--rerun-tasks` if source/UI is dirty or if stale artifacts are possible
4. APK stat/hash/signature/badging, plus APK mtime newer than relevant source changes
5. emulator/device install+launch when available
6. screenshots of the relevant states/surfaces from the actual launched APK
7. compare screenshot to selected mockup and rejected-shell ban list
8. report exact proof status and dirty-tree status

If no device/emulator is attached, say exactly: `not launch-verified on device`. Do not call the APK visually proven, launch-ready, ready for acceptance, or visually accepted.

If Travis has a physical Android phone available, local emulator absence does not weaken the proof standard; it changes the proof route. Build and artifact-verify the exact APK locally, then explicitly request Travis phone proof before visual/device acceptance. Use `references/travis-phone-proof-apk-handoff.md` for the required handoff wording, local APK checks, and phone-proof screenshot checklist.

## Eternal Speak V0 Restart from Screenshot/Data Packs

When Travis asks whether to analyze accumulated screenshots/data and “start V0 again,” do not treat that as approval to resume Compose implementation. First restart V0 as a design-analysis and visual-prototype phase: inventory screenshots, extract a mechanics matrix, define the one-surface Speak cockpit brief, produce 2–3 divergent mobile mockups, select a winner through the visual gate, and only then implement Android. See `references/eternal-speak-v0-screenshot-analysis-restart.md`.

## Eternal Speak Specific Gate

For Eternal Speak, every learner UI surface must pass these extra checks:

- It looks like a premium adult Mexican-Spanish speaking product, not a generic AI tutor.
- It does not look like the rejected shell/card/status UI.
- It avoids dominant stacked rounded rectangles, route chips, generic panels, dashboard tiles, and text-page-with-mic layouts.
- Mexican scenario texture appears visually/behaviorally, not as paragraphs.
- Speak feedback has one win, one correction, one natural Mexican alternative, and one retry.
- Today/Home must not be built until Speak passes V1 visually.
- V1 Speak must clearly communicate it is a Speak prototype, not the main home screen.

When a premature or rejected Android UI attempt dirties the worktree during a design-first phase, reset the Android UI implementation portion and preserve design/reference docs. Classify paths first, revert tracked Android UI files, remove untracked attempted UI implementation dirs, and verify `git status --short -- android` is clean. See `references/eternal-speak-ui-dirty-worktree-reset-and-backend-contract.md`.

Backend guidance for a new premium Speak cockpit: do not rebuild the backend wholesale before visual selection, but expect a contract revamp after the winning mockup. The backend should expose speaking-experience state, not generic lesson/status payloads: current scenario, prompt, capture/privacy state, entitlement/quota, structured turn feedback, retry state, fallback state, and explicit portfolio save. See `references/eternal-speak-ui-dirty-worktree-reset-and-backend-contract.md`.

When Travis asks for Eternal Speak UI/UX plus Backend V2 planning documents before code, use `references/eternal-speak-ui-backend-v2-contract-planning.md`: read the handoff/UI packet/backend audit/screenshot pack, write the Backend V2 Curriculum Runtime Contract and Speak Cockpit Visual Prototype Plan, verify docs only, and return exact paths plus the next approval gate.

When Travis approves the Studio Cockpit + Backend V2 planning direction and says to move forward while keeping frontend/backend pristine, use `references/eternal-speak-studio-cockpit-implementation-approval.md`: preserve the visual-first gate, create screenshot-inspectable docs-only HTML prototype variants before Compose, generate phone-viewport screenshots/contact sheets, visually QA for clipping/scrollbars/CTA competition, and keep any backend first slice narrow, curriculum-native, provider-safe, privacy-preserving, and verified by targeted tests.

When Travis asks for the Studio Cockpit Hybrid high-fidelity state pack after those variants exist, use `references/eternal-speak-hybrid-state-pack-lessons.md`: create docs-only state artifacts, render both required viewport screenshot sets, generate contact sheets with enough margins to avoid false label/title clipping, run vision QA, preserve backend/privacy contracts, and return the explicit Compose approval gate.

## Common Pitfalls

1. **Engineering confidence pretending to be design quality.** Passing Gradle does not mean the UI is good.
2. **Pretty gradients over bad hierarchy.** Gradients/orbs are not product design.
3. **Card relapse.** Rounded panels with better copy are still cards.
4. **One-screen-only myopia.** Premium UX includes states and transitions, not only the idle screenshot.
5. **Tiny/mobile-hostile text.** Typography must be judged on real phone screenshots.
6. **Reference laundering.** Naming Duolingo/Speak/ELSA in a doc is useless unless their mechanics show up in layout and behavior.
7. **No visual proof.** Do not hand off another APK based only on source inspection.
8. **Home/prototype confusion.** If a proof slice can be mistaken for the main home screen, label/scope and visual context failed.

## Verification Checklist

- [ ] References/swipe-file reviewed or created.
- [ ] Mobile design brief exists.
- [ ] 2–3 divergent mockups exist.
- [ ] If a recommended direction was already selected, 2–3 structurally different treatments of that direction still exist before Compose (for Eternal Speak Studio Cockpit: private-studio, scenario-cue, and coach-forward treatments).
- [ ] Mockups were visually inspected.
- [ ] A winning direction was selected before Compose.
- [ ] Design tokens captured or DESIGN.md created if persistent.
- [ ] Compose implementation maps to the selected mockup.
- [ ] Screenshot/device proof exists, or `not launch-verified on device` is stated.
- [ ] APK handoff includes artifact hash and proof status.
- [ ] User feedback from device testing is captured back into this skill or an attached reference.
