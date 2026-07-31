---
name: paper-trading-risk-operations
description: Operate paper-trading systems safely around scheduled market events, adverse strategy evidence, pauses, and controlled reactivation. Use when classifying FOMC/CPI/NFP risk, validating event provenance, pausing or resuming entries, preserving shadow-learning data, or defining forward probation.
---

# Paper-Trading Risk Operations

Use this skill for operational risk decisions in paper-trading systems. It complements strategy-specific trading skills: it governs event calendars, fail-closed evidence, pause behavior, observability, and reactivation—not signal generation.

## Operating principles

1. Separate **paper-learning value**, **strategy expectancy**, and **live readiness**. A paper restart can be justified to collect evidence without implying either positive expectancy or live authority.
2. Treat a pause as an operational mode, not silence. Keep candidate/rejection/mark ingestion running so the pause does not create an evidence hole.
3. Use deterministic local validation for safety-critical event status. An LLM or remote feed may collect evidence, but a raw label is never admission authority.
4. Apply the same event semantics to both entry and open-position exit logic.
5. Prefer a bounded probation restart over either indefinite dormancy or an unchanged full-risk restart after adverse evidence.

## Scheduled-event contract

For multi-day events such as FOMC meetings:

- Distinguish the meeting range from the actual statement/decision day.
- A verified non-decision meeting day may be nonblocking when policy intends to block only the discontinuous decision.
- The statement/decision day blocks entry and may force an event exit when the strategy contract requires it.
- Generic, ambiguous, conflicting, stale, arbitrary-source, or missing event evidence fails closed.
- CPI and NFP status applies to the actual release day, not a surrounding calendar window.

Do not solve a producer error by simply widening the engine allowlist. Require source identity, freshness, and date coherence locally. See `references/fomc-multiday-semantics.md`.

## Implementation sequence

1. **Declare canonical statuses**
   - Example: `clear`, `fomc_meeting_nondecision`, `fomc_decision`, `cpi`, `nfp`, `unknown`.
   - Keep legacy generic labels such as `fomc` fail-closed.
2. **Bind evidence to the status**
   - Require a trusted authoritative source identifier.
   - Require timezone-aware `verified_at` with a bounded freshness envelope.
   - Require date coherence, such as a non-decision meeting day followed by the recorded decision date.
3. **Validate in the local engine**
   - Do not trust a feed prompt or caller-controlled string alone.
   - Convert invalid nonblocking evidence to a blocking/unknown state.
4. **Align entry and exit behavior**
   - Verified non-decision status should neither block entry nor trigger an event exit if that is the declared policy.
   - Decision/ambiguous/unknown status should block entry; open-position behavior must be explicit and tested.
5. **Update collection contracts**
   - Scanner and mark feeds must emit the required provenance fields.
   - Never invent provenance to satisfy the local gate.
6. **Verify boundaries**
   - Positive admission for trusted, fresh, date-coherent non-decision evidence.
   - Rejection for missing evidence and arbitrary but convincing-looking source labels.
   - Rejection for generic/unknown/decision statuses.
   - Hold on verified non-decision marks.
   - Event exit on decision, generic, unknown, and unverified non-decision marks.
7. **Reconcile canonical status and runtime schedules** before commit or activation.

## Pause and reactivation protocol

When recent losses or operational defects trigger an entry pause:

1. Preserve scanner, mark, report, and candidate-ingestion paths.
2. Quantify the adverse sequence: consecutive losses, realized loss, account change, data gaps, and whether controls behaved as designed.
3. Do not restart on a major event day merely to collect data; event-shock observations can obscure ordinary strategy behavior.
4. Define an earliest possible date **and** explicit prerequisites. A date alone is not authorization.
5. Restart in probation with:
   - smallest supported fixed paper unit,
   - bounded concurrent prospective risk,
   - correlated-exposure limits,
   - low daily entry limit,
   - daily and consecutive-loss repause triggers,
   - no averaging down or discretionary override,
   - automatic repause on stale/missing marks, ingestion gaps, duplicates, or risk-gate failure.
6. Require a fresh forward denominator before ending probation. Count eligible decisions as well as executed trades; require multiple sessions/regimes, conservative execution assumptions, distributed gains, and controlled drawdown.
7. Keep live-readiness standards materially higher than paper-probation standards.

See `references/paper-strategy-probation.md` for a concise checklist and example denominator.

## Producer-consumer freshness pitfall

A quote may be fresh when a scanner observes it but stale when a later scheduled entry job consumes it. Evaluate the full freshness budget:

`source quote age + scanner runtime + scanner-to-entry delay`

Do not weaken the freshness limit merely to accommodate scheduling. Prefer immediate quote refresh at admission, tighter orchestration, or a verified dependency chain.

## Quality gate

Before declaring the event fix or restart ready:

- focused boundary tests pass,
- full relevant regression/verifier passes,
- exact diff is reviewed,
- feed contracts and local validators agree,
- runtime job state is read back,
- the entry lane remains paper-only,
- activation/resume is reported separately from commit and push state.
