---
name: android-llamacpp-runtime-fallback
description: Add or diagnose a modern llama.cpp GGUF runtime fallback in an Android LLM chat app when the existing SDK/runtime cannot load newer GGUF architectures such as abliterated/obliterated Gemma-4 models.
version: 1.0.0
author: Sayeeda
tags: [android, llama.cpp, gguf, kotlin, runtime, llm]
---

# Android llama.cpp Runtime Fallback for New GGUF Models

Use this when an Android LLM chat app claims llama.cpp/GGUF support but newer or abliterated GGUF models fail because the actual packaged runtime is stale or hidden inside a vendor SDK.

## Key lesson

Do not assume the app directly builds llama.cpp just because docs/UI mention llama.cpp. Android apps often route GGUF through a vendor SDK/AAR (e.g. Nexa) that bundles private native libraries. If the AAR runtime is stale, replacing it surgically is harder and riskier than adding a separate direct llama.cpp compatibility backend.

## Workflow

1. Locate the Android project and inspect runtime wiring:
   - Find `settings.gradle*`, `build.gradle*`, `AndroidManifest.xml`.
   - Search source/build files for `llama`, `gguf`, `ggml`, `nexa`, `jni`, `cmake`, `onnx`.
   - Identify the format router, usually a service like `UnifiedInferenceService` or similar.

2. Determine whether llama.cpp is direct or vendor-packaged:
   - Check Gradle dependencies for AARs such as `ai.nexa:core`.
   - Inspect resolved AAR contents:
     ```bash
     ./gradlew :app:dependencyInsight --configuration releaseRuntimeClasspath --dependency ai.nexa:core
     python3 - <<'PY'
     import glob, zipfile
     for p in glob.glob('/home/tcf/.gradle/caches/modules-2/files-2.1/ai.nexa/core/*/**/*.aar', recursive=True):
         print(p)
         with zipfile.ZipFile(p) as z:
             for n in z.namelist():
                 if n.startswith('jni/') and (n.endswith('.so') or 'ggml' in n.lower() or 'llama' in n.lower()):
                     print(n)
     PY
     ```

3. Verify architecture support from native symbols, not guesses:
   ```bash
   tmp=$(mktemp -d)
   unzip -q path/to/runtime.aar -d "$tmp"
   strings "$tmp"/jni/arm64-v8a/*.so | grep -i -E 'gemma4|gemma-4|llama.cpp|GGUF V|common_chat_params'
   rm -rf "$tmp"
   ```
   For Gemma-4/abliterated models, look for symbols/strings like `gemma4`, `gemma4-iswa.cpp`, `common_chat_params_init_gemma4`, or known llama.cpp build/release evidence. Absence in a vendor SDK suggests adding a fallback.

4. Prefer a fallback backend over replacing vendor SDK internals:
   - Keep existing vendor backend for GPU/NPU if it works.
   - Add a direct llama.cpp Kotlin/JNI backend for compatibility, usually CPU-only first.
   - Example dependency that has modern llama.cpp Android bindings:
     ```kotlin
     implementation("io.github.ljcamargo:llamacpp-kotlin:0.4.0")
     ```
   - Implement the app’s existing inference interface so UI code remains unchanged.
   - Route only known-problem GGUFs to fallback first, e.g. model name/URL contains `abliterated`, `obliterated`, `gemma-4`, or `gemma4`.
   - If the vendor GGUF backend fails to load a text-only model, try the fallback before surfacing failure.

5. Android file handling pattern for direct llama.cpp:
   - Resolve imported `content://` models into app-private files when needed.
   - Open with `contentResolver.openFileDescriptor(Uri.fromFile(file), "r")`.
   - Pass detached FDs to llama.cpp binding if required.
   - Validate GGUF magic bytes `GGUF` before load.

6. Keep limitations explicit:
   - Initial fallback can be text-only and CPU-only.
   - Vision/mmproj can remain on the existing vendor backend until direct multimodal integration is built.
   - GPU/NPU settings should be ignored or logged in the fallback rather than pretending they apply.

## Verification

Run compile and APK build:
```bash
./gradlew :app:compileDebugKotlin
./gradlew :app:assembleDebug
```

Verify native libraries are packaged:
```bash
unzip -l app/build/outputs/apk/debug/app-debug.apk | grep -E 'librnllama|libggml|libnexa'
```

Verify the packaged direct llama.cpp library has the required model support:
```bash
python3 - <<'PY'
import zipfile, tempfile, subprocess, os
apk='app/build/outputs/apk/debug/app-debug.apk'
with zipfile.ZipFile(apk) as z, tempfile.TemporaryDirectory() as d:
    so=os.path.join(d,'librnllama.so')
    open(so,'wb').write(z.read('lib/arm64-v8a/librnllama.so'))
    out=subprocess.check_output(['strings',so], text=True, errors='ignore').lower()
    for term in ['gemma4','common_chat_params_init_gemma4','gguf']:
        print(term, term in out)
PY
```

Also scan the new code for placeholders/TODOs and avoid reporting completion until Kotlin compilation and APK packaging pass.

## Pitfalls

- `search_files` may miss hidden project paths; use a constrained Python `os.walk` when project names are under hidden directories like `~/.hermes/projects`.
- A dependency’s latest public version may still have an older embedded runtime; inspect actual `.so` strings.
- Vendor AARs can include duplicate native libraries (`libonnxruntime.so`, `libggml*.so`); Gradle packaging may need `pickFirsts`/`excludes` already present in the project.
- Do not overwrite unrelated existing git changes. Use `git status --short` before edits and report pre-existing diffs separately.
