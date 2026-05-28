---
name: android-app-architecture
description: "Use when planning, auditing, or implementing native Android app architecture: modularization, feature/data/domain layering, state holders, ViewModel/SavedStateHandle, Flow/coroutines lifecycle safety, repository/use-case boundaries, DI, and offline-first posture."
version: 1.0.0
author: Sayeeda
license: MIT
metadata:
  hermes:
    tags: [android, professional, mobile, architecture]
    related_skills: [android-cli, android-cli-kb, testing-setup, code-verify-after-write]
---

# Android App Architecture

## Overview

This is a class-level professional Android development skill. Use it to keep Android work production-shaped instead of one-off sprint-shaped. It supplies the trigger conditions, discovery commands, implementation workflow, verification gates, and common pitfalls for the domain.

## When to Use

- Creating or reviewing an Android project structure.
- Splitting features into app/feature/domain/data/core modules.
- Choosing MVVM/MVI/state-holder boundaries.
- Adding repositories/use cases or changing persistence/network ownership.
- Diagnosing architecture drift, direct provider calls, or UI-bound business logic.

## When Not to Use

- Pure UI polish with architecture already fixed.
- One-line Gradle dependency bumps.
- Server-only API work with no Android boundary change.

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
find android -maxdepth 4 -type f \( -name '*.kt' -o -name '*.kts' -o -name 'AndroidManifest.xml' \) | sort
grep -RIn "class .*ViewModel\|SavedStateHandle\|StateFlow\|MutableStateFlow\|Repository\|UseCase\|@HiltAndroidApp\|@Inject\|Koin" android/app/src android/*/src 2>/dev/null || true
grep -RIn "Retrofit\|OkHttp\|Ktor\|Room\|DataStore\|WorkManager\|provider\|api_key\|secret" android/app/src android/*/src 2>/dev/null || true
```

## Implementation Workflow

1. Map current modules and package boundaries before proposing changes.
2. Define the smallest architecture boundary that solves the present phase.
3. Keep UI state immutable and typed; ViewModels own screen state and events, not Composables.
4. Keep repositories behind interfaces when tests or offline-first sync require fakes.
5. Use Flow/coroutines with lifecycle-aware collection (`collectAsStateWithLifecycle`) and structured concurrency.
6. Put server/provider access behind approved backend routes; Android never owns provider keys.
7. Add tests at the boundary changed: ViewModel, repository fake, mapper, or integration smoke.
8. Run Gradle tests/lint and inspect diff for speculative module sprawl.

## Common Pitfalls

1. Treating a single Activity plus giant Composable as architecture.
2. Adding DI framework ceremony before there are injectable seams.
3. Letting UI know persistence/network details.
4. Persisting raw learner audio or provider material inside Android.
5. Creating modules without enforcing dependencies or tests.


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

