# Development Evidence Receipt v1 Contract

## Authority

A receipt indexes proof against a product's existing capability register and acceptance map. It is not a requirements source or self-attestation mechanism.

## Capture Input

The input JSON supplies the transition being observed: `receipt_type`, fixed `created_at`, task/capability/acceptance IDs, actor and contributor attribution, authority paths, surfaces, observations, commands, artifacts, limitations, blockers, risks, decision, excluded claims, and optional final denominator. It may supply `repository_base_ref` as a Git ref.

Capture does not trust repository identity or authority digests from the input. It resolves the Git top level, base/head/tree, complete dirty status, file hashes, candidate ID, and authority-file SHA-256 values directly.

`created_at` belongs to the observed transition and must be supplied. This keeps repeated capture of the same input/repository state byte-deterministic rather than inserting wall-clock entropy.

## Candidate Identity

Candidate identity binds:

- resolved base commit;
- current HEAD commit;
- HEAD tree;
- canonical sorted dirty entries, including modified, deleted, renamed/copied, and untracked paths;
- index mode/object/stage identity plus worktree kind, mode, regular-file/symlink digest, link target, and submodule HEAD/dirty digest where applicable.

The receipt ID is SHA-256 of canonical JSON excluding only `receipt_id`. Any evidence, timestamp, attribution, authority digest, or candidate change creates a new ID.

## Semantic Gates

Validation fails when:

- passing observations lack resolvable, content-addressed evidence or cite failed commands;
- observations are outside receipt acceptance IDs;
- capability/acceptance IDs are absent from the current authority files;
- authority content differs from captured digests;
- mutable path scopes overlap across contributors;
- a named-profile verdict lacks profile plus a real profile-session attribution; v1 rejects root `b2b_state_db` substring attribution until Hermes exposes a trusted destination-profile assistant-output binding;
- actual profile processing lacks exactly one `CDO_DECISION: PASS|VETO|LIFT` line, or a lift's exact `CDO_SUPERSEDES` set differs from the receipt;
- a generic worker issues a domain/final verdict;
- integration/final review lacks direct command or artifact evidence;
- a veto lift omits predecessor receipt IDs;
- final review omits any canonical acceptance observation, duplicates a row, mislinks an acceptance row to an absent capability, mismatches the full denominator, omits an authority-pinned `REQUIRED_EVIDENCE_POLICY` reference, or omits a registered verdict predecessor;
- a final PASS has any observation other than `final_candidate_pass`, contradicts the derived unresolved set, retains blockers/risks, or retains an active veto;
- a canonical `REQUIRED_VETO_RECEIPT` is absent from the content-addressed review registry, or a stale-candidate lift is used to close the current candidate;
- a required UI row lacks a fresh, nontrivial, fully validated PNG or separately structured interaction record bound before capture to candidate, acceptance ID, surface, state, and capture time;
- commit/push/PR/merge/deployment/release is duplicated, both observed and excluded, unstructured, failed, stale, claim-inappropriate, candidate-head-unbound, or value-mismatched;
- the canonical receipt ID or current repository/authority identity differs.

Schema validation uses Draft 2020-12 and fails closed on unknown properties, including `complete`.

## Evidence Types

Use the narrowest truthful type: source, test, CLI, API, backend, static, browser, screenshot, interaction, mobile, desktop, trace, profile session, artifact, or human observation. Receipts are indexes, not self-attesting proof. Every `command:<id>`, `artifact:<id>`, and `attribution:<id>` reference must resolve to a content-addressed record. Capture hashes command outputs, artifacts, attribution summaries, and predecessor receipts from real files; validation re-hashes them and rejects drift. A passing observation cannot cite a failed command. Named-profile decisions resolve the claimed profile session against that profile's read-only state database and parse assistant-role output only; v1 fails closed for B2B root-state attribution because request/tool text cannot establish destination-profile authority. Final review revalidates registered verdict attribution, binds to the deterministic `.hermes-work/evidence` receipt-registry digest, requires every applicable registered verdict as a predecessor, requires authority-pinned veto IDs, canonical `REQUIRED_FINAL_DECISION` pairs, and one acceptance-specific `REQUIRED_EVIDENCE_POLICY` per governed row, and closes vetoes only through an exact same-profile lift on the current candidate. Those authority markers make the current-candidate review denominator deletion-evident even if a local receipt is removed before final capture. Authority-pinned pre-v1 vetoes use their exact candidate-bound JSON decision line for compatibility; new verdicts use `CDO_DECISION` and `CDO_SUPERSEDES` exclusively.

UI proof accepts a strict, fully checked non-interlaced PNG subset containing only core IHDR/PLTE/IDAT/IEND chunks; malformed order, palette semantics, filters, compressed scanlines, CRCs, unknown/ancillary chunks, images below 16×16, and uniform placeholder pixels fail closed. UI timestamps must be within 24 hours of receipt creation and no more than five minutes in the future. Capture refuses to stamp or overwrite candidate identity on UI/attribution evidence: callers must supply the exact current candidate before capture. Interaction JSON requires nonempty surface/action/time values plus `observed_result` with exact `status`, `expected`, and `actual` fields; passing rows require `status=passed`. One modality label cannot satisfy both classes. External-state proof uses claim-specific structured JSON fields, candidate-head identity, enumerated state values, URLs, and a fresh `observed_at` rather than substring matching arbitrary successful output. Push/PR/merge bind their head/commit to candidate HEAD; deployment/release bind `source_commit`. An observed failed/draft state proves that exact state exists; it does not imply success.

Candidate identity binds tracked, staged, untracked, mode, symlink, and ordinary-file bytes. Dirty submodules are rejected rather than represented by path-only porcelain status; clean submodules bind their commit identity.

## Storage and Churn

Active receipts default to `.hermes-work/evidence/<capability-id>/<receipt-id>.json`, outside tracked source. Do not commit every receipt. Selectively preserve a receipt only when an existing project proof contract or CI artifact requires it.

## Security and Side Effects

- no network access;
- no command execution from receipt content;
- no secrets or raw private content;
- validation and current-state verification are read-only;
- capture writes only the explicitly requested output or ignored default evidence root;
- no config, provider, credential, gateway, permission, cron, systemd, autostart, deployment, or release mutation.
