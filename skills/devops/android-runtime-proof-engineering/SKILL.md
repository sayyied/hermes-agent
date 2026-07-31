---
name: android-runtime-proof-engineering
description: Build, stabilize, debug, and verify Android emulator/device instrumentation and paired-client runtime proof harnesses. Use when Android closeout depends on real Compose UI journeys, emulator lifecycle, APK installation, stage markers, scoped artifact extraction, or terminal evidence manifests.
---

# Android Runtime Proof Engineering

Use this skill for product-real Android verification where a build or unit test is insufficient. It governs emulator/device lifecycle, Compose instrumentation, paired-client journeys, failure isolation, and evidence collection.

## Core rule

Treat an end-to-end proof as a stack of independently observable layers. Do not repeatedly rerun the complete journey while changing emulator boot, installation, app setup, UI selectors, backend behavior, and artifact collection together.

A runtime test is also a product-denominator probe. Before blaming native APIs or transport, verify that its fixture contains the same prerequisite authority/context as a real usable account (workspace, actor, membership, channel/topic/resource, and applicable permission). A UI action that silently returns when context is absent is itself a product defect; the harness should expose it with an explicit error branch rather than waiting for success.

When Travis rejects another `PARTIAL` result, do not defend the implementation with compilation, source-marker tests, or a longer gap summary. Name genuine quality debt plainly, repair a coherent normal-entrypoint capability through authoritative readback, and continue through the acceptance denominator. Do not manufacture PASS, but do not stop at narration while executable work remains.

## Required workflow

1. Preserve the repository and existing proof baseline before edits.
2. Compile production and androidTest sources before launching an emulator.
3. Stabilize emulator/device readiness using repeated boot and package-service checks.
4. Install app and test APKs separately with bounded timeouts and explicit success checks.
5. Launch one selected instrumentation test and require its announced class/test identity.
6. Emit stage markers before every blocking UI/runtime transition.
7. Debug the first failing layer only; rerun the smallest proof that exercises it.
8. Require terminal instrumentation success before collecting canonical artifacts.
9. Collect app-private artifacts through the app UID, validate them, and generate a terminal manifest.
10. Preserve failed and superseded runs alongside the accepted rerun; never hide the failure chain.

## Compose instrumentation rules

- `createAndroidComposeRule<Activity>()` launches before the test body. If credentials, preferences, database state, or pairing must be prepared first, use `createEmptyComposeRule()`, complete setup, then launch via `ActivityScenario`. Close it in `finally`.
- Lazy list items outside the viewport may not exist in semantics. Prefer deterministic test tags derived from stable resource IDs and use `performScrollTo()` rather than fragile text lookups.
- Add a host-readable stage marker before activity launch, pairing, destination opening, realtime readiness, cross-client send, fallback, reconnect, and final observation.
- For paired tests, pass stable channel/topic/resource IDs as instrumentation arguments and construct semantic tags from those IDs. A visible title may match both a screen heading and a list row, making text selectors ambiguous even when the destination is on-screen.
- Keep the paired proof focused on the paired acceptance claim. Do not block a no-refresh cross-client proof on an unrelated retained-seed assertion; prove retained hydration in its own journey.
- A started instrumentation process is not a passed test. Require the terminal test count/result and exit disposition.

## Emulator and installer rules

- `sys.boot_completed=1` is necessary but insufficient. Require repeated `service check package` success and allow bounded first-boot quiescence.
- Distinguish emulator starvation from an app defect using logcat/ANR evidence. Stabilize the image before changing product assertions.
- Prefer a lower-noise equivalent AOSP image when Google provisioning churn makes the proof nondeterministic.
- Use bounded APK install attempts. Streaming and non-streaming installs can differ by platform-tools/image; choose from observed results and never leave an unbounded install.
- Stop the owning proof orchestrator when aborting so backend, emulator, ADB, and child processes are cleaned together.

## Evidence rules

- Write proof artifacts to app-private `filesDir` when possible, and make the writer and extractor use the same relative directory. A successful instrumentation run can still be lost if the test writes external storage while `run-as` archives internal storage.
- Retrieve private files using `adb exec-out run-as <package> ...`; do not depend on shell access to `/sdcard/Android/data/...`.
- Validate the archive signature/content before opening it. Some device `tar` implementations can return text diagnostics in a tiny stdout file; do not misclassify that as an archive.
- Do not let artifact collection mask an earlier test failure. If instrumentation fails, record collection as not attempted and surface the instrumentation failure.
- Validate archives, screenshots, semantic dumps, stage markers, exit codes, timestamps, and checksums before accepting a manifest.
- Screenshot existence alone is not runtime proof; require the asserted state and terminal instrumentation result.

## Paired-client proof

A cross-client proof must record:

- Isolated backend/database identity.
- Both client processes and authenticated workspace identity.
- Realtime connection state on each required client.
- Which client performed the authoritative mutation.
- Observation by the other client without manual refresh.
- Fallback/reconnect behavior where required. After a backend restart, do not accept a stale `connected` state: observe the offline/reconnecting transition, then a new ready/connected transition. For revocation proof, opening a fresh authenticated stream isolates revocation from an earlier reconnect window.
- Terminal instrumentation result and evidence checksums.

## Pitfalls

- Whole-stack reruns without stage markers create long, low-information feedback loops.
- Generic HTTP helpers that accept only JSON objects can falsely fail endpoints whose contract returns an array.
- Boot success, package-service publication, APK install, instrumentation start, or screenshot creation are intermediate states—not PASS.
- An off-screen Compose text selector can fail even though backend hydration and UI state are correct.
- First-boot ANRs under extreme guest CPU pressure should not be misreported as deterministic application crashes.

## Native media and notification proof

- A real-byte media row requires picker/share or microphone bytes to traverse authenticated multipart upload, backend readback, and authenticated content download; metadata registration alone cannot close it.
- Wait for either explicit success or explicit error/denial before asserting the expected branch. Waiting only for success converts actionable failures into opaque Compose timeouts.
- Correlate recorder output bytes, logcat, backend upload access, and artifact readback before labeling a failure Android-, emulator-, transport-, or backend-owned.
- Native notification proof must cover permission state, channel, stable-ID dedupe, delivery, tap-through, and revoke/cancel—not just backend push visibility.
- During lean capability closeout, do not regenerate historical APK/screenshot proof bundles unless the active acceptance contract requires them. Restore incidental proof churn before committing.

## Detailed reference

See `references/android-emulator-compose-proof-debugging.md` for diagnostic signatures, reproduction order, and scoped-storage-safe collection patterns.

See `references/paired-proof-closeout-lessons.md` for stable ID-based Compose selection, writer/extractor alignment, restart/revocation proof isolation, and proof-log sanitization with checksum reconciliation.

See `references/native-media-notification-journeys.md` for real multipart/voice/download/notification journey construction, optimistic-timeout avoidance, emulator audio diagnosis, and lean evidence handling.
