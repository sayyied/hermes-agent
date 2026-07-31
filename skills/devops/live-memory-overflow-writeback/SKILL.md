---
name: live-memory-overflow-writeback
description: Diagnose, implement, migrate, and verify production MEMORY.md/USER.md overflow preservation and atomic writeback lifecycles
---

# Live Memory Overflow and Writeback

Use when MEMORY.md or USER.md approaches limits, overflow is stale, trim/writeback is not executing, or a project claims overflow completion without a real live-path proof.

## Product-real lifecycle

```text
live pressure/snapshot
→ threshold decision
→ durable preservation with provenance
→ profile/file/hash/policy-scoped authorization
→ private backup + authenticated pending spool
→ compare-and-swap recheck
→ atomic replacement + fsync + read-back
→ committed evidence/audit journal
→ truthful status + rollback availability
```

A pressure metric, planner, executor unit test, or fixture-only writeback does not prove this lifecycle. The configured provider/runtime entry point must invoke the complete chain.

## Investigation order

1. Read the current defect/phase contract and find the actual live provider/plugin entry point.
2. Measure both MEMORY.md and USER.md against executable policy; retain snapshot hashes without exposing content or absolute paths.
3. Trace call sites from provider initialization and completed-turn hooks to the coordinator. Never infer wiring from component existence.
4. Inspect the live database schema with `PRAGMA table_info(...)`; clean-install schema tests do not prove upgrade compatibility.
5. Run a controlled profile fixture through the real installed/plugin lifecycle.
6. With explicit authorization, run one bounded live catch-up and verify pressure, committed evidence, audit state, and rollback state.
7. Run focused negative/concurrency/recovery tests, the complete repository suite, and the canonical verifier.
8. Synchronize contract, capability ledger, acceptance map, status, and proof artifacts only after execution evidence exists.

## Safety and authority

- Non-overflow arbitrary writeback remains denied/propose-only.
- Live mutation requires explicit live-overflow configuration and applicable project/user authorization.
- Reuse protected transaction machinery; never bypass it with direct truncation.
- Bind authorization to operation, profile, file/path boundary, expected-before hash, operation type, and policy version.
- Preserve private permissions, crash recovery, replay protection, CAS conflict detection, read-back verification, and leak-safe status.
- Gateway restarts, credentials/providers, cron/systemd/autostart, destructive DB operations, and release/public actions remain separately gated.

## Existing-database migration gate

`CREATE TABLE IF NOT EXISTS` does not add columns to existing SQLite tables. Compare live schema with canonical schema, apply only idempotent additive migrations for compatible columns, retain journal history, and test against a deliberately old schema fixture.

If grant creation succeeds but journal insertion fails, the grant can be orphaned and its capability unavailable. Do not reuse it. Detect authorization-without-operation and create a deterministic retry operation identity bound to the same snapshot; retain the orphan as audit evidence.

## Verification matrix

Prove all applicable claims:
- below-threshold and non-live modes do not mutate;
- MEMORY.md and USER.md both trigger and trim to policy target;
- removed blocks remain retrievable as committed cited evidence;
- wrong authorization/profile/path/hash, replay, and concurrent edit fail closed;
- interruption at backup/spool/replace/read-back/evidence stages reconciles safely;
- startup catch-up uses the real provider/plugin path;
- installed plugin copy matches source behavior;
- old databases migrate additively;
- orphaned grants recover through a new bound operation;
- repeated execution is idempotent;
- final pressure is below trigger and status has no unresolved rows.

## Production monitor and CLI wiring gate

A correct coordinator can remain operationally inert when the installed monitor or cron invokes a retired direct-trim command, supplies a hard-coded authorization token, expects obsolete result states, or scans old spool roots/suffixes. Trace and exercise the exact installed subprocess command.

Prefer one automatic sweep entrypoint that:
- requires durable `writeback_mode=live_overflow_trim` policy;
- invokes the bounded coordinator rather than bypassing it;
- catches up pending evidence before evaluating new pressure;
- emits stable `succeeded` / `partial` status plus unresolved count;
- fails closed when durable policy is absent or malformed.

Operator health must read committed/failed writebacks from the transaction journal. Historical text logs are secondary and must not hide a newly committed repair. Verify that the monitor checks installed-versus-canonical plugin payload hashes and uses the implementation's current private spool root/patterns.

## Installed-upgrade, status, and release-gate regression tests

A clean temporary install is insufficient because it hides stale deployed payloads. At least one installed wheel/sdist E2E must pre-seed a retired plugin payload, run the real installer, verify replacement/hash parity, cross the threshold after provider startup, invoke the normal completed-turn callback, and retrieve removed content through normal cited recall.

Provider status is part of the product contract. If completed-turn proposal/audit logic replaces a shared `_last_status` object after the overflow coordinator runs, preserve the nested overflow result and audit ID; otherwise a successful trim becomes operationally invisible. Test the combined writeback + proposal path, not each feature in isolation.

Release verification must enforce the post-remediation denominator itself. Schema-valid rows are not enough: if any required overflow gap or acceptance row is `BLOCKED`, `PENDING`, or otherwise non-PASS, the release decision must be BLOCKED. Keep human-facing docs at PARTIAL with explicit gaps when appropriate, while using the machine-readable gate's accepted blocking state vocabulary.

## Multi-profile deployment truth

Root/default and every isolated profile home are separate runtime targets. For each active Council/auxiliary profile, verify:
- provider selection and durable writeback policy;
- exact installed plugin path and canonical payload hash parity;
- fresh-process plugin behavior;
- running gateway generation.

Do not assume root-plugin deployment covers all members. First inspect whether each profile has an independent plugin directory or a symlink to the shared root plugin. Independent directories require per-profile installation; verified symlinks may make one root installation cover every member, but hash each resolved payload and report the topology explicitly. Do not equate on-disk hash parity with a running gateway reload. Report these as separate states: source patched, packaged payload patched, files current per profile, fresh-process smoke passed, gateways reloaded, and post-restart runtime proof passed. Gateway restarts remain separately approval-gated; if deferred for active work, stop at verified on-disk parity and label live processes potentially stale.

## Reporting standard

Report separately:
- live operational result;
- installed payload parity across the complete active profile denominator;
- running-process reload state;
- focused regression result;
- canonical verifier result;
- complete-suite result.

Never call repository closeout PASS while the final complete-suite rerun is pending or failed, even if live repair succeeded. Never call the running multi-profile runtime PASS while required gateways still hold an unverified pre-deployment module.

See `references/post17c-schema-wiring-recovery.md` for the schema/recovery failure pattern, `references/production-wiring-multi-profile-proof.md` for monitor/CLI wiring and cross-profile proof details, and `references/installed-runtime-false-positive-closure.md` for stale installed-payload, status-clobber, cited-recall, and release-gate regression coverage.
