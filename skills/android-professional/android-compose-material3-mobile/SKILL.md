---
name: android-compose-material3-mobile
description: "Use when building or reviewing phone/tablet Jetpack Compose Material 3 UI, theming, state hoisting, semantics/test tags, previews, touch targets, typography, motion restraint, and avoiding generic card relapse."
version: 1.0.0
author: Sayeeda
license: MIT
metadata:
  hermes:
    tags: [android, professional, mobile, mobile]
    related_skills: [android-cli, android-cli-kb, testing-setup, code-verify-after-write]
---

# Android Compose Material 3 Mobile

## Overview

This is a class-level professional Android development skill. Use it to keep Android work production-shaped instead of one-off sprint-shaped. It supplies the trigger conditions, discovery commands, implementation workflow, verification gates, and common pitfalls for the domain.

## When to Use

- Implementing mobile Compose screens.
- Creating app themes, color schemes, typography, spacing, components, previews.
- Translating an approved visual mockup into Compose.
- Auditing touch targets, semantics, and state hoisting.
- Preventing Material 3 from becoming stacked generic cards.

## When Not to Use

- Wear OS Material 3 work: use `jetpack-compose-m3`.
- Pure XML/View migration: use `migrate-xml-views-to-jetpack-compose`.
- Design exploration before approval: use `android-premium-ui-design-gate`, `sketch`, and `claude-design` first.

## Discovery Commands

Run the relevant subset before designing or editing:

```bash
cd <repo>
pwd
git status --short --branch
printf 'ANDROID_HOME=%s\nANDROID_SDK_ROOT=%s\nPATH=%s\n' "$ANDROID_HOME" "$ANDROID_SDK_ROOT" "$PATH"
command -v android adb sdkmanager avdmanager apksigner aapt zipalign || true
find . -maxdepth 3 -name 'build.gradle*' -o -name 'libs.versions.toml' -o -name 'AndroidManifest.xml'
```

```bash
grep -RIn "@Composable\|MaterialTheme\|Scaffold\|Card\|Surface\|LazyColumn\|testTag\|contentDescription\|Preview" android/app/src/main android/app/src/test 2>/dev/null || true
find android/app/src/main -path '*theme*' -type f -maxdepth 8 -print
```

## Implementation Workflow

1. Start from approved visual direction/tokens; do not improvise a new design in Kotlin.
2. Define app-level tokens: color roles, typography, spacing, shape, motion.
3. Build custom geometry when the visual direction requires it; Material components are tools, not the product identity.
4. Hoist state to screen boundaries and pass immutable UI state plus event lambdas.
5. Add semantic labels/test tags for primary action, dominant object, feedback/retry state, and privacy/capture controls.
6. Ensure 48dp+ touch targets and font-scale resilience.
7. Use previews for idle/active/error/permission/coaching states, then verify with tests/screenshots.
8. Run `:app:testDebugUnitTest`, lint, assemble, and screenshot/device proof when possible.

## Common Pitfalls

1. Card relapse: swapping colors/radii while preserving stacked boxes.
2. Copy walls inside mobile UI.
3. Tiny typography and untappable controls.
4. Missing semantics because the screen is visually custom.
5. Claiming premium quality from source inspection without screenshots.


## Eternal Speak / Travis Notes

- Respect the visual-first rule: do not resume Eternal Speak V1 UI implementation until the Android development arsenal and proof workflow are explicit.
- For APK handoff, distinguish Gradle success from launch proof. If no local device/emulator screenshot exists, report `not locally launch-verified; Travis phone proof requested` and ask Travis for install, launch, initial-screen screenshot, active Speak/listening screenshot, coaching/retry screenshot if possible, and crash/logcat text if it fails.
- Preserve Eternal Speak invariants: no direct Android provider calls, provider keys server-side only, transient raw audio by default, explicit opt-in for model training, no official CEFR/ACTFL claims without review, no minors in MVP unless reviewed.

## Verification Checklist

- [ ] Loaded relevant official Android companion skills (`android-cli`, `testing-setup`, `adaptive`, `edge-to-edge`, `navigation-3`) when applicable.
- [ ] Ran live environment/tool preflight instead of relying on memory.
- [ ] Inspected the repo's actual Gradle/Kotlin/Manifest/source paths before editing.
- [ ] Ran focused verification and the appropriate Gradle commands.
- [ ] Checked APK/artifact semantics when producing a handoff.
- [ ] Reported residual proof gaps plainly.

