---
name: collaborative-identity-onboarding
description: Use for people, agents, invites, and device pairing.
version: 1.0.0
author: Sayeeda
license: MIT
tags: [identity, onboarding, membership, invitations, agents, device-pairing, self-hosted, product-completeness]
---

# Collaborative Identity Onboarding

## Purpose

Design and audit complete People & Access capability for collaborative, self-hosted, multi-user, human-agent, messaging, and workspace products.

Use when a product claims any combination of:

- human accounts or actors;
- agents/bots as workspace members;
- team/workspace roles;
- invitations;
- channels, topics, DMs, or group DMs;
- desktop/mobile device pairing;
- external agent runtime/profile bindings;
- self-hosted identity without a central SaaS account service.

This skill prevents a recurring failure: broad backend models/routes/tests and read-only roster summaries being labeled product-complete while a first-time operator cannot add, invite, connect, manage, or remove anyone through normal UI.

## Required conceptual separation

Audit and explain these as distinct objects and lifecycle operations:

1. Human account/User record — local authentication/account authority.
2. Human or agent Actor — visible identity used for messages, presence, assignments, and audit.
3. Workspace/team membership — role, status, and scoped access.
4. Channel/topic access — conversation grants/restrictions.
5. DM/group-DM participation — selected actor membership in a conversation.
6. Agent runtime/profile binding — connects an existing external runtime; not a human role.
7. Invitation — one-time grant that may create/link identity and membership.
8. Device pairing/session — authorizes a device for an existing identity; pairing must not silently create a person.

A list route, migration, or test for each concept is not a complete user journey.

## Source-tracing workflow

Before making a categorical claim:

1. Trace persistence: models, migrations, ownership, expiry, revocation, restore, and last-owner behavior.
2. Trace backend mutations: create, preview, redeem/accept, edit, deactivate/remove/disconnect, idempotency, audit.
3. Trace production clients: buttons, forms, controllers, API-client mutation methods, and normal entrypoints—not only roster cards, counts, summaries, fixtures, or instrumentation setup.
4. Trace first-run and recovery operations: initial owner identity, invitation delivery, lost-device recovery, additional devices, database restore/replacement, and external-agent boundaries.
5. Classify current product state explicitly: UI-complete, API-only, bootstrap/configuration-only, partially implemented, or absent.

Search nouns and verbs separately. A repo may contain `invite`, `member`, and `actor` extensively while exposing no usable invitation or member-management action.

## Local username/handle rule

For self-hosted systems, define whether a handle is local to one host or globally registered. Do not infer identity from a phone account, device label, email provider, desktop OS account, or external agent profile.

Recommended default:

- First owner chooses display name and local handle during local host setup.
- Newly invited human chooses or confirms them during invitation redemption.
- Pairing another device confirms the existing identity (`Pair this device as <name>?`) and never asks for a new username.
- The backend session resolves to the actor identity shown in messages and audit.

If owner identity exists only through bootstrap API/configuration, first-owner product UI remains missing even when device pairing works.

## Universal People & Access UI

Prefer one dedicated destination:

- Members — one mixed human/agent list with Person and Agent as secondary labels.
- Invitations — pending first; accepted/expired/revoked history behind disclosure.
- Devices — clearly attributed to people.
- Primary action: Add member → Invite a person | Connect an agent.

Keep implementation nouns out of ordinary UI: Actor, WorkspaceMember, profile-binding IDs, UUIDs, provider enums, capability JSON, credential references, and runtime paths.

Make one integration first-class without making it universal identity. The collaborative app should own membership, access, routing policy, sessions, and audit; an external runtime such as Hermes should retain its credentials, model, memory, skills, tools, and execution. Disconnecting an agent from the app must not delete or modify its external profile.

## Invitation and pairing contracts

For open self-hosted onboarding, prefer token-first invitation preview and atomic/idempotent redemption. Redemption should validate host/workspace/inviter/role/access/expiration; create or link User + human Actor + membership; establish the first device session when appropriate; consume the invitation once; and audit the result.

A new-human invitation should not require a pre-existing actor ID unless the product explicitly supports only pre-provisioned accounts.

Keep consequences distinct:

- revoke invitation;
- revoke device;
- deactivate/reactivate membership;
- remove human from workspace;
- disconnect agent.

Do not collapse these into ambiguous Delete controls.

## Completion gate

Backend/API/static/read-only evidence cannot close a People & Access row. Require normal-entrypoint proof for:

1. Fresh host → owner chooses name/handle → authenticated product opens.
2. Owner creates invitation → token/link/QR presented safely.
3. New person redeems on every required client → identity, membership, access, and first session read back authoritatively.
4. Existing person pairs another device without creating another member.
5. Agent discovery/manual connection, response/access policy, and disconnection with external runtime unchanged.
6. Role/access editing, last-owner protection, invitation/device/member lifecycle, audit, and restart/restore.
7. Applicable loading, empty, validation, offline, denied, invalid/expired/revoked/used token, conflict/retry, degraded-agent, success, and recovery states.
8. Keyboard, focus, reflow, touch, labels, semantics, and live-update accessibility.

## Truth correction after an overclaim

When source tracing disproves a previous PASS:

1. Reopen only the affected capability rows as PARTIAL.
2. Recalculate counts mechanically.
3. Reconcile canonical plan, register, acceptance map, current status, root README/roadmap, and repo-local Wiki orientation.
4. Update executable documentation verifiers so they assert the new disposition set rather than stale counts.
5. Preserve unaffected bounded evidence; do not rerun broad suites for documentation-only truth correction.
6. Run link/contradiction scans, verifier syntax/tests, and diff validation.

The acceptance standard is uncoached first-time task completion through the normal product entrypoint—not equivalent API calls performed by a developer.

## Supporting detail

- `references/people-access-audit-and-truth-reconciliation.md` — worked generic pattern for tracing identity/pairing, designing universal human/agent onboarding, consulting a real design profile, reopening overclaimed capability rows, and synchronizing canonical repo/Wiki truth.

## Related skills and overlap

- `product-surface-completeness-gate` overlaps on the general no-missing-UI rule; this skill specializes it for identity, membership, invitations, agents, and paired devices.
- `ui-god-contract` governs broader visual/UX quality and exact-candidate UI verification.
- `council-consultation-evidence` governs attributable named-profile design/review consultation.

If the curator later adopts and consolidates the protected `product-surface-completeness-gate`, merge this specialized gate under that class-level umbrella rather than maintaining duplicate doctrine.