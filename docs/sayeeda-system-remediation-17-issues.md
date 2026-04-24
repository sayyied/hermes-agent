# Sayeeda System Remediation Plan — 17 Issues to Fix

Created: 2026-04-23
Owner: Sayeeda / main Hermes gateway profile
Scope: Main Hermes runtime under `~/.hermes/hermes-agent`, shared council architecture, hybrid memory layer, ALS, Honcho, overflow, deriver, dream, reflections, guardrails, and Cognee removal cleanup.

Important profile convention
- Sayeeda is the main Hermes gateway profile under `~/.hermes`.
- Sayeeda should NOT be treated as a council member profile folder under `~/.hermes/profiles/`.
- Only the other six members belong in `~/.hermes/profiles/`:
  - ada
  - adila
  - amara
  - lakshmi
  - makeda
  - shifa

Intent of this document
- Capture the concrete issues found in the latest full-code and runtime audit.
- Stop the Step 3.5 / Kimi / MiMo / low-IQ model-gaslighting loop by grounding the repair plan in code and live system evidence.
- Provide a repair order, root cause, file targets, fix strategy, and verification criteria.
- Preserve and repair missing functionality rather than deleting blindly.
- Remove dead or misleading active code paths only where they are clearly obsolete and replaced.

Out of scope
- This document does not apply fixes.
- This document is the repair map we will work from.

---

## Executive Summary

The system is partially alive, but not clean.

What is working
- Main hybrid memory layer is active.
- Honcho is the practical external memory backend.
- Overflow is active.
- Reflection hooks exist and can fire.
- Session search is active.
- Deriver and dream infrastructure appear live at the service level.

What is not acceptable
- Guardrails are not reliably enforced in practice.
- Council profile configuration is drifted and inconsistent.
- ALS/pattern detection is not fully profile-aware.
- Reporting contains real correctness bugs.
- Cognee is not fully nuked from active support scripts/config/memory state.
- Some learning paths exist in code but are only partially wired operationally.

Recommended repair order
1. Fix active correctness bugs in reporting and guardrail enforcement.
2. Repair profile/config alignment for main profile + six council members.
3. Repair ALS/profile-awareness and reflection/learning follow-through.
4. Remove active Cognee remnants from live scripts/configs.
5. Audit and repair dead code, placeholders, stale scaffolds, and misleading residue.

---

# The 17 Issues

## 1. Learned/custom behavioral guardrails are not actually loaded in the main live response path
Severity: Critical

Problem
- Runtime calls the guardrail checker, but the code path used appears to rely mostly on built-in rules.
- Learned/custom rules from memory are not reliably loaded before live response validation.

Why it matters
- This is one of the strongest explanations for why hardcoded Python guardrails "don’t seem to work" in practice.
- The system appears guarded while still leaking bad behavior through the main path.

Likely root cause
- `check_response()` is called directly in the runtime path.
- Custom rule loading appears to happen in a different helper path, not the main live one.

Primary files to inspect/fix
- `run_agent.py`
- `agent/learning_hooks.py`
- `agent/behavioral_guardrails.py`

Fix strategy
- Ensure the live final-response guardrail path loads both built-in and learned/custom rules before evaluation.
- Make custom rule loading explicit, not incidental.
- Add a hard verification log entry showing counts for built-in vs learned rules loaded on each guarded response.

Verification
- Trigger a known learned-rule pattern and confirm the rule fires in the live gateway path.
- Add a test asserting learned rules are present in the active guardrail rule set during `on_response_generate()`.

---

## 2. Council profile layer is drifted and inconsistent with the main runtime config
Severity: Critical

Problem
- Main/default profile and council profiles are not using the same active memory/provider schema.
- The council layer is not cleanly aligned with the real runtime contract.

Why it matters
- The six council members may not actually use memory/ALS/provider features the same way the main runtime does.
- This makes cross-profile behavior inconsistent and hard to trust.

Likely root cause
- Council profile configs were copied from an older schema and never fully migrated.

Primary files to inspect/fix
- `~/.hermes/config.yaml`
- `~/.hermes/profiles/*/config.yaml`
- `hermes_cli/config.py`
- `run_agent.py`

Fix strategy
- Normalize all six council configs to the current schema used by the main profile.
- Remove stale config branches that no longer participate in active runtime behavior.
- Explicitly declare the active memory provider and relevant memory toggles in the six council configs.

Verification
- Diff all six council configs against the current main schema.
- Start each profile and confirm identical provider/memory initialization behavior where intended.

---

## 3. ALS / pattern detection is not fully profile-aware
Severity: Critical

