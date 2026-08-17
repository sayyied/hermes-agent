---
name: council-development-orchestration
description: "Coordinate Council development with evidence gates."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [orchestration, council, delegation, evidence, verification]
    related_skills: [seven-profiles, council-consultation-evidence, repo-first-command-brief-orchestration, karpathy-guidelines]
---

# Council Development Orchestration Skill

Extend a product's existing continuous development workstream with shallow specialist-led delegation and candidate-bound evidence. The product's capability register and acceptance map remain authoritative. Sayeeda owns the integrated candidate; real named profiles own specialist judgment; generic workers perform bounded work; Adila retains independent veto authority.

This is not a project-management system. Do not create a new phase, packet, Kanban board, or duplicate ledger to use it.

## When to Use

Use this workflow when consequential implementation crosses domains, benefits from bounded parallel inspection, or requires attributable specialist/final-candidate review.

Use direct Sayeeda or specialist execution when work is local, sequential, or cheaper to perform than explain. Do not delegate merely because worker capacity exists.

## Prerequisites

- A Git repository with a canonical capability register and acceptance map.
- Real named Council profile access when a specialist decision is required.
- The repository-local `scripts/development_evidence.py` and v1 schema for receipt work.
- Exact candidate, mutable-path, protected-boundary, and stop-condition scope.

## How to Run

```text
python scripts/development_evidence.py capture --repo <path> --input <observations.json> [--output <receipt.json>]
python scripts/development_evidence.py validate --repo <path> --receipt <receipt.json> --acceptance-map <path>
python scripts/development_evidence.py verify-current --repo <path> --receipt <receipt.json>
```

The CLI never executes command text from a receipt. Use `templates/specialist-brief.md` and `templates/generic-worker-brief.md` for assignments.

## Quick Reference

1. Product capability register and acceptance map define the denominator.
2. Sayeeda pins repository, baseline/candidate, acceptance IDs, interfaces, mutable paths, protected boundaries, expected checks, and stop conditions.
3. Real named Council profiles may issue attributable specialist decisions only after actual profile processing is verified.
4. Generic workers never become Ada, Makeda, Amara, Lakshmi, Shifa, Adila, or Zaha by prompt label. They report observations, not named-profile or whole-product verdicts.
5. Sayeeda integrates and independently reproduces decisive checks.
6. Adila reviews independently and may veto. A veto remains active until attributable candidate-bound re-review explicitly lifts it.

Detailed profile transport and fallback evidence belongs to `seven-profiles` and `council-consultation-evidence`; do not reproduce it here.

## Procedure

### Apply the complexity gate

Add a generic worker only when at least one condition holds:

- independent searches or inspections can run in parallel;
- a narrow implementation unit has stable interfaces and non-overlapping paths;
- a long test or artifact inspection would flood the specialist's context;
- separate adversarial analysis materially improves the decision.

Default to zero or one worker per specialist. Keep one child level and no more than three concurrent children unless an explicitly approved exception already exists. Never change delegation depth, concurrency, provider, credentials, gateway, or auto-approval for this workflow.

### Pin path and interface ownership

Before parallel writes:

1. List every mutable path and exactly one current owner.
2. Identify shared schemas and interfaces.
3. Freeze or sequence shared-interface changes before dependent work.
4. Reject equal, parent/child, or otherwise overlapping mutable paths across owners.
5. Require a worker to stop when scope crosses an ownership boundary.
6. Integrate into one candidate and rerun the cross-boundary proof; parallel green branches are not integration evidence.

Use `templates/specialist-brief.md` for named-profile work and `templates/generic-worker-brief.md` for generic workers.

### Require a compact worker handoff

A generic worker returns only:

- files inspected or changed;
- findings or patch reference;
- assumptions;
- commands actually run, exit codes, and results;
- artifact references;
- unresolved risks or blockers.

The named specialist inspects worker output and reproduces decisive checks before issuing a recommendation. Worker self-report is never enough for integration or final PASS.

### Capture meaningful evidence transitions

Generate receipts only for meaningful transitions:

