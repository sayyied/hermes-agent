---
name: workspace-identity-onboarding
description: Use for human, agent, invite, and device onboarding.
version: 1.0.0
---

# Workspace Identity Onboarding

Use for self-hosted communications/collaboration products that onboard first owners, invited humans, devices, and connected AI agents.

## Core model

Keep these concepts separate in architecture, UI, authorization, documentation, and proof:

1. Human account/User — local authentication/account record.
2. Actor identity — display name and unique local handle used in messages, presence, assignments, and audit.
3. Workspace membership — role, status, and workspace authority.
4. Conversation access — channel/topic/DM/group-DM visibility and participation.
5. Invitation — one-time authority to join; not a device session.
6. Device pairing — authorizes a device for an existing identity; must not create or rename a person.
7. Agent membership — agent actor plus workspace membership.
8. Runtime/profile binding — connects an agent actor to an execution runtime without exposing runtime secrets.
9. Routing/response behavior — when and where an agent may respond; not blanket access.

If the implementation or UI conflates any of these, classify the affected product surface as PARTIAL.

## First-owner contract

An empty self-hosted server cannot know a real person's name. The first-owner UI must ask for workspace name, owner display name, and owner local handle before creating the account.

Required sequence:

1. Owner enters workspace/name/handle through the normal local first-run UI.
2. Backend atomically creates workspace, actor, local User, owner membership, and bootstrap marker.
3. Backend creates a one-time pairing capability locked to that owner actor.
4. Client asks `Pair this device as <name> in <workspace>?`.
5. Confirmation creates the first device session.

The server stores what the owner entered; it must not infer identity from a phone, OS account, device label, network identity, or agent runtime. Bootstrap should be single-use, local/loopback constrained, resumable/idempotent, and fail closed once initialized.

## Invited-human contract

New-human invitation redemption must not require a pre-existing actor ID. A token-first flow should preview safe host/workspace/inviter/role/access/expiration data, ask for display name/handle/device label, and atomically/idempotently create or link actor, User, membership, scoped grants, first device session, invite consumption, and audit.

Pair-another-device remains separate and never creates a duplicate member.

## Durable paired-device sessions

Separate the short-lived one-time pairing capability from the paired device session. The code may expire quickly; the paired session should not force periodic re-pairing merely because 30 days or another arbitrary interval elapsed.

Recommended self-hosted contract:

- active paired sessions have no scheduled expiry and remain backend-authoritative;
- logout, explicit device/session revocation or administrative expiration, membership revocation, app-data clearing, uninstall, credential loss, or authoritative database/session-record loss ends access;
- normal client/process/phone/desktop/backend restarts against the same database do not;
- future token rotation is transparent and does not repeat pairing.

Implement this in the backend contract and persistence layer, not only in Android. Prefer nullable `expires_at` over a misleading far-future date. Preserve explicit expiration as an administrative lifecycle action, secure client credential storage, hashed server storage, and actor/workspace/membership checks on authenticated requests. Existing databases need an additive migration that clears expiry only for active/pending non-revoked sessions while preserving revoked/expired state.

See `references/durable-device-session-lifecycle.md` for migration and verification detail.

## Universal agent connection

Present one plain `Connect agent` action with runtime choices such as `Hermes agent` and `Other agent`. Ask which agent to connect, permitted conversations, and response behavior.

Plain response choices:

- Only when mentioned (safe default)
- Respond automatically
- Moderate this conversation
- Observe without responding
- Do not respond

One successful operation should create/activate agent identity and membership, verify runtime binding, create roster availability, apply conversation access and routing behavior, synchronize declared capabilities without elevation, run a bounded health check, and write audit records. Do not force operators through separate Actor, Membership, ProfileBinding, Roster, and Routing screens.

Connected agents may use mentions, assignments, handoffs, claims, reviews, evidence, and routed runs where policy permits. Connection must not automatically grant every conversation, admin authority, tools, credentials, secrets, or unrestricted execution. The runtime owns its tools/skills/models/credentials; the workspace backend owns permissions, approvals, routing, rate/loop limits, and audit.

Use a provider-neutral adapter contract for non-native runtimes; do not model universality as a renamed native profile handle.

## Authorization audit

For every profile-binding, roster, membership, access, routing, device, and disconnect mutation, verify:

- explicit owner/admin or named capability permission;
- authenticated actor attribution;
- session workspace equals payload/resource workspace;
- target identity belongs to that workspace;
- grant-subset/no-privilege-escalation enforcement;
- ordinary-member denial;
- cross-workspace identifier denial;
- last-owner protection;
- appropriate session/routing revocation;
- no secrets in read models or audit payloads.

A route that only requires a valid device session is not an adequate administration boundary.

## Product-surface proof

Models, CRUD routes, migrations, read-only roster summaries, and backend tests are foundations, not complete onboarding. Require normal-entrypoint proof for:

- fresh host → owner chooses identity → pairing → authenticated client;
- invite creation → one-time delivery material → desktop/mobile redemption → chosen identity visible in roster/messages;
- additional-device pairing without duplicate identity;
- role/access edit, revocation, deactivate/remove, and retained historical attribution;
- agent discover/test/connect → automatic collaboration wiring → routed behavior → disconnect with external runtime unchanged;
- ordinary-member and cross-workspace denial;
- relevant loading, validation, offline, retry, denied, conflict, invalid/expired/revoked/used/wrong-host, pending, degraded, success, and authoritative-readback states;
- keyboard, focus, screen-reader, responsive-width, and mobile touch behavior.

When an audit invalidates a prior PASS, reopen only contradicted rows, preserve unaffected bounded evidence, recalculate denominator counts, and synchronize canonical roadmap/register/acceptance/status plus Wiki pointers. Continue the capability group without inventing a successor phase.

## Plain-language explanation rule

When a user is confused, lead with the concrete user journey before backend nouns and label **current behavior** versus **intended behavior** explicitly. Never describe a planned first-run screen as if it already exists. Use this sequence:

- You choose your name.
- The server saves it and creates your account.
- Then it creates a code for that account.
- The code lets this device act as you.

Define routing policy as `when and where the agent may respond`. Map to actor IDs, bindings, sessions, and policy records only if the user asks for technical detail. When explaining a security gap, state the practical consequence first (`an ordinary member might manage an agent when only an admin should`) and then the missing permission/workspace check.

## References

- `references/majlis-people-access-audit.md` — Majlis-specific source findings, documentation reconciliation, agent-authorization gap, and Zaha-informed UI decisions.

## Related skills

- `collaborative-identity-onboarding` substantially overlaps this skill on people, agents, invitations, and pairing; the curator should consolidate them into one class-level umbrella rather than maintaining duplicate doctrine.
- `product-surface-completeness-gate` is the broader whole-product denominator and closeout gate. Use this skill for identity/invitation/pairing/agent-onboarding semantics and journeys.
