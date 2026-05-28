---
name: android-observability-crash-analytics
description: "Use when adding or auditing Android observability: Crashlytics/Sentry/Bugsnag, ANR/crash triage, privacy-safe telemetry, structured logs, release health, and rollback signals."
version: 1.0.0
author: Sayeeda
license: MIT
metadata:
  hermes:
    tags: [android, professional, mobile, analytics]
    related_skills: [android-cli, android-cli-kb, testing-setup, code-verify-after-write]
---

# Android Observability and Crash Analytics

## Overview

This is a class-level professional Android development skill. Use it to keep Android work production-shaped instead of one-off sprint-shaped. It supplies the trigger conditions, discovery commands, implementation workflow, verification gates, and common pitfalls for the domain.

## When to Use

- Adding crash/ANR/performance telemetry.
- Investigating launch crashes or production health.
- Designing privacy-safe logs/events.
- Preparing release monitoring and rollback criteria.

## When Not to Use

- Sensitive learner-data capture without privacy review.
- Vanity analytics before product proof.
- Logging raw transcripts/audio/provider tokens.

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
grep -RIn "Crashlytics\|Sentry\|Bugsnag\|Timber\|Log\.\|FirebaseAnalytics\|analytics\|ANR\|StrictMode" android/app/src android/build.gradle.kts android/app/build.gradle.kts 2>/dev/null || true
find android/app/build/outputs -type f -name 'mapping.txt' 2>/dev/null | sort
```

## Implementation Workflow

1. Define what must be observable: crashes, ANRs, launch failures, capture failures, sync failures, release adoption.
2. Choose telemetry provider only after privacy/security review and approval if third-party data leaves device.
3. Redact/suppress raw learner content, transcript text, provider tokens, private paths, and account identifiers.
4. Use structured event names and categorical reason codes.
5. Preserve mapping files for minified releases.
6. Add crash reproduction steps, logcat capture, and release-health thresholds.
7. Verify telemetry code is disabled/mocked in tests where external IO is not approved.
8. Report what is observable and what remains dark.

## Common Pitfalls

1. Treating logs as harmless; logs leak.
2. Sending transcript/audio snippets to analytics.
3. No mapping file retention for minified crashes.
4. Provider SDK added without Data Safety review.
5. Debug logging left in release.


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

