---
name: android-accessibility-i18n
description: "Use when auditing or implementing Android accessibility and localization: TalkBack, semantics/content descriptions, focus order, dynamic type, contrast, strings/plurals, RTL, and locale screenshots."
version: 1.0.0
author: Sayeeda
license: MIT
metadata:
  hermes:
    tags: [android, professional, mobile, i18n]
    related_skills: [android-cli, android-cli-kb, testing-setup, code-verify-after-write]
---

# Android Accessibility and i18n

## Overview

This is a class-level professional Android development skill. Use it to keep Android work production-shaped instead of one-off sprint-shaped. It supplies the trigger conditions, discovery commands, implementation workflow, verification gates, and common pitfalls for the domain.

## When to Use

- Adding or reviewing TalkBack support.
- Localizing copy or extracting strings.
- Checking font scale/dynamic type, contrast, RTL, or focus order.
- Preparing screenshots for multiple locales or accessibility states.

## When Not to Use

- Pure backend/data work.
- Visual-only exploration before copy/state is known.
- Legal translation certification claims without human review.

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
find android/app/src/main -path '*res/values*' -type f -print
grep -RIn "contentDescription\|semantics\|clearAndSetSemantics\|testTag\|stringResource\|pluralStringResource\|Locale\|layoutDirection" android/app/src/main android/app/src/test 2>/dev/null || true
```

## Implementation Workflow

1. Inventory visible strings; move learner-facing copy into resources when localization matters.
2. Add semantic roles/content descriptions for non-text controls and custom Compose objects.
3. Preserve useful text semantics; avoid overusing `clearAndSetSemantics`.
4. Verify focus order and touch targets, especially bottom controls and overlays.
5. Test font scale 1.3/1.5 and compact widths.
6. Check contrast for all text/control states.
7. Add RTL review for layouts using directional assumptions.
8. Capture locale/accessibility screenshots when acceptance depends on visual behavior.

## Common Pitfalls

1. Content descriptions that repeat visible text without value.
2. Custom canvas/Box UI invisible to TalkBack.
3. Hardcoded strings in Composables.
4. Dynamic type breaking premium layout.
5. Assuming Spanish localization equals Mexican cultural texture.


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

