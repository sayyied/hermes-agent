---
name: ui-god-contract
description: "Use when building or reviewing high-stakes web/UI work with a goal, product source of truth, scoped craft references, absolute rules, a triple quality bar, and an independent verifier loop. Requires designer-grade craft, usable and accessible UX, product-surface completeness, responsive behavior, and exercised browser/runtime evidence before PASS."
version: 1.1.0
author: Makeda / Sayeeda / Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [ui, ux, accessibility, responsive-design, web-design, design-system, tokens, verification, product-completeness, style-bible, agent-contract]
    related_skills: [web-design-artifacts, popular-web-designs, design-md, product-surface-completeness-gate, sketch, claude-design, browser-harness-setup]
---

# UI God Contract

## Overview

Operating contract for high-quality web/UI work. Adapted from the agentic “goal → house rules → hard bar → external verifier → loop” pattern and hardened for real product delivery.

This is **not** the red-teaming `godmode` jailbreak skill.

Most AI UI fails through five modes:

1. vibe design with no product authority;
2. template sludge that imitates familiar SaaS shapes;
3. visual polish without usable task flow;
4. incomplete or unreachable product states;
5. builder self-certification without exercised evidence.

For recurring toy-like, generic, drag-and-drop, coupon-like, or decoration-heavy failures, load `references/anti-fisher-price-visual-gate.md` before proposing a visual direction.

This skill forces:

1. a clear product goal and primary user task;
2. a locked product source of truth;
3. no more than three dimension-scoped craft references;
4. absolute house rules;
5. a **triple bar**: designer-grade, UX/accessibility, and product-surface complete;
6. an independent verifier that the builder cannot overrule;
7. real browser/runtime proof across defined viewports and states before PASS.

## When to Use

Use for:

- landing pages, marketing sites, shops, dashboards, workbenches, and redesigns;
- “agency-grade,” “premium,” “not AI-slop,” or high-stakes visual work;
- product UI where task completion, recovery, and accessibility matter;
- multi-agent UI work where a separate verifier must grade the real result.

Do not use for:

- jailbreak or safety-bypass requests;
- pure backend/API work with no UI surface;
- tiny CSS edits with no design, usability, accessibility, or responsive decision at stake.

## Decision Table

| Need | Skill |
|---|---|
| Full UI/UX contract | `ui-god-contract` |
| Build a local high-fidelity artifact | `web-design-artifacts` |
| Borrow a known design vocabulary | `popular-web-designs` |
| Formal DESIGN.md, token export, or WCAG lint | `design-md` |
| Product surfaces and missing-feature denominator | `product-surface-completeness-gate` |
| Fast throwaway variants | `sketch` |

## Visual Authority and Reference Intake

### Non-negotiable hierarchy

**The product defines identity. References raise the craft ceiling.**

Resolve authority in this order and stop at the first sufficient source:

1. **Product repository:** identity, copy, approved assets, tokens, constraints, rejected patterns.
2. **Product DESIGN.md/token system:** formal visual primitives and semantic roles.
3. **User-stated locks:** explicit palette, content, behavior, and must-not-restore rules.
4. **External references:** optional craft examples for specific dimensions only.

If the hierarchy conflicts, product truth and user locks win. Never let an admired site silently replace product identity.

### Product repository inspection

Before inventing a look, search and read:

| What | Typical sources |
|---|---|
| Design tokens | `DESIGN.md`, `tokens.json`, `tokens.css`, DTCG JSON |
| CSS variables | `:root { --* }`, `globals.css`, `theme.css`, `variables.css` |
| Tailwind theme | `tailwind.config.*`, theme extensions |
| Components | `components/ui/*`, design-system packages |
| Brand locks | README/docs, copy decks, brand guides, accepted/rejected screenshots |
| Existing product | routes, layouts, current pages, state models, screenshots |

Done means exact source paths and concrete values can be named. If tokens exist, lift them; do not invent a competing palette unless redesign authority is explicit.

### Reference input contract

External references are optional: **0–3 maximum**. They are not “three popular GitHub repositories.” Each must have a defined job.

