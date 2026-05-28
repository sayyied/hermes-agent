---
name: android-data-offline-sync
description: "Use when designing or implementing Android data layers: Room, DataStore, Retrofit/Ktor/OkHttp, caching, pagination, WorkManager sync, conflict policy, retry/error models, and offline-first behavior."
version: 1.0.0
author: Sayeeda
license: MIT
metadata:
  hermes:
    tags: [android, professional, mobile, sync]
    related_skills: [android-cli, android-cli-kb, testing-setup, code-verify-after-write]
---

# Android Data and Offline Sync

## Overview

This is a class-level professional Android development skill. Use it to keep Android work production-shaped instead of one-off sprint-shaped. It supplies the trigger conditions, discovery commands, implementation workflow, verification gates, and common pitfalls for the domain.

## When to Use

- Adding local persistence, cache, sync, pagination, repositories, or data migrations.
- Deciding between Room/DataStore/files/memory.
- Making an app work offline or fail closed.
- Wiring WorkManager-backed sync or retry queues.

## When Not to Use

- Pure UI state with no persistence.
- Provider-key/backend implementation in Android.
- Long-lived raw learner audio retention without explicit consent gate.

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
grep -RIn "Room\|@Entity\|Dao\|DataStore\|SharedPreferences\|Retrofit\|OkHttp\|Ktor\|Paging\|WorkManager\|CoroutineWorker\|Migration" android/app/src android/*/src 2>/dev/null || true
find android/app/src/main -type f \( -name '*.kt' -o -name '*.xml' \) | sort
```

## Implementation Workflow

1. Classify data by retention and sensitivity before choosing storage.
2. Prefer repository boundaries returning Flow/Result-style domain models.
3. Use Room for structured relational/offline data; DataStore for small settings; app-private files only with explicit lifecycle.
4. Define cache invalidation, pagination keys, conflict policy, and retry buckets.
5. Use WorkManager for deferrable sync; keep foreground services only for user-visible ongoing work.
6. Add migrations and rollback/fail-closed behavior before shipping schema changes.
7. Test DAO/repository/migration/sync conflict behavior with fakes/in-memory DB.
8. Verify no raw learner audio/provider secrets persist outside approved paths.

## Common Pitfalls

1. Caching because it is easy, not because retention is allowed.
2. Mixing DTOs, entities, and UI state.
3. Silent conflict resolution that loses learner progress.
4. Retrying indefinitely without backoff or user-visible failure state.
5. Treating DataStore as a database.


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

