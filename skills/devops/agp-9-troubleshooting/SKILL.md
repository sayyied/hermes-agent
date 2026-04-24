---
name: agp-9-troubleshooting
description: Real-world AGP 9 migration troubleshooting — fixes for Ubuntu JDK toolchain detection, Kotlin plugin class cast errors, KSP source set conflicts, and duplicate native libs. Companion to the official agp-9-upgrade skill.
metadata:
  author: Hermes (compiled from experience)
  keywords:
  - AGP 9
  - gradle toolchain
  - JAVA_COMPILER
  - builtInKotlin
  - foojay
  - KSP
  - Ubuntu JDK
  - class cast
  - localeFilters
  - pickFirsts
---

# AGP 9 Migration — Troubleshooting Guide

Real-world fixes discovered during AGP 9.1.0 builds on Ubuntu. Companion to the official `agp-9-upgrade` skill.

## 1. JAVA_COMPILER Toolchain Detection Failure (Ubuntu JDK)

**Symptom:** `Toolchain installation '/usr/lib/jvm/java-21-openjdk-amd64' does not provide the required capabilities: [JAVA_COMPILER]`

**Cause:** The `org.gradle.toolchains.foojay-resolver-convention` plugin interferes with local JDK detection on Ubuntu-packaged OpenJDKs. The javac exists but Gradle's foojay resolver can't detect it.

**Fix:**
1. Remove the foojay resolver from `settings.gradle.kts`:
   ```kotlin
   // DELETE this block:
   plugins {
       id("org.gradle.toolchains.foojay-resolver-convention") version "1.0.0"
   }
   ```
2. Remove any `org.gradle.java.installations.*` properties from `gradle.properties`

## 2. ClassCastException: ApplicationExtensionImpl vs BaseExtension

**Symptom:** `class com.android.build.gradle.internal.dsl.ApplicationExtensionImpl$AgpDecorated_Decorated cannot be cast to class com.android.build.gradle.BaseExtension`

**Cause:** When AGP 9.x is in the version catalog but `android.builtInKotlin=false` is set in gradle.properties, applying the standalone `org.jetbrains.kotlin.android` plugin causes a class loader conflict.

**Fix:**
1. Set `android.builtInKotlin=true` in `gradle.properties`
2. Remove `alias(libs.plugins.kotlin.android)` from both `app/build.gradle.kts` and root `build.gradle.kts`
3. Keep `kotlin.compose` — that plugin is still required even with built-in Kotlin

## 3. KSP Source Sets Conflict

**Symptom:** `Using kotlin.sourceSets DSL to add Kotlin sources is not allowed with built-in Kotlin`

**Cause:** KSP generates source sets using the old Kotlin DSL, which AGP 9's built-in Kotlin rejects by default.

**Fix:** Add to `gradle.properties`:
```properties
android.disallowKotlinSourceSets=false
```

**Note:** The official skill says "Never add this flag." In practice, it's required until KSP updates to use the new DSL. It's a safe workaround.

## 4. `localeFilters` Not Available (AGP 8 Downgrade)

**Symptom:** `Unresolved reference: localeFilters` in `androidResources { }` block

**Cause:** `localeFilters` is an AGP 9-only API. If you downgrade AGP to 8.x, comment it out:
```kotlin
androidResources {
    // localeFilters is AGP 9+ only
    // localeFilters += listOf("en", "es", ...)
}
```

## 5. Duplicate Native Libraries (.so conflicts)

**Symptom:** `N files found with path 'lib/arm64-v8a/libfoo.so' from inputs`

**Fix:** Add to `packaging.jniLibs.pickFirsts` in the android block:
```kotlin
pickFirsts += setOf("**/libfoo.so")
```

Common duplicates in LLM apps:
- `libonnxruntime.so` (Nexa SDK bundles its own copy)
- `libmediapipe_tasks_text_jni.so` (multiple MediaPipe task modules)

## 6. local.properties Configuration

For apps with Play Billing and HuggingFace model downloads, set in `android/local.properties`:
```properties
DEBUG_PREMIUM=true
HF_TOKEN=hf_xxx
sdk.dir=/path/to/sdk
```

These are read at build time via `BuildConfig` fields defined in `build.gradle.kts`.

## Gradle Compatibility Matrix (verified)

| AGP | Gradle | Kotlin | KSP |
|-----|--------|--------|-----|
| 9.1.0 | 9.3.1 | 2.2.20 | 2.3.2 |
| 8.7.3 | 8.11.1 | 2.0.21 | 2.0.21-1.0.27 |

## Build Verification

After fixing all issues:
```bash
cd android && ./gradlew clean assembleDebug --no-daemon
# APK at: app/build/outputs/apk/debug/app-debug.apk
```