Problem
- Pattern detection and some ALS logic still appear tied to `~/.hermes` rather than cleanly using profile-aware home resolution.

Why it matters
- Learning state may bleed into root/default paths instead of remaining per-profile.
- Council isolation is weakened.

Likely root cause
- Hardcoded home paths remain in ALS/pattern components.

Primary files to inspect/fix
- `tools/pattern_detector.py`
- `hermes_constants.py`
- Any scripts importing pattern/ALS components directly

Fix strategy
- Replace direct `Path.home() / '.hermes'` assumptions with the active Hermes home/profile resolution helpers.
- Ensure all profile-specific learning data uses the active profile’s home path.

Verification
- Run pattern detection under two different profiles and confirm isolated input/output paths.
- Add tests asserting profile-specific storage resolution.

---

## 4. Infra/report guardrails exist but are not truly enforcing anything
Severity: Critical

Problem
- Report guardrails are imported in monitoring paths, but violations are appended rather than blocking or failing the report.
- Worse, known-bad report patterns currently pass with zero violations.

Why it matters
- Health reports can still make misleading claims while advertising guardrail compliance.

Likely root cause
- Guardrail checks are advisory-only.
- Rule matching is too weak or stale relative to real report text.

Primary files to inspect/fix
- `~/.hermes/custom/agent/infra_guardrails.py`
- `~/.hermes/scripts/honcho-monitor-hourly.py`
- `~/.hermes/scripts/honcho-monitor-daily.py`
- any formatter/reporting scripts

Fix strategy
- Strengthen pattern matching for known misleading report language.
- Add hard-block or degraded-status semantics when critical violations are detected.
- Reports should fail or mark themselves invalid when critical rules are violated.

Verification
- Feed known-bad report text and assert violations > 0.
- Run hourly monitor and confirm critical rule violations affect exit status or report state.

---

## 5. Daily overflow reporting is incorrect due to wrong overflow session naming/casing
Severity: Critical

Problem
- Daily reporting reads the wrong session identifiers, causing zero overflow counts in the daily report.

Why it matters
- Operational reports are factually wrong.

Likely root cause
- Wrong session casing / wrong session names in daily monitor logic.

Primary files to inspect/fix
- `~/.hermes/scripts/honcho-monitor-daily.py`
- Honcho session naming conventions used by overflow code
- `tools/memory_tool.py`

Fix strategy
- Align daily report queries to the exact lowercase session names actually written by overflow.
- Centralize overflow session naming constants if possible.

Verification
- Daily report and hourly report should agree on overflow counts within the expected time window.

---

## 6. Reflection follow-through is degraded by provider/credit failures
Severity: Critical

Problem
- Reflection hooks fire, but reflection retries are failing due to provider credit exhaustion / external failures.

Why it matters
- Learning loop becomes spotty or dead even when hooks are wired correctly.

Likely root cause
- Reflection model path depends on a provider/config that is not always available.

Primary files to inspect/fix
- `agent/reflection_engine.py`
- `agent/learning_hooks.py`
- model/provider config
- relevant logs under `~/.hermes/logs/`

Fix strategy
- Stabilize reflection model/provider choice.
- Add fallback behavior or durable degraded-mode logging.
- Ensure reflection failures are explicit in monitoring, not silent.

Verification
- Trigger a reflection-worthy task and confirm successful storage in Honcho and file backup.

---

## 7. GEPA queueing exists, but full batch evolution is only partially wired into operations
Severity: High

Problem
- Skill candidates can be queued, but the full evolution execution path is not clearly part of the main operational loop.

Why it matters
- Self-evolution is partially live, not reliably end-to-end.

Likely root cause
- Queue production exists; batch execution/invocation is incomplete or insufficiently scheduled.

Primary files to inspect/fix
- `agent/learning_hooks.py`
- `agent/gepa_bridge.py`
- cron/job definitions related to evolution

Fix strategy
- Confirm the intended production execution path.
- Wire queue consumption/batch execution into cron or explicit orchestrator flow.
- Add monitoring for queued vs executed evolution items.

Verification
- Generate a queued skill candidate and confirm it progresses through execution, validation, and result reporting.

---

## 8. Council learning orchestrator exists but is not clearly active in the current runtime path
Severity: High

Problem
- The orchestrator is implemented but not clearly wired into the active operational path.

Why it matters
- Cross-profile learning may be mostly theoretical or manual.

Likely root cause
- Missing cron/job wiring or stale orchestration assumptions.

Primary files to inspect/fix
- `agent/council_learning_orchestrator.py`
- cron/jobs invoking council sync
- any relevant scheduler config