```text
PRODUCT: <canonical repo path or product URL; “none yet” only for greenfield>
TASK: <specific surface, flow, or redesign scope>

REF 1: <URL> — steal: <one or two dimensions> — do not steal: <identity boundary>
REF 2: <URL> — steal: <one or two dimensions> — do not steal: <identity boundary>
REF 3: <URL> — steal: <one or two dimensions> — do not steal: <identity boundary>

LOCKS:
- <approved palette/type/assets/copy>
- <required product behavior>
- <banned patterns>
- <rejected surfaces that must not return>
```

Good reference mix:

- one or two craft/marketing sites for hierarchy, pacing, typography, or motion;
- optionally one component/design-system source for interaction states and accessibility mechanics;
- never more references than the team can reconcile into one coherent product language.

A product repo with zero external references is valid. External references without a product source constitute greenfield taste invention and must be labeled as such.

### Style-bible extraction

Extract principles, not skins:

```text
STYLE BIBLE
- Source and dimension studied:
- Mood:
- Motion posture:
- Typography hierarchy:
- Layout rhythm and density:
- Component/state treatment:
- Interaction feedback:
- What to borrow:
- What not to borrow:
- Product tokens/locks that override this reference:
```

One line per property is enough. Do not copy proprietary brand identity, assets, copy, or distinctive composition wholesale.

## The Contract Template

Fill this before a major build:

```text
UI GOD CONTRACT
Project: <name>
Artifact: <landing | shop | dashboard | prototype | repo UI>
Audience: <who>
Primary user task: <job the user must complete>
Primary action: <single dominant CTA/action>

GOAL:
<outcome for the user, not implementation steps>

SOURCE OF TRUTH:
- Product path/URL:
- Mode: repo-tokens | design-md | style-bible | hybrid
- Exact token/brand paths:
- Approved external refs and dimension-scoped borrowing:
- Locked brand/product rules:

HOUSE RULES:
- no template hero plus three feature cards by default
- no stock gradient, glassmorphism, or generic SaaS sludge by default
- no fake metrics, testimonials, placeholder claims, or unsupported buyer promises
- every section earns its scroll
- motion clarifies state or story and respects reduced motion
- no new dependency without a product/engineering reason
- irreversible actions remain behind explicit human approval
- every “done” claim has evidence checkable in under a minute
- <project-specific bans>

TRIPLE BAR — all required for PASS:
A. DESIGNER BAR
- a working designer cannot immediately dismiss the result as AI template work
- hierarchy, typography, spacing, composition, and motion are coherent

B. UX + ACCESSIBILITY BAR
- a first-time target user can understand and complete the primary task without coaching
- navigation and information order match the user’s decision path
- keyboard, focus, semantics, labels, contrast, reflow, touch targets, reduced motion,
  feedback, validation, and recovery meet the applicable standard

C. PRODUCT BAR
- every in-scope surface and state is present, reachable, connected to real authority,
  and exercised: loading, empty, error, success, blocked/degraded, and recovery where relevant

RESPONSIVE DEFAULT:
- responsive behavior is in scope unless explicitly excluded with a reason
- define required viewports before building

BUILDER DUTIES:
- implement against goal, source, references, locks, and the triple bar
- run development checks, but never issue the final verdict
- report gaps honestly

VERIFIER DUTIES:
- fresh context and independent agent/session
- inspect real files plus browser/runtime output
- grade only against the contract and evidence
- list the biggest user-facing gap first
- verdict: PASS | PARTIAL | FAIL
- the builder cannot overrule or replace this verdict with a self-check

PROOF REQUIRED:
- exact artifact/build/commit identity where applicable
- defined viewport matrix
- defined state/route matrix
- browser or launched-runtime evidence
- keyboard and focus-path evidence
- interaction and recovery evidence
- console/network errors checked for the primary path
- screenshots are representative, not hero-only glamour shots
- remaining gaps or explicit approved exclusions

HUMAN GATE:
- approval before public release, publishing, payment, destructive action, or irreversible deployment
```

## Triple-Bar Acceptance Criteria

### A. Designer bar

Verify:

- clear visual hierarchy and one dominant action;
- intentional typography, spacing rhythm, density, and alignment;
- product-specific composition rather than a stock template silhouette;
- reference mechanics are visible without reference identity takeover;
- motion communicates state, causality, or story rather than decoration;
- no unsupported claims, fake social proof, filler sections, or decorative chrome that competes with the user’s task.

