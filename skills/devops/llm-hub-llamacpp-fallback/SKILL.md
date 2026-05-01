---
name: llm-hub-llamacpp-fallback
description: Add or verify a direct llama.cpp compatibility fallback in the LLM Hub Android app for abliterated/obliterated/Gemma-4 GGUF models while keeping Nexa as the default accelerated backend.
---

# LLM Hub llama.cpp fallback

Use this skill when working on `/home/tcf/.hermes/projects/llm-hub/android` to support abliterated, obliterated, Gemma-4, or other GGUF models that require a newer upstream llama.cpp than Nexa currently exposes.

## Context

LLM Hub's normal GGUF runtime is Nexa SDK:

```kotlin
implementation("ai.nexa:core:0.0.24")
```

Nexa bundles llama.cpp-derived native libraries inside its AAR, including `libnexa_cpu_gpu.so`, `libggml*.so`, and model-specific SDK libs. It is convenient and can provide GPU/NPU-oriented paths, but its embedded llama.cpp is opaque and cannot be upgraded independently. Abliterated/obliterated Gemma-4 GGUF models require llama.cpp b8665+ behavior; direct llama.cpp bindings can provide that faster than waiting for Nexa.

## Current working approach

1. Work in:

```bash
cd /home/tcf/.hermes/projects/llm-hub/android
```

2. Keep Nexa as the default GGUF backend for normal models and acceleration.

3. Add direct llama.cpp Kotlin binding dependency in `app/build.gradle.kts`:

```kotlin
implementation("io.github.ljcamargo:llamacpp-kotlin:0.4.0")
```

4. Add a direct llama.cpp backend implementing LLM Hub's existing `InferenceService` interface:

```text
app/src/main/java/com/llmhub/llmhub/inference/LlamaCppInferenceService.kt
```

Expected behavior:
- Load GGUF files through Android file descriptors / local model paths.
- Stream generated text through the existing inference callback/flow path.
- Be CPU/text-only unless explicitly adding multimodal or GPU support later.
- Cleanly unload model resources.

5. Update:

```text
app/src/main/java/com/llmhub/llmhub/inference/UnifiedInferenceService.kt
```

Routing policy:
- Normal GGUF: try Nexa first.
- Names/URLs containing `abliterated`, `obliterated`, `gemma-4`, or `gemma4`: route directly to the llama.cpp fallback.
- If Nexa fails to load a non-vision GGUF, attempt direct llama.cpp fallback before reporting failure.
- Include fallback backend in lifecycle cleanup and generation-parameter updates.

## Verification commands

Run builds from the Android project root:

```bash
./gradlew :app:compileDebugKotlin
./gradlew :app:assembleDebug
```

Expected APK:

```text
app/build/outputs/apk/debug/app-debug.apk
```

Inspect native libraries:

```bash
unzip -l app/build/outputs/apk/debug/app-debug.apk | grep -E 'lib(nexa|ggml|rnllama)'
```

Expected direct llama.cpp libs include some of:

```text
librnllama.so
librnllama_v8.so
librnllama_v8_2.so
librnllama_v8_2_dotprod.so
librnllama_v8_2_dotprod_i8mm.so
librnllama_v8_2_i8mm.so
```

Verify Gemma-4 support by extracting/checking strings from `librnllama.so`:

```bash
TMPDIR=$(mktemp -d)
unzip -q app/build/outputs/apk/debug/app-debug.apk 'lib/arm64-v8a/librnllama.so' -d "$TMPDIR"
strings "$TMPDIR/lib/arm64-v8a/librnllama.so" | grep -iE 'gemma4|gemma-4|llm_build_gemma4|common_chat_params_init_gemma4' | head
rm -rf "$TMPDIR"
```

Useful positive indicators:

```text
gemma4
gemma4-iswa.cpp
common_chat_params_init_gemma4
llm_build_gemma4_iswa
```

## Copy APK for Travis

Hermes docs drop location:

```bash
mkdir -p /home/tcf/.hermes/docs
cp app/build/outputs/apk/debug/app-debug.apk /home/tcf/.hermes/docs/LLM-Hub-abliterated-llamacpp-debug.apk
sha256sum /home/tcf/.hermes/docs/LLM-Hub-abliterated-llamacpp-debug.apk
```

Previously produced APK SHA256:

```text
3a1652c4e65913220a61276b86a2288a5ef324fefe379b88608ce5fd89058381
```

## Architectural recommendation

Short term: keep a hybrid stack:
- Nexa for normal GGUF GPU/NPU and vision.
- Direct llama.cpp for abliterated/obliterated/Gemma-4 and Nexa-failed text GGUFs.

Medium term: promote llama.cpp to the default GGUF text backend.

Long term: vendor/build llama.cpp directly as an Android native module/submodule with a small JNI/Kotlin API for `loadModel`, `unloadModel`, `generateStream`, `stop`, tokenization, chat-template application, KV-cache/session control, and metadata. Keep Nexa only where its acceleration path clearly wins.

## Nexa vs llama.cpp

Nexa advantages:
- Easy Gradle dependency.
- Higher-level wrappers.
- Bundled CPU/GPU/NPU plugin logic.
- Qualcomm-oriented QNN/Hexagon assets.
- Less native build maintenance.

Nexa disadvantages:
- Opaque embedded runtime.
- Cannot quickly patch/upgrade llama.cpp support.
- Harder native debugging.
- Model architecture support depends on Nexa releases.

llama.cpp advantages:
- Fastest GGUF compatibility with new architectures.
- Full control over version/tag/build.
- Better source-level debugging.
- Stronger control over chat templates, sampling, KV cache, and low-level behavior.

llama.cpp disadvantages:
- Native Android build/JNI maintenance.
- Android GPU/NPU acceleration is harder than Nexa.
- Requires careful ABI/APK-size management.

## Pitfalls

- Do not try to surgically replace Nexa's private embedded native libraries unless there is no alternative; it is opaque and fragile.
- Do not route vision GGUFs to the text-only fallback unless multimodal support has been explicitly implemented and tested.
- Always verify the final APK contains `librnllama.so` and Gemma-4 symbols; a successful Gradle build alone is not enough.
- Avoid resetting or committing unrelated repo changes; the project may contain pre-existing dirty worktree state.