Fix strategy
- Decide whether this should be active by cron, gateway, or manual command.
- Wire it explicitly and monitor it.

Verification
- Trigger an orchestrator run and confirm pattern harvest / distribution across the six council profiles.

---

## 9. Dream health checks have side effects and are not purely observational
Severity: High

Problem
- A monitor path appears to schedule a dream while checking dream health.

Why it matters
- Monitoring should not mutate dream queue state unless explicitly intended.
- Metrics become self-inflated or self-perturbed.

Likely root cause
- Health-check implementation is using a mutating API endpoint.

Primary files to inspect/fix
- `~/.hermes/scripts/honcho-monitor-hourly.py`
- dream/deriver health-check helpers

Fix strategy
- Replace mutating health check with a read-only health/status call.
- If no read-only endpoint exists, create a separate non-mutating check path.

Verification
- Health-check run should not change dream queue state.

---

## 10. Honcho monitoring/reporting appears to be scheduled twice
Severity: High

Problem
- Overlapping direct crontab and Hermes job-scheduler entries may both run the same monitor tasks.

Why it matters
- Duplicate execution, noisy deliveries, possible conflicting operational signals.

Likely root cause
- Migration left both scheduling mechanisms active.

Primary files to inspect/fix
- system crontab / `crontab -l`
- `~/.hermes/cron/jobs.json`
- relevant job registration code

Fix strategy
- Choose one scheduling authority.
- Remove duplicate scheduling for the same task.

Verification
- Each report should be generated exactly once per intended interval.

---

## 11. Active scripts still contain Cognee-era naming/grouping logic
Severity: High

Problem
- Some active Honcho monitor/report scripts still use Cognee-era container group names / reporting assumptions.

Why it matters
- This keeps the migration mentally and operationally muddy.
- It risks future bugs and misleading output.

Likely root cause
- Incomplete migration cleanup.

Primary files to inspect/fix
- `~/.hermes/scripts/honcho-monitor-hourly.py`
- `~/.hermes/scripts/honcho-monitor-daily.py`

Fix strategy
- Rename/report groupings in active scripts to reflect current Honcho/Hermes architecture only.
- Remove obsolete Cognee terminology from active report paths.

Verification
- No active hourly/daily report should mention Cognee unless intentionally reporting historical migration state.

---

## 12. Some Honcho message-save config semantics appear misleading or not enforced as advertised
Severity: Medium

Problem
- Config suggests message persistence can be toggled, but active write behavior may not actually be gated that way.

Why it matters
- Operators may believe they have disabled persistence semantics they actually have not.

Likely root cause
- Config surface evolved without corresponding enforcement in the actual sync/write path.

Primary files to inspect/fix
- Honcho plugin/client/provider code
- config parsing vs sync path implementation

Fix strategy
- Align the active write path with config semantics, or remove misleading config knobs.

Verification
- Toggle setting and observe whether persistence behavior actually changes.

---

## 13. Reflection storage depends on a fragile downstream chain
Severity: Medium

Problem
- Reflection storage exists, but pattern/ALS feeds depend on the reflection path being fully healthy.

Why it matters
- One failure can starve multiple downstream systems.

Likely root cause
- Tight coupling without enough health visibility and fallback semantics.

Primary files to inspect/fix
- `agent/reflection_engine.py`
- `agent/learning_hooks.py`
- pattern detector / ALS feed code

Fix strategy
- Add explicit health signals and counters for reflection store success/failure.
- Ensure downstream systems can detect starvation and report it clearly.

Verification
- Reflection writes should be visible both in Honcho and in downstream pattern scans.

---

## 14. Cognee is not fully nuked from the ecosystem
Severity: Medium

Problem
- Cognee is mostly gone from active runtime, but remnants still exist in active support scripts, stale configs, memories, and dead residue.

Why it matters
- Confusing operational reality leads to wrong fixes and wrong assessments.

Likely root cause
- Migration cleanup stopped at “runtime mostly works” rather than full eradication.

Primary files/areas to inspect/fix
- active support scripts under `~/.hermes/scripts`
- configs
- profile memory files
- docs and stale helper scripts

Fix strategy
- Remove Cognee references from active scripts/configs first.
- Then clean stale/dead residue once confirmed unused.

Verification
- No active runtime/report script should reference Cognee.
- Docs/config/memories should not claim Cognee is current.

---

## 15. Dead or stale script/profile scaffolding remains and can mislead maintenance
Severity: Medium

Problem
- Empty or stale per-profile `hermes-agent` scaffolds, backups, and old scripts remain.

Why it matters
- Even if unused, they waste maintenance attention and can lead to false assumptions.