### B. UX and accessibility bar

#### Task usability

- A first-time target user can identify where they are, what matters, and what to do next.
- The primary task can be completed without hidden knowledge or verbal coaching.
- Information appears in decision order, not implementation order.
- Controls use visible affordances and honest labels.
- Destructive or high-consequence actions communicate impact and require suitable confirmation.
- Errors explain what happened, preserve user input where safe, and provide a recovery path.
- Success feedback confirms the result and the next meaningful action.

#### Accessibility baseline

Unless the product explicitly requires a stricter standard, target WCAG 2.2 AA where applicable:

- semantic landmarks, heading order, control roles, names, and relationships;
- complete keyboard access with logical focus order and visible focus;
- modal focus trap, initial focus, Escape handling, and focus return where applicable;
- text and non-text contrast, including focus and disabled/selected states;
- 200% zoom and narrow-width reflow without lost content or two-dimensional scrolling except where essential;
- touch targets appropriate for the platform, with no tightly packed accidental actions;
- labels are not replaced by placeholders;
- status, validation, cart, upload, and asynchronous updates use appropriate live announcements;
- images have purposeful alternatives; decorative images are ignored by assistive technology;
- motion respects `prefers-reduced-motion`; no essential meaning depends only on motion;
- color is never the only carrier of status or validation;
- language, locale, text expansion, and RTL are checked when applicable.

Automated accessibility scans are supporting evidence, not a substitute for keyboard and task-path verification.

### C. Product bar

Create or inspect a surface/state matrix:

| Route/surface | Primary action | Loading | Empty | Error | Success | Blocked/degraded | Recovery | Authority path | Proof |
|---|---|---|---|---|---|---|---|---|---|

A static label, fixture, screenshot, CLI route, or self-authored PASS flag does not close a user-facing row. Exercise the normal entrypoint and defining interaction.

## Responsive Default and Viewport Matrix

Responsive behavior is presumed in scope for web UI unless the contract explicitly excludes it.

Define a minimum matrix appropriate to the product, for example:

| Class | Example width | What to inspect |
|---|---:|---|
| Narrow phone | 320–360 px | reflow, touch targets, no clipping |
| Standard phone | 390–430 px | primary flow and overlays |
| Tablet/narrow desktop | 768–1024 px | layout transition and navigation |
| Desktop | 1280–1440 px | hierarchy, density, max-width behavior |
| Wide desktop | 1600+ px when relevant | line length, empty space, stretched components |

At each required viewport verify navigation, overlays, forms, long content, dynamic states, focus visibility, sticky/fixed elements, and horizontal overflow. “Mobile-ish” is not evidence.

## Evidence Contract

Evidence must be bound to the exact candidate being graded.

Record where applicable:

- artifact path, URL, build ID, commit/HEAD, and manifest/hash;
- browser/runtime and viewport;
- route, state, test data, and action exercised;
- expected versus observed result;
- screenshot or trace path;
- console/network/accessibility findings;
- verifier identity/session and verdict.

Minimum visual evidence is not one flattering screenshot. It must include:

1. representative desktop and phone views;
2. primary task start and completion;
3. at least one meaningful failure/recovery state when relevant;
4. overlay/menu/form behavior when present;
5. long-content or stress state when layout risk exists.

Candidate identity is immutable for a verdict: changes after review invalidate PASS until the independent verifier rechecks the changed candidate.

## Workflow

1. **Frame the claim:** goal, audience, primary task, primary action, and stakes.
2. **Resolve product truth:** inspect repo tokens, components, assets, copy, routes, states, and rejected directions.
3. **Classify references:** 0–3 dimension-scoped sources with “borrow” and “do not borrow.”
4. **Write the contract:** absolute rules, triple bar, viewports, state matrix, and proof requirements.
5. **Build:** use the source of truth; do not improvise a competing identity.
6. **Development checks:** builder exercises the flow and fixes obvious defects but does not final-grade.
7. **Independent verification:** fresh context inspects the exact candidate and returns PASS, PARTIAL, or FAIL.
8. **Close the biggest gap:** fix the highest-impact user-facing failure, not a spray of cosmetics.
9. **Re-verify changed candidate:** prior PASS does not transfer across changes.
10. **Human gate:** obtain approval before public, monetary, destructive, or irreversible action.

