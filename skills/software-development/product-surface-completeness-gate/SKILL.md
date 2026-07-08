---
name: product-surface-completeness-gate
description: Mandatory no-missing-UI/no-missing-feature gate for product/app phase planning and closeout. Use when a build, phase, lane, Kanban card, or closeout involves user-facing product capability, UI/client work, dashboards, workbenches, mobile/desktop/browser surfaces, or repeated feature-omission drift.
version: 1.0.0
author: Sayeeda
tags: [product-completeness, ui, closeout, verification, anti-drift]
---

# Product Surface Completeness Gate

## References

- `references/planning-is-development-repo-wiki-scope.md` — session-derived planning hardening: planned phase features are committed development scope only when anchored in repo source-of-truth docs and mirrored/indexed in Wiki when present; prevents wishlist/possible-feature drift.

## Trigger

Load this before planning, implementing, reviewing, or closing any product/app lane with user-facing surfaces, UI/client behavior, dashboard/workbench screens, mobile/desktop/browser flows, or when Travis flags missing features after multiple phases.

## Core rule

Planning is development, not wishlist management. Planned features are binding implementation scope only when they are written into canonical repo docs and, when a project Wiki exists, mirrored or indexed there as committed development scope.

Product completion is judged against the original product target plus active phase docs, not against the narrowest packet that happened to be executed.

When a product plan includes borrowed/external repo ideas, reference tools, adapter candidates, or ecosystem inspiration, preserve those mappings explicitly in repo source-of-truth docs and wiki/index pointers. Borrowed-feature registers are provenance/governance artifacts, not completion proof; the Product Surface Coverage Matrix must still map each borrowed/custom feature to a reachable product surface, backend/API path, proof artifact, and remaining gap.

Before saying `PASS`, `ready`, `complete`, `closed`, or preparing a successor phase, create or inspect a Product Surface Coverage Matrix. Every in-scope user-facing feature, screen, flow, command, interaction, and required loading/empty/error/success state must map to:

- canonical repo doc path and section
- Wiki page or explicit `NO_WIKI_FOR_PROJECT` / `WIKI_SYNC_DEFERRED_WITH_REASON`
- source requirement / product promise
- current inclusion status
- implementation path
- backend/API/runtime authority path
- UI/client route/component/screen path when user-facing
- direct proof command and artifact
- verification result
- remaining gap or Travis-approved defer/remove reason

If any required row is missing, scaffolded, unreachable, static-only, CLI-only when UI is required, not connected to backend authority, or unverified, the status is `PARTIAL/BLOCKED`, not product PASS.

## Proof hierarchy

Use proof that matches the promised surface:

- UI/client capability → browser/device/emulator/screenshot/DOM-interaction proof plus state coverage.
- Backend/API capability → service/API/CLI invocation with real local input plus tests.
- Static presentation contract → deterministic DOM/static render artifact, labeled `STATIC UI CONTRACT PASS`, not product runtime PASS.
- Prep/foundation → docs/verifier/ledger proof, labeled `FOUNDATION/PREP ONLY`.

A green verifier, run ledger, proof doc, CLI smoke, API route, or static DOM artifact is not enough for a UI/client claim.

## Closeout stop conditions

Stop or report PARTIAL when:

- planned features exist only in chat, Kanban, brainstorm notes, wishlist/possible-feature language, or an unmirrored Wiki page without repo source-of-truth anchoring;
- source-of-truth docs promise UI/client/user-facing capability but only CLI/backend/static proof exists;
- phase closeout or successor packet omits known required screens/features;
- acceptance map follows a narrowed lane while original product goals remain unclassified;
- final report lacks `Remaining user-facing product gaps:` while gaps exist;
- successor packet relabels missing implementation as readiness.

## Required final-report language

If any user-facing product surface remains missing or unproved, include:

`Remaining user-facing product gaps:`

Then list concrete missing screens/flows/states/features. Do not bury this under caveats.

## Authorization resolver

Documented phase docs, handoff packets, capability ledgers, and acceptance maps authorize ordinary repo implementation for the features they contain. Older exact-authorization wording cannot downgrade documented ordinary implementation into prep-only work. Exact authorization remains required only for new scope, destructive actions, credentials/providers/gateways/cron/systemd/autostart, public/release/publishing, external commitments, live private-data use beyond scope, or similarly high-risk side effects.

## Successor-packet boundary

A successor arsenal, prompt, command brief, run ledger, verifier anchor, or next-lane packet cannot improve the status of the implementation just completed. Report implementation verdict and successor-prep verdict separately. The successor packet must inherit explicit gaps from the Product Surface Coverage Matrix.
