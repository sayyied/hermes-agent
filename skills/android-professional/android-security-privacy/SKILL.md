---
name: android-security-privacy
description: "Use when auditing or implementing Android runtime permissions, Keystore, biometric auth, network security config, backup rules, exported components, intents/deeplinks, data safety posture, and secrets avoidance."
version: 1.0.0
author: Sayeeda
license: MIT
metadata:
  hermes:
    tags: [android, professional, mobile, privacy]
    related_skills: [android-cli, android-cli-kb, testing-setup, code-verify-after-write]
---

# Android Security and Privacy

## Overview

This is a class-level professional Android development skill. Use it to keep Android work production-shaped instead of one-off sprint-shaped. It supplies the trigger conditions, discovery commands, implementation workflow, verification gates, and common pitfalls for the domain.

## When to Use

- Adding permissions, auth, storage, network, deeplinks, backup behavior, or sensitive data paths.
- Reviewing privacy claims or Data Safety posture.
- Auditing exported components or manifest security.
- Handling keys/tokens/credentials, biometrics, or local encryption.

## When Not to Use

- Pure visual mockups without permissions/data.
- Server-side secrets work outside Android.
- Making legal/privacy commitments without human review.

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
find android/app/src/main -name 'AndroidManifest.xml' -o -name '*network_security*' -o -name '*backup*'
grep -RIn "uses-permission\|android:exported\|intent-filter\|FileProvider\|Biometric\|KeyStore\|EncryptedSharedPreferences\|api_key\|secret\|token\|Retrofit\|OkHttp" android/app/src/main android/app/src/test 2>/dev/null || true
```

## Implementation Workflow

1. Identify data classes by sensitivity: credentials, learner identity, raw audio, transcripts, analytics, purchases.
2. Gate runtime permissions with learner-facing rationale and denial fallback.
3. Store secrets server-side; Android may store user tokens only through approved secure storage/Keystore patterns.
4. Audit manifest exported components and deeplinks; validate and authenticate incoming intents.
5. Define backup/exclusion rules for sensitive files.
6. Use network security config intentionally; no cleartext unless justified.
7. Keep privacy copy accurate: transient-by-default raw audio, explicit training opt-in, no direct provider keys.
8. Add tests/static scans for forbidden provider/secret/network/audio persistence surfaces when relevant.

## Common Pitfalls

1. Treating absence of code as privacy proof while manifest permits exported entry points.
2. Putting API keys in Gradle/local.properties/resources.
3. Overclaiming privacy without backup/cache audit.
4. Requesting RECORD_AUDIO before the user understands why.
5. Logging transcripts/raw identifiers in crash/analytics.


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