## Independent Verifier Prompt

```text
You are the independent verifier, not the builder. You have no authority to excuse missing proof.
Grade the exact candidate against the UI God Contract’s three bars.

Inspect real files and exercised browser/runtime output. Do not accept builder self-claims,
checklists, screenshot-only glamour proof, static state labels, or a previous verdict bound to a
different candidate.

Return:
1. Candidate identity inspected
2. Verdict: PASS | PARTIAL | FAIL
3. Biggest user-facing gap first
4. Designer-bar findings
5. UX/accessibility findings, including primary-task, keyboard, focus, feedback, and recovery
6. Product-surface/state findings
7. Responsive viewport findings
8. Evidence checked and evidence missing
9. House-rule violations
10. Required repairs before re-review
```

A builder self-check may guide development but **cannot** issue, substitute for, or upgrade the final verdict.

## Naming Hygiene

| Term | Meaning |
|---|---|
| UI God Contract | This UI/UX quality and verification contract |
| `godmode` skill | Unrelated jailbreak/safety-bypass tooling |
| Product source of truth | Identity, constraints, copy, tokens, routes, states |
| Style bible | Dimension-scoped art direction extracted from references |
| Design tokens | Machine-readable visual primitives |
| Triple bar | Designer + UX/accessibility + product completeness |

Never enable jailbreak `godmode` because a UI post says “GOD-MODE.”

## Common Pitfalls

1. Treating three references as mandatory rather than optional and scoped.
2. Letting external taste replace product identity or approved locks.
3. Inventing a palette while repository tokens already exist.
4. Copying a reference skin instead of borrowing a mechanic.
5. Builder self-PASS or using an adversarial self-check as the final verifier.
6. Visual PASS with unusable navigation, weak recovery, or inaccessible controls.
7. Automated accessibility score treated as full accessibility proof.
8. Desktop and one arbitrary “mobile-ish” screenshot treated as responsive proof.
9. Hero-only screenshots while forms, menus, errors, and long content remain untested.
10. Existence-only proof: file, route, fixture, or label exists but the real interaction is unreachable.
11. Aesthetic polish used to hide missing loading, empty, error, success, blocked, or recovery states.
12. Verdict reused after candidate files, build, commit, or manifest changed.
13. Decorative motion that ignores reduced-motion or obscures state.
14. Walking away from a long loop without evidence gates or human approval for irreversible actions.

## Verification Checklist

- [ ] Product source of truth and exact paths identified.
- [ ] External references limited to 0–3 and dimension-scoped.
- [ ] Every reference records what to borrow and what not to borrow.
- [ ] Goal, audience, primary task, and primary action are explicit.
- [ ] House rules are absolute and product-specific.
- [ ] Designer bar is testable.
- [ ] First-time-user task path is exercised.
- [ ] Navigation, feedback, validation, success, error, and recovery are checked.
- [ ] Keyboard path, focus visibility/order, semantics, labels, contrast, reflow, touch targets, reduced motion, and live updates are checked where applicable.
- [ ] Product surface/state matrix is complete and exercised through normal entrypoints.
- [ ] Responsive viewport matrix is defined and inspected.
- [ ] Evidence is bound to exact artifact/build/HEAD/manifest identity.
- [ ] Screenshots cover representative flows and states, not only the hero.
- [ ] Console/network findings are checked for the primary path.
- [ ] Independent fresh-context verifier issued the final verdict.
- [ ] Any changed candidate was re-reviewed.
- [ ] Remaining gaps or approved exclusions are explicit.
- [ ] No public, monetary, destructive, or irreversible action occurred without human approval.

## One-Shot Recipe

For “redesign this so it does not look AI-generated”:

1. Read the product repo and enumerate exact identity/tokens/locks.
2. Accept 0–3 references, each with scoped borrowing and identity boundaries.
3. Define the primary user task and three testable bars.
4. Define required routes/states and viewport matrix.
5. Build the artifact.
6. Exercise primary task, keyboard/focus, failure/recovery, responsive views, and console/network behavior.
7. Send the exact candidate to a fresh independent verifier.
8. Fix the largest user-facing gap and re-verify.
9. Report artifact identity, verdict, evidence, and remaining gaps.
10. Stop before public deployment until the human gate is cleared.
