---
name: android-release-engineering
description: "Use when preparing Android APK/AAB releases, variants, signing, versioning, Play tracks, mapping files, CI/CD, reproducible build checks, rollback, and artifact handoff."
version: 1.0.0
author: Sayeeda
license: MIT
metadata:
  hermes:
    tags: [android, professional, mobile, engineering]
    related_skills: [android-cli, android-cli-kb, testing-setup, code-verify-after-write]
---

# Android Release Engineering

## Overview

This is a class-level professional Android development skill. Use it to keep Android work production-shaped instead of one-off sprint-shaped. It supplies the trigger conditions, discovery commands, implementation workflow, verification gates, and common pitfalls for the domain.

## When to Use

- Building debug/release APKs or AABs for testers or Play.
- Configuring signing/versionCode/versionName/productFlavors/buildTypes.
- Creating artifact handoff reports.
- Diagnosing stale APKs or release-vs-debug confusion.
- Setting CI/CD release gates.

## When Not to Use

- Pure local UI prototype without APK handoff.
- Backend-only release.
- Changing production signing credentials without explicit approval.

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
find android -maxdepth 3 -name 'build.gradle*' -o -name 'gradle.properties' -o -name 'libs.versions.toml'
grep -RIn "signingConfigs\|versionCode\|versionName\|applicationId\|minifyEnabled\|proguardFiles\|namespace" android 2>/dev/null || true
find android/app/build/outputs -type f \( -name '*.apk' -o -name '*.aab' -o -name 'mapping.txt' \) 2>/dev/null | sort
```

## Implementation Workflow

1. Choose artifact type: debug APK, release APK, or AAB. Prefer release-style sideload APK for Travis phone proof unless debug behavior is explicitly needed.
2. Use project Gradle wrapper, not missing/global Gradle.
3. If no production keystore is configured, say `release signed with debug key for sideload testing`; do not imply store readiness.
4. Build with `--rerun-tasks` when source is dirty or stale artifact risk exists.
5. Verify exact artifact: `stat`, `sha256sum`, `unzip -t`, `apksigner verify --verbose --print-certs`, `aapt dump badging`, ABI/native lib inventory.
6. Preserve mapping files for minified releases.
7. Capture dirty-tree state and artifact mtime/hash in the report.
8. Do not call launch/visual proof complete without local device/emulator screenshot or Travis phone proof.

## Common Pitfalls

1. Handing off stale APK paths.
2. Calling a debug/dev-server APK standalone without checking bundle contents.
3. Confusing AAB upload readiness with sideload proof.
4. Editing signing credentials or Play tracks without approval.
5. Reporting `ready` while the exact artifact was never inspected.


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

