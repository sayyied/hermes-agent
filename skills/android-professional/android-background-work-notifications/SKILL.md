---
name: android-background-work-notifications
description: "Use when implementing Android background execution: WorkManager, foreground services, alarms, notification permission, FCM, battery restrictions, user-visible work, and verification."
version: 1.0.0
author: Sayeeda
license: MIT
metadata:
  hermes:
    tags: [android, professional, mobile, notifications]
    related_skills: [android-cli, android-cli-kb, testing-setup, code-verify-after-write]
---

# Android Background Work and Notifications

## Overview

This is a class-level professional Android development skill. Use it to keep Android work production-shaped instead of one-off sprint-shaped. It supplies the trigger conditions, discovery commands, implementation workflow, verification gates, and common pitfalls for the domain.

## When to Use

- Adding background sync, reminders, notifications, FCM, scheduled work, alarms, or foreground services.
- Diagnosing background work that does not run.
- Adding notification permission UX or channels.

## When Not to Use

- Immediate in-screen work that ends when UI closes.
- Hidden long-running recording or audio capture.
- Circumventing battery/privacy restrictions.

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
grep -RIn "WorkManager\|Worker\|CoroutineWorker\|ForegroundService\|AlarmManager\|NotificationChannel\|POST_NOTIFICATIONS\|FirebaseMessagingService\|RECEIVE_BOOT_COMPLETED" android/app/src/main android/app/src/test 2>/dev/null || true
grep -RIn "service\|receiver\|uses-permission" android/app/src/main/AndroidManifest.xml 2>/dev/null || true
```

## Implementation Workflow

1. Decide whether the work is immediate, deferrable, exact, user-visible, or push-driven.
2. Prefer WorkManager for deferrable guaranteed work.
3. Use foreground services only when the user clearly benefits from ongoing visible work.
4. Request notification permission with rationale and graceful denial state.
5. Define notification channels, IDs, cancel/update behavior, and deep links.
6. Respect Doze/battery restrictions; verify behavior on device/emulator when possible.
7. Add tests for scheduling decisions and manifest declarations.
8. Never run hidden audio capture or provider calls from background work without approved policy.

## Common Pitfalls

1. Using exact alarms for normal reminders.
2. Forgetting Android 13 notification permission.
3. Missing notification channels.
4. Background work that directly calls providers with app-held secrets.
5. Claiming background reliability without device proof.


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

