---
name: workload-persistence-containment
description: Diagnose and stop unwanted workloads that persist, respawn, or resume after reboot across schedulers, supervisors, gateways, and recovered agent sessions.
version: 1.0
---

# Workload Persistence Containment

## When to use

Use when a user reports that tests, benchmarks, builds, workers, or other expensive jobs return after being killed or after reboot. The goal is durable containment of the actual owner—not repeated child-process killing.

## Core classification

Establish which mechanism applies:

1. **True reboot persistence** — cron, systemd, autostart, supervisor, container restart policy, login scripts, or `at` jobs launch the workload.
2. **Live parent respawn** — a daemon, gateway, agent, IDE, or task runner launches a replacement after a child exits.
3. **Recovered unfinished work** — an orchestration runtime restores an unfinished session/tool call after reboot and continues its command sequence.
4. **One-off background process** — no persistence exists; the process survives only within its current parent/session lifetime.

Never label the mechanism from symptoms alone.

## Required sequence

1. Capture PID, PPID, PGID, SID, start time, cgroup, executable, full arguments, and parent ancestry.
2. Inspect all relevant persistence planes: root and profile-local schedulers, user/system units and timers, XDG autostart, login files, `at`, supervisors, and container policies.
3. Correlate distinctive command fragments with orchestration/session history.
4. Test the ownership hypothesis: if terminating one child causes the same parent/session to launch another shard, stop treating this as a child-only issue.
5. Preserve evidence and back up mutable state before repair.
6. Disable or end only the positively identified owner/session/entry.
7. Terminate the current workload by process group, narrowly scoped.
8. End or disable the positively identified orchestration owner. For a proven Hermes recovered session, preserve messages, back up the state database, and mark only that session ended with an attributable operator-stop reason.
9. Cross any required reload boundary—such as an explicitly approved external gateway restart—to clear in-memory loops. If the operator declines a restart, do not stall: apply the bounded session-level repair, terminate the current process group, and observe. Escalate to a restart request only if the workload returns.
10. Observe for a bounded period and verify both process absence and persistence-source state. Re-check after any timed-out database/backup operation instead of assuming it committed.

## Safety and workflow rules

- Do not repeatedly kill children while their owner remains active.
- Do not create low-load waiter or polling loops during a spawn incident.
- Do not use broad `pkill` patterns that can terminate unrelated work.
- Avoid matching process patterns from a shell whose own command contains those patterns. Prefer a `/proc` scanner that excludes its PID, parent, ancestor chain, and the probe's outer process group. Also reject known probe-source fragments because a gateway-launched wrapper may embed the scanner's literal regex even when the inner scanner excludes itself.
- Treat gateway, cron, systemd, autostart, and session-database mutations as high-risk controls requiring explicit scope/approval.
- Do not restart a gateway from a child terminal owned by that gateway; use an external shell or independent control plane.
- Preserve interrupted evidence. A killed benchmark is not PASS evidence.
- If a user explicitly redirects from verification to “stop spawning,” cancel queued verification work immediately rather than allowing stale plans to relaunch it.

## Verification gate

Containment is complete only when:

- no matching workload process group remains;
- the confirmed persistence/respawn owner is disabled, ended, or otherwise prevented from recovery;
- any necessary runtime reload occurred;
- a bounded observation shows no respawn;
- unrelated services and user workloads remain intact.

## Reporting

Separate observed facts from inference. Name the actual mechanism precisely—for example, “unfinished gateway sessions recovered after reboot”—rather than claiming a benchmark service or cron existed without evidence.

## Session-derived reference

See `references/hermes-reboot-session-recovery-respawn.md` for the Hermes-specific recovered-session pattern, session-state repair boundary, self-matching process-kill pitfall, and external gateway restart requirement.

See `references/hermes-session-stop-without-gateway-restart.md` for the bounded no-restart containment path, narrow SQLite session closure, lock/timeout verification, and outer-wrapper scanner false positives.
