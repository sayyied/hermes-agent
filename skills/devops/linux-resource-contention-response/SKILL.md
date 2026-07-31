---
name: linux-resource-contention-response
description: Diagnose and safely recover Linux systems suffering high load, I/O wait, swap pressure, thermal stress, or service starvation; distinguish root workloads from blocked victims and verify recovery.
version: 1.0
---

# Linux Resource Contention Response

Use this skill when a Linux workstation/server becomes slow, unresponsive, thermally stressed, or when an otherwise-running service stops responding during heavy local work.

## Core principle

High load is not automatically CPU saturation. Establish whether the bottleneck is CPU, memory, swap, storage, thermals, or a combination before stopping or restarting anything. A service can be process-alive and systemd-active while operationally unavailable because its threads are blocked on resource contention.

## 1. Capture a live baseline

```bash
uptime
free -h
vmstat 1 5
iostat -xz 1 3
for f in /proc/pressure/cpu /proc/pressure/memory /proc/pressure/io; do echo "-- $f"; cat "$f"; done
ps -eo pid,ppid,pgid,sid,stat,ni,%cpu,%mem,rss,etimes,wchan:24,comm,args --sort=-%cpu
sensors
```

Also inspect disk capacity when relevant (`df -hT`) and the affected service's systemd/cgroup state.

## 2. Classify the bottleneck

- CPU saturation: high user/system CPU with low I/O wait and runnable tasks exceeding cores.
- Storage saturation: high `vmstat wa`, high PSI I/O, deep `iostat` queue, large throughput/await, and many `D`-state processes.
- Memory thrashing: full swap, meaningful memory PSI, repeated physical reads, and page-cache churn. Substantial `available` RAM after a pressure event does not prove recovery.
- Thermal pressure: CPU/NVMe near warning or critical limits; sustained heat can compound latency and throttling.
- Service starvation: service is `active (running)` but main process or children are in `D` state, log inspection stalls, or requests time out.

Treat desktop shells, gateways, and browsers blocked at `folio_wait_bit_common`/`wait_on_buffer` as possible victims. Trace workload roots before blaming the process displaying high `%CPU`.

## 3. Trace workload ownership

Look for tests, benchmarks, emulators, build daemons, browsers, databases, language servers, and gateway child processes. Record PPID, PGID, SID, state, and full arguments.

For long-lived services, inspect cgroup task count and memory. Child build/test/LSP processes may be charged to the service and dominate its footprint.

Short-lived workers can respawn. Trace back to the orchestrator, wave runner, scheduler, attempt runner, or unfinished gateway conversation. Stopping only a leaf worker is not containment.

A reboot does not prove conventional persistence. An unfinished gateway turn may resume after startup and issue new terminal calls even when cron, timers, autostart, containers, and tmux are clean. Inspect gateway ancestry/cgroups and non-secret session metadata. Process-group termination is immediate relief; durable containment requires cancelling the owning conversation through a supported session-control path. Gateway stop/restart remains separately approval-gated.

When the operator has explicitly prohibited benchmark/evaluation/proof workloads until further notice, treat recurrence as continuing authorization to terminate those workload groups. Do not extend that authorization to gateways or unrelated services, and do not claim permanent resolution after one short empty scan.

See `references/reboot-resumed-agent-workloads.md` for the full attribution, session-control, and verification pattern.

## 4. Recover safely

1. Preserve current evidence and output paths when interrupted work matters.
2. Obtain explicit authorization for the workload class being stopped. Authorization to stop benchmarks does not imply permission to terminate unrelated tests, emulators, gateways, or databases.
3. Send `TERM` to authorized workload roots or the verified process group.
4. Wait and check for surviving or respawned children.
5. Escalate authorized survivors to `KILL` only when graceful shutdown fails.
6. Close browsers by their root/executable process, then verify children exited.
7. Do not restart the affected service before resource starvation is addressed. Restarting under active thrash can worsen recovery and does not fix the cause.
8. Treat gateway/service restart as a separately approval-gated action.

## 5. Avoid self-matching termination and admission gates

Broad `pgrep -f`, `grep`, or `/proc` substring patterns can match the diagnostic/gating shell because the pattern text appears in its own command line. This can kill the recovery shell or make a resource gate wait forever.

Prefer:

- exact executable-name matching (`pkill -x`),
- structured `ps` filters using `comm` plus separately inspected arguments,
- programmatic `/proc/<pid>/cmdline` inspection that excludes the scanner PID, parent shell, and ancestors,
- or an already-discovered PGID (`kill -- -PGID`).

Before putting a detector in a wait loop, run it once, print the candidate PIDs, and verify it does not count itself. After termination, use a fresh command to verify rather than trusting a shell that may have terminated mid-script.

## 6. Gate heavyweight verification after a contention incident

Do not immediately relaunch an emulator, Gradle matrix, browser E2E suite, full pytest run, or benchmark after a lockup. Admit one heavyweight lane only after live memory, load/PSI, blocked-task, and conflicting-workload checks pass. Bound heap/process memory, lower priority where suitable, set a gate deadline, and preserve failure artifacts.

If an authorized leaf process repeatedly respawns under an autonomous orchestrator, the workload is not stopped. Trace the new PID back to the owning control plane. Do not fight endless shards or run the heavyweight verifier beside them. Restarting/stopping a gateway remains a separate approval-gated action even when stopping the workload itself was authorized.

See `references/resource-safe-heavy-verification-gates.md` for a reusable admission-gate pattern, respawn diagnosis, and Android/KVM-specific proof progression.

## 7. Verify recovery

Re-sample `uptime`, `free`, `vmstat`, `iostat`, PSI, process states, and temperatures. Recovery evidence is:

- falling I/O wait and queue depth,
- fewer blocked tasks,
- responsive service requests/log reads,
- cooling CPU/storage,
- no orchestrator respawn.

Load average and swap occupancy lag. Do not call the incident resolved from those metrics alone.

## Reporting format

Separate observed measurements, inferred root cause, blocked-victim processes, authorized actions actually taken, remaining workloads/risks, and verification evidence.

Avoid claiming “service disconnected” merely because responses are delayed; verify process, systemd, logs, transport, and resource state.

## References

- `references/benchmark-io-thrash-and-gateway-starvation.md` — benchmark respawn, process-group containment, and a gateway that remained active while disk-blocked.
- `references/reboot-resumed-agent-workloads.md` — distinguish OS persistence from gateway recovery of unfinished sessions; cancel both process groups and owning agent loops without creating new background waiters.
