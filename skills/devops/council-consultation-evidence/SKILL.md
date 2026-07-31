---
name: council-consultation-evidence
description: Classify, preserve, and synthesize evidence from Hermes B2B council consultations without mistaking transport notices, acknowledgements, approvals, memory recall, or scope drift for substantive named-profile counsel.
category: devops
---

# Council Consultation Evidence

Use this skill when a named Seven profile is consulted over Hermes B2B and the thread contains mixed transport, control-plane, approval, memory, or substantive messages.

## Objective

Maintain a defensible chain from request to council judgment. Only correlated, request-responsive named-profile output may support a claim that the profile was consulted or reached a verdict.

## Core Evidence Classes

| Item | Status |
|---|---|
| Correlated B2B reply that answers the actual request and carries trace lineage | Eligible council evidence |
| Generic ACK or smoke token | Transport/liveness evidence only |
| Busy/interruption notice | Control-plane notice only |
| Command-approval prompt | Execution-control event only |
| Skill-patch or self-improvement notice | Maintenance metadata only |
| Unrelated recalled memory/project context | Excluded unless explicit relevance is established |
| Empty/degraded memory recall | Supports no additional factual claim |
| Profile-scoped CLI result after proven live timeout/error | Degraded fallback evidence; label explicitly |

## Required Procedure

1. Pin the request boundary: repository, branch/baseline, objective, exclusions, and allowed side effects.
2. Preserve trace evidence: `trace_id`, `parent_trace_id`/`reply_to`, `from_profile`, `to_profile`, `created_at`, `expires_at`, `payload_hash`, and purpose.
2a. Align transport timing before send: the reply-wait window must not outlive the envelope TTL unless the transport explicitly supports post-expiry replies. Record both values. A long local `--wait-reply-seconds` against a short default `expires_at` creates a guaranteed dead wait and is not stronger consultation evidence. If configurable, set an envelope TTL that covers the bounded audit; otherwise stop waiting at expiry and move to the trace-bound fallback procedure.
3. Keep live B2B primary until expiry, measured timeout, or explicit transport/receiver-processing error.
4. Classify every inbound item before synthesis. Do not treat thread adjacency as evidentiary relevance.
5. For command approvals, inspect exact operations and scope. Read-only is necessary but not sufficient: reject unrelated-repository scans or other scope expansion, then approve only the narrowed bounded run.
6. Apply the reply-chain echo classifier before commentary, skill loading, tools, or final text. Inspect only the new operator-authored body outside quoted parents. For `requires_reply: false`, generic ACKs, placeholders, punctuation/emoji, zero-width or blank-looking fillers, standing-by/no-action echoes, interruption boilerplate, self-improvement notices, provider/delivery/no-response/continuation banners, and quoted runtime residue with no new task, emit true silence: exact empty final if supported, with no commentary, tools, status text, or invisible filler. If the response API cannot represent an empty final, use the platform/runtime's no-delivery mechanism; never approximate silence with `.`, `—`, emoji, whitespace, zero-width Unicode, `Noted`, or a diagnostic summary. A runtime banner suggesting log inspection is not a standalone operator request. A repeated banner flood remains echo-only even if one copy leaks a concrete HTTP/quota/subscription error; do not echo or diagnose it without a clean standalone instruction. Never manually reproduce the banner or infer audit findings from it. See `references/reply-chain-echo-suppression.md`.
7. Attribute named-profile counsel only when the actual profile response is verifiable. Otherwise report input as missing or degraded fallback.
8. If the first profile-scoped fallback returns no counsel due to an explicitly transient provider condition or times out without a final packet, make at most one bounded retry under the same expired B2B trace. Include the prior fallback session/error and an explicit retry marker; narrow the evidence scope when the first audit was too broad. Attribute counsel only to the successful real-profile session, preserve the failed attempt separately, and do not mutate persistent provider/model/gateway configuration. See `references/trace-bound-fallback-retry.md`.
8a. A quiet fallback process is not automatically stalled. Before killing or replacing it, inspect process state and child work: the profile may be running a long full-suite command whose output is buffered until completion. Continue bounded waits when a live child process is making plausible progress; classify as stalled only when there is no substantive output, no active child work, and the bounded runtime has actually expired. Preserve partial/final packets from every completed real-profile fallback, and do not let one slow reviewer erase already-returned attributable counsel.
9. Keep verdict state explicit: pending, partial, blocked, pass, or fail. Control-plane chatter never changes it.
10. Treat a substantive veto as bound to the reviewed tree and evidence snapshot. After remediation, map every finding to a concrete diff/test, rerun the required verification envelope, and request attributable re-review from the same named profile. Self-reported fixes, new passing tests, or a later controller summary do not lift the prior veto. Until the reviewer explicitly lifts it, report `remediation implemented / veto still active`.
11. If tool/context limits interrupt remediation before compile, focused tests, verifier, or re-review, preserve the original veto and report the exact unfinished edit. Do not convert review findings into PASS merely because some blockers were addressed.

