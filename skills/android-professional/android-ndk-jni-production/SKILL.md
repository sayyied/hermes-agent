---
name: android-ndk-jni-production
description: "Use when working with Android native code: NDK/CMake, JNI boundaries, ABI filters, native library packaging, R8 keep rules, APK native lib inspection, and local LLM/audio runtime handoffs."
version: 1.0.0
author: Sayeeda
license: MIT
metadata:
  hermes:
    tags: [android, professional, mobile, production]
    related_skills: [android-cli, android-cli-kb, testing-setup, code-verify-after-write]
---

# Android NDK and JNI Production

## Overview

This is a class-level professional Android development skill. Use it to keep Android work production-shaped instead of one-off sprint-shaped. It supplies the trigger conditions, discovery commands, implementation workflow, verification gates, and common pitfalls for the domain.

## When to Use

- Adding or auditing native `.so` libraries, JNI, CMake, NDK, llama.cpp/whisper/audio runtimes.
- Verifying ABI packaging and native symbols.
- Debugging UnsatisfiedLinkError or release shrinker/native packaging problems.

## When Not to Use

- Pure Kotlin/Compose work.
- Claiming local inference/audio runtime support when native libs are absent.
- Broad native rewrites without a minimal runtime proof.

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
find android -name 'CMakeLists.txt' -o -name '*.cpp' -o -name '*.c' -o -name '*.h' -o -name '*.so' -o -name 'Android.mk' -o -name 'Application.mk'
grep -RIn "externalNativeBuild\|cmake\|ndk\|abiFilters\|System.loadLibrary\|JNIEXPORT\|Keep\|consumerProguardFiles" android 2>/dev/null || true
find android/app/build/outputs -type f -name '*.apk' -print 2>/dev/null | while read apk; do echo "APK=$apk"; unzip -Z1 "$apk" | grep '^lib/' | cut -d/ -f1-3 | sort -u; done
```

## Implementation Workflow

1. Define the Kotlin/JNI contract before touching C/C++.
2. Keep native boundaries narrow; validate inputs and handle errors on both sides.
3. Pin NDK/CMake versions through Gradle and verify installed SDK packages.
4. Declare intended ABIs and inspect actual APK contents; do not trust `abiFilters` alone.
5. Add R8/ProGuard keep rules for JNI entry points/classes.
6. For local LLM/audio features, verify the expected `.so` exists in the APK before claiming runtime support.
7. Run unit tests plus APK native library inspection, `apksigner`, and device smoke if possible.
8. Report unsupported ABI/runtime gaps explicitly.

## Common Pitfalls

1. Kotlin routing compiles but native `.so` absent.
2. ABI filters misunderstood because transitive libs still add directories.
3. `UnsatisfiedLinkError` hidden until sideload.
4. R8 strips JNI-bound classes.
5. Native code logs raw learner/provider material.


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