- `capability_checkpoint`;
- `domain_review`;
- `integration_review`;
- `veto` or `veto_lift`;
- `final_candidate_review`.

Receipts index observed proof; they do not self-certify completion. Never add `complete: true`. Bind receipts to the repository identity, dirty universe, authority-file digests, acceptance observations, commands and output digests, content-addressed artifacts, limitations, blockers, risks, decisions, and excluded external-state claims.

Default active storage is `.hermes-work/evidence/<capability-id>/<receipt-id>.json`. Keep it ignored and untracked. Promote only selected evidence into an existing project proof surface or CI artifact when that repository's contract requires it.

See `references/evidence-receipt-contract.md` for the payload contract and semantic gates. `templates/capture-input.example.json` is capture input (not a receipt); `templates/receipt.schema-valid.example.json` is a Draft 2020-12 schema-valid receipt fixture with no product-completion claim.

### Enforce candidate and veto rules

- Any code, schema, test, authority-doc, or evidence-input change creates a new candidate identity.
- Stale receipts cannot approve a changed candidate.
- Named decisions require profile plus real profile-session attribution. V1 rejects root-state B2B substring attribution until a trusted destination-profile assistant-output binding exists.
- Profile output uses exactly one `CDO_DECISION: PASS|VETO|LIFT` line. A lift also uses one `CDO_SUPERSEDES:` line containing exact predecessor receipt IDs.
- Generic-worker verdicts fail closed.
- A veto lift names every predecessor it supersedes.
- Final-candidate review carries the complete acceptance denominator, unresolved rows, and every authority-pinned acceptance-specific evidence reference.
- Required UI acceptance needs a fresh, nontrivial, claim-bound PNG and/or structured interaction result as declared; capture refuses to rebind old UI evidence to a new candidate.
- Commit, push, PR, merge, deployment, and release are separate fresh structured observed claims bound to candidate HEAD. Absence of independent proof must be an explicit exclusion, never implied.
- Dirty submodules fail closed during candidate capture; clean them or freeze them as a separately reviewed candidate before capture.

### Route material risk

Consult the relevant real named specialist for consequential architecture, security/privacy, destructive migration, finance, health, legal/reputational risk, research claims, or user-facing design. Trigger Adila for hard-to-reverse decisions, material cross-domain integration, the final candidate, and remediation of her own veto.

Adila reviews read-only against a frozen candidate or disposable copy where practical. She must not repair the candidate she judges and approve her own repair.

### Verify proportionally

1. Development loop: focused tests and smallest real integration proof after each coherent change.
2. Capability closeout: reconcile capability/acceptance rows and run relevant subsystem, regression, and UI proof once.
3. Release readiness: only at an actual release gate; do not import release-grade ceremony into ordinary development.

Fresh profile checks must prove root and named profiles resolve the intended SOUL marker and workflow skill without collisions. Do not restart gateways merely to test SOUL or skill changes.

## Pitfalls

- generic workers labeled or reported as Council members;
- overlapping writers or broad shared-worktree mutation;
- per-edit, per-tool, or per-agent receipts;
- receipts used as a second requirements/status ledger;
- schema validity described as product completion;
- specialist-local PASS treated as integrated acceptance;
- stale candidate evidence carried forward;
- Adila editing and approving the same candidate;
- changing core delegation/config before active evidence proves edge-based orchestration insufficient;
- progress meetings, acknowledgement loops, successor packets, or mandatory Kanban.

## Verification

- [ ] Complete product denominator and acceptance IDs are pinned.
- [ ] Every mutable path has one owner; overlap preflight passes.
- [ ] Generic briefs and handoffs are bounded and authority-safe.
- [ ] Named decisions have real profile/session or trace attribution.
- [ ] Focused and integration checks were independently reproduced.
- [ ] Receipt schema and semantic validation pass against current authority files.
- [ ] `verify-current` confirms the exact candidate.
- [ ] UI rows have product-surface evidence where required.
- [ ] All unresolved rows and active vetoes remain explicit.
- [ ] Adila's final decision is attributable and candidate-bound.
- [ ] Exact diff and protected boundaries are clean before commit/push.