Likely root cause
- Historic migrations/copies were never normalized.

Primary areas to inspect/fix
- `~/.hermes/profiles/*/hermes-agent/`
- stale scripts under `~/.hermes/scripts`
- backups and legacy monitors

Fix strategy
- Mark clearly unused paths as deprecated or archive them out of active search paths.
- Do not delete immediately if there is any uncertainty; first isolate and verify.

Verification
- Active runtime paths should be clearly distinguished from archival residue.

---

## 16. Main memory remains close to overflow threshold even though overflow is working
Severity: Medium

Problem
- Overflow works, but the system is operating close to threshold frequently.

Why it matters
- It leaves little safety margin and increases churn.

Likely root cause
- Injection/overflow cadence and memory compaction balance may still be suboptimal.

Primary files/areas to inspect/fix
- `tools/memory_tool.py`
- overflow scripts
- monitor thresholds / cadence

Fix strategy
- Reassess trigger thresholds, compaction policy, and report signal quality.
- Improve monitoring around persistent near-threshold operation.

Verification
- Sustained average utilization should remain safely below overflow trigger during normal operation.

---

## 17. Operational state/logs still contain stale or misleading artifacts from past tests/failures
Severity: Medium

Problem
- Memory health and similar state files still contain test artifacts and stale claims.
- Main memory/docs also include stale statements about profile completeness and past architecture state.

Why it matters
- Operators and agents can be misled by stale "known state".

Likely root cause
- Cleanup/normalization after testing and migration was incomplete.

Primary files/areas to inspect/fix
- `~/.hermes/logs/memory_health.json`
- `~/.hermes/memories/MEMORY.md`
- council profile memories
- any generated health snapshots that persist stale failure/test state

Fix strategy
- Normalize health state after successful recovery.
- Update stale memory/config claims to match actual architecture.

Verification
- Health state reflects current conditions only.
- Memory/docs match real runtime architecture.

---

# Additional Things Likely Missing / Worth Checking

These are not counted as separate numbered issues yet, but they should be checked during remediation:

1. Placeholder / TODO sweep in active paths
- Search all active code paths for:
  - TODO
  - FIXME
  - placeholder
  - temporary
  - stub

2. Dead import / dead function sweep
- Especially around:
  - memory provider toggles
  - old migration helpers
  - Cron/report scripts
  - council orchestration helpers

3. Main-vs-profile path consistency
- Ensure all path resolution uses the same profile-aware home abstraction.

4. Test coverage gaps
- Add regression tests for:
  - learned guardrail loading
  - daily overflow session naming
  - monitor guardrail enforcement
  - dream health check non-mutating behavior
  - profile-aware ALS storage paths

---

# Repair Order

## Phase A — Immediate correctness
1. Fix Issue 5: daily overflow reporting bug
2. Fix Issue 4: make report guardrails actually enforce
3. Fix Issue 9: remove dream health-check side effect
4. Fix Issue 10: eliminate duplicate monitor scheduling

## Phase B — Core alignment
5. Fix Issue 2: main profile + six council config alignment
6. Fix Issue 3: profile-aware ALS/pattern paths
7. Fix Issue 1: learned/custom guardrails in live runtime path
8. Fix Issue 6: stabilize reflection follow-through

## Phase C — Architecture cleanup
9. Fix Issue 11 + 14: remove Cognee remnants from active scripts/configs
10. Fix Issue 12: align Honcho config semantics with actual writes
11. Fix Issue 13: improve reflection-chain health visibility

## Phase D — Hygiene and residue
12. Fix Issue 15: isolate/archive stale scaffolds and dead scripts
13. Fix Issue 16: reduce chronic near-threshold memory operation
14. Fix Issue 17: clean stale operational state/log artifacts
15. Sweep placeholders/TODOs/dead code in active paths

---

# Verification Gate for Final Completion

We should not call this complete until all of the following are true:

- Learned/custom guardrails fire in the live response path.
- Main profile and all six council profiles use the same current memory/provider schema where intended.
- Sayeeda is treated only as the main gateway profile, not a council profile folder.
- ALS/pattern storage is profile-aware.
- Daily and hourly overflow reporting agree.
- Dream health monitoring is read-only.
- Duplicate scheduling is removed.
- No active script references Cognee.
- Reflection success/failure is visible and operationally healthy.
- No active-path placeholders or TODO landmines remain.
- Dead/stale code is clearly isolated from active runtime.

---

# Operating Principle

Do not delete just to make the audit green.
If something is missing, repair or rewire it.
If something is stale but uncertain, isolate and verify before removal.
If something is active and misleading, fix it immediately.
