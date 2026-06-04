---
name: host-connected-client-skeletons
description: Build bounded mobile/desktop client skeletons that connect to an existing backend host, authenticate/pair, and render real contract primitives without creating a standalone runtime or bypassing server policy.
---

# Host-Connected Client Skeletons

Use this skill when building or reviewing Android, desktop, web, or CLI client skeletons for an existing host/runtime where the backend remains the source of truth.

This is especially relevant when clients must authenticate/pair, show connection/session state, render backend primitives, and preserve a selected design direction while avoiding direct access to privileged tools, profiles, provider tokens, or runtime internals.

## Core principle

Clients are presentation and interaction surfaces. The host owns runtime truth, authorization, agent/tool routing, schemas, and durable state.

A passing skeleton proves real contract connectivity and rendering without quietly becoming a second runtime.

## Required intake

1. Read repo truth before editing:
   - current status / roadmap / phase docs / handoff docs
   - backend routes, schemas, OpenAPI, and existing tests
   - design brief, design tokens, selected prototypes, and screenshots/contact sheets
   - client project structure and available build/test commands
2. Identify hard boundaries:
   - no standalone client runtime unless explicitly authorized
   - no direct arbitrary tool/MCP/provider invocation from clients
   - no stored provider tokens, Hermes profile internals, auth files, or credentials
   - no schema/runtime/agent-routing changes unless the phase explicitly allows them
   - preserve workspace/channel/topic/DM/session boundaries from backend contracts
3. Map UI primitives to backend contracts before writing UI code:
   - workspace
   - channel
   - topic/thread
   - message
   - activity/evidence/tool-result card
   - approval/permission card
   - connection/session/auth state

## Implementation workflow

1. Build a thin host client first.
   - REST endpoints as small typed methods.
   - Websocket/event-stream URL derivation as a dedicated method.
   - Keep auth/session material in memory unless persistence is explicitly required and threat-modeled.
   - Redact tokens in logs and visible UI.

2. Build typed client models next.
   - Mirror backend response contracts minimally.
   - Prefer explicit primitive classes/records over unstructured maps in UI code.
   - Treat unknown event types as displayable unknown cards, not crashes.

3. Build renderers around contract primitives.
   - Conversation spine: messages/topics/channels in the center flow.
   - Activity/evidence cards: structured summaries, status, source, and evidence fields.
   - Objective/task/evidence/verdict/handoff cards: durable work-state summaries from backend contracts, not transcript scraping.
   - Approval cards: server-mediated decision affordances; never direct tool calls.
   - Connection state: paired/authenticated/offline/error states must be visible.

4. Wire the visible skeleton to real backend data.
   - Avoid demo-only preview arrays unless clearly isolated as previews/tests.
   - Main app path should pair/auth/check session/list events or connect stream through existing contracts.
   - If a contract cannot be proven, document the exact blocker and do not claim PASS.

5. Add negative boundary tests.
   - Scan client source for forbidden persistence APIs if secrets must remain memory-only.
   - Scan for direct MCP/tool/provider/profile invocation strings.
   - Include tests that would fail if client auth is omitted from websocket/event-stream URLs.

6. Add platform build/test checks.
   - Android: assemble, unit tests, lint, and any source-level security tests.
   - Python desktop: compileall/import checks and renderer/API-client tests.
   - Web/Electron: typecheck, lint, build, and component/contract render tests.

7. Run independent quality review before closeout.
   - Ask specifically for boundary violations, fake/demo-only wiring, missing auth, leaked tokens, and design drift.
   - Treat review findings as blockers if they affect real contract proof or safety boundaries.

8. Update closeout docs only after verification passes.
   - Status/current phase state.
   - Phase index.
   - Phase/handoff closeout.
   - Evidence commands and known limitations/blockers.

## Verification checklist

Use the repo’s standard verification first, then add client-specific commands discovered from the actual project structure.

Minimum checks for this class of work:

- backend lints/tests still pass
- OpenAPI/schema export still succeeds if present
- global verify script still passes if present
- client compile/build passes
- client unit/source tests pass
- renderer tests cover workspace/channel/topic/message/activity/approval primitives
- websocket/session auth is covered by test or contract proof
- introduced marker scan is clean
- introduced secret scan is clean
- git diff whitespace check passes
- independent review completed and blockers resolved

## Common pitfalls

- A skeleton with pretty preview data is not a host-connected skeleton. The main path must use backend contracts or the blocker must be documented.
- Websocket/event-stream endpoints often require the same auth/session token as REST. Test this explicitly.
- Do not show token-bearing URLs in visible UI or logs. Keep them internal and redacted.
- Android network/pairing work must not run on the main thread.
- Android unit-test tasks can silently be `NO-SOURCE`; add an actual source-level or behavior test when boundary claims matter.
- Activity/tool work should render as structured cards, not raw transcript spam.
- Command affordances should be server-mediated requests/approvals, not direct tool invocation buttons.
- Do not broaden scope by changing backend runtime behavior, migrations, OpenAPI, or routing to make the client easier unless the user explicitly authorizes that expansion.

## References

- `references/majlis-phase-04-client-skeletons.md` — concrete session pattern for Android + Python desktop host-connected skeletons, including review findings and boundary tests.
- `references/majlis-phase-05-policy-gateway.md` — concrete pattern for moving from host-connected skeletons to guarded, backend-mediated command affordances with runtime-session context checks, approval-required tool routing, audit proof, and client thinness scans.
- `references/majlis-phase-06-command-center-clients.md` — concrete pattern for adding command-center objective/task/evidence/verdict/handoff card rendering while preserving backend-owned state, context scoping, and no direct arbitrary tool/MCP client surface.