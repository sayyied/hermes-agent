---
name: android-dependency-governance
description: "Use when governing Android dependencies: version catalogs, Compose BOM, Gradle plugins, Renovate/Dependabot, convergence, binary compatibility, license checks, and update verification."
version: 1.0.0
author: Sayeeda
license: MIT
metadata:
  hermes:
    tags: [android, professional, mobile, governance]
    related_skills: [android-cli, android-cli-kb, testing-setup, code-verify-after-write]
---

# Android Dependency Governance

## Overview

This is a class-level professional Android development skill. Use it to keep Android work production-shaped instead of one-off sprint-shaped. It supplies the trigger conditions, discovery commands, implementation workflow, verification gates, and common pitfalls for the domain.

## When to Use

- Adding/upgrading Android libraries or Gradle plugins.
- Reviewing version catalog health.
- Setting dependency update automation.
- Diagnosing duplicate classes, ABI/native conflicts, or license issues.

## When Not to Use

- One-off source changes with no dependencies.
- Blind latest-version bumps without compatibility tests.
- Supply-chain/security changes without verification.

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
find android -name 'libs.versions.toml' -o -name 'settings.gradle*' -o -name 'build.gradle*' -o -name 'gradle.lockfile'
grep -RIn "compose-bom\|androidx.compose\|com.android.application\|org.jetbrains.kotlin\|ksp\|dependencyResolutionManagement\|version.ref" android 2>/dev/null || true
./android/gradlew -p android :app:dependencies --configuration debugRuntimeClasspath --console=plain >/tmp/android-debugRuntimeClasspath.txt || true
```

## Implementation Workflow

1. Prefer Gradle version catalogs for shared versions.
2. Use Compose BOM where appropriate; avoid pinning every Compose artifact separately unless needed.
3. Check AGP/Kotlin/KSP compatibility matrix before upgrades.
4. Add dependencies only for an immediate feature; remove unused ones.
5. Verify duplicate classes/native libs/license implications.
6. Use Renovate/Dependabot with grouped safe updates and manual review for AGP/Kotlin/Compose major changes.
7. Run dependency insight plus Gradle tests/lint/assemble after changes.
8. Capture update rationale and rollback path.

## Common Pitfalls

1. Direct version literals scattered across modules.
2. Compose artifacts drifting outside BOM.
3. Upgrading AGP/Kotlin without JDK/KSP checks.
4. Adding a heavy dependency for one utility function.
5. Ignoring license/export/privacy implications.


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