## Approval Gate

Before recommending approval, check:

- Operations are non-mutating or explicitly authorized.
- Repository and paths match the pinned request.
- No push, publish, restart, credential/config mutation, destructive action, or unrelated private-data access is hidden in the command.
- Discovery breadth is justified by the audit objective.

A read-only script that scans both the target repo and an unrelated repo is scope drift. Reject it, narrow it to the pinned repo, and only then recommend one-shot approval.

## Synthesis Rules

- Separate transport proof, receiver acceptance, agent processing, substantive answer, and final verdict.
- Quote or summarize the actual response only after trace correlation.
- Never infer a verdict from acknowledgements, interruption notices, or approval events.
- Unrelated memory can be authoritative about its own subject while still being inadmissible for the current audit.
- State fallback provenance and failed live trace explicitly; never silently substitute CLI output for live B2B counsel.

## Delegated Audit Failure Boundary

When a council audit fails before repository commands, tests, or file inspection run, classify the response as **infrastructure/execution evidence**, not product evidence. The narrow defensible state is `AUDIT BLOCKED / COMPLETION UNVERIFIED`.

Capture these fields:

- execution identity: profile, provider, and requested model/route;
- exact failure class without turning it into a durable claim that the tool or provider is permanently broken;
- audit duration;
- repository commands/tests completed;
- files modified;
- product evidence produced.

If the last three are `none`, do not issue `PASS`, `PARTIAL`, or product criticism. A retry under a supported route is a new audit attempt. Persistent provider/model, credential, gateway, cron, systemd, or autostart changes still require explicit approval; a blocked verdict does not authorize remediation side effects.

## Stop Condition

After logging a non-substantive event, do not continue an acknowledgement loop. Resume only when substantive evidence arrives, the live deadline expires, or the operator provides new instructions. Once a blocked attempt is summarized, close that attempt rather than exchanging repeated `acknowledged`, `confirmed`, or `no change` messages.

## References

- `references/reply-chain-echo-suppression.md` — preflight classifier, true no-delivery rule, ingress deduplication, and hard-vs-transient provider retry classification for quoted placeholders, provider banners, runtime residue, and recursive Telegram echoes.
- `references/inbound-evidence-classification.md` — condensed classification matrix and worked pinned-repository example.
- `references/blocked-audit-verdict-boundary.md` — reusable reporting template for execution failures that produce no product evidence.
- `references/trace-bound-fallback-retry.md` — bounded retry pattern when live B2B expired and the first real-profile fallback produced no counsel due to a transient provider condition or broad audit timeout.

## Overlap Note

This skill complements `seven-profiles`: that skill governs profile/gateway management and transport mechanics; this skill governs evidentiary classification and audit synthesis. Consolidate shared B2B doctrine under one umbrella if the curator later makes `seven-profiles` editable.