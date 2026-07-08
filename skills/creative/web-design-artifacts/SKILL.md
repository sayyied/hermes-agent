---
name: web-design-artifacts
description: "Design high-fidelity web artifacts: landing pages, prototypes, decks, component labs, and visual option boards."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [design, web-design, html, prototype, ux, ui, creative, artifact, deck, motion, design-system]
    related_skills: [design-md, popular-web-designs, excalidraw, architecture-diagram, sketch, browser-harness-setup]
---

# Web Design Artifacts

Use this skill when the user asks for high-fidelity web or product design work in a CLI/API agent environment: landing pages, prototypes, decks, component labs, visual option boards, motion studies, redesigns, or design-system previews.

This skill is independent of Claude Code, Claude subscriptions, Figma, or any hosted design product. Default deliverable is a local, complete, inspectable web artifact — usually HTML/CSS/JS — verified with available local tools.

## Related design skills

- `popular-web-designs`: real-world visual vocabularies and token sets from 54 sites. Use for stylistic references like Stripe, Linear, Apple, BMW, Vercel, Notion, etc.
- `design-md`: formal design-token/spec authoring, contrast checks, token export.
- `sketch`: quick throwaway HTML mockups, usually 2-3 variants.
- `excalidraw`: wireframes, flows, diagrams.
- `browser-harness-setup`: browser control and visual QA.
- `android-premium-ui-design-gate`: mobile/Android-specific premium UI gate.

## Decision table

| Need | Skill |
|---|---|
| Process + taste for a one-off web artifact | `web-design-artifacts` |
| Known-brand visual vocabulary | `popular-web-designs` + this skill |
| Machine-readable design tokens/spec | `design-md` |
| Fast rough alternatives | `sketch` |
| Flows/wireframes/diagrams | `excalidraw` |
| Visual/browser verification | Browser Harness |

## Core workflow

1. Understand the brief: what is being designed, who it is for, final artifact, and locked constraints.
2. Gather context before designing: existing repo/source files, current screenshots/site, brand docs/assets, prior mockups, product copy, competitor/reference models, tokens/global CSS/components.
3. Define the design system: color, type, spacing/rhythm, radii/surfaces/shadows, motion posture, component treatment, interaction rules.
4. Choose the artifact format: static comparison, clickable prototype, fixed HTML deck, component lab, motion study, or repo implementation.
5. Build: prefer self-contained local HTML for explorations; use semantic HTML, CSS variables, grid/flex, responsive behavior, focus states, and `prefers-reduced-motion`.
6. Verify: file exists, syntax/static checks where possible, browser open, console check, primary desktop and mobile-ish viewport inspection when visual fidelity matters.
7. Report briefly: artifact path, contents, verification, caveats, next decision.

## Context-first rule

Good high-fidelity design does not start from vibes. If a repo exists, inspect the actual UI source before inventing UI:

- theme/token files
- global stylesheets
- layout scaffolds
- component files
- route/page files
- images/assets
- existing copy

The file tree is only the menu. Read the files that define the visual vocabulary before designing.

## Competitor-informed ecommerce mockups

For premium ecommerce/product-site redesigns informed by competitors, use the workflow in `references/competitor-informed-ecommerce-mockups.md`: research competitors for layout mechanics, build 2-3 serious stance-based local HTML variants, preserve desktop/mobile screenshot evidence, and end with an opinionated base/hybrid recommendation.

For static commerce redesigns that must become a real site, also use `references/static-commerce-redesign-planning.md`: inventory current copy/legal/product/integration content, decide naming/product-state schema, avoid production mockup language, and create a surface coverage plan before replacing the live page or wiring Shopify/Klaviyo.

## Variation rules

When exploring, default to three meaningful options:

1. Conservative — closest to current/lowest-risk.
2. Strong-fit — best interpretation of the brief.
3. Divergent — more novel, useful for discovering taste boundaries.

Do not create variants that are merely color swaps unless color is the actual question. When the user picks a direction, consolidate; do not leave the project as a pile of mockups forever.

## Content discipline

Every element must earn its place. Avoid fake metrics, generic feature grids, decorative icons everywhere, placeholder testimonials, aggressive gradients by default, glassmorphism by default, AI-SaaS card sludge, stock-photo hero sections, invented claims, and vague labels like “Insights,” “Scale,” or “Optimize” without substance.

If extra claims, sections, pages, or copy would improve the artifact, ask or label them as draft/placeholder.

## Typography and color

Use existing brand/type systems first. If none exists, choose type deliberately based on the product: editorial, luxury, technical, software, or craft. Use a small palette: background, surface, ink, muted text, border, accent, danger/success if needed. Use type and layout hierarchy before adding boxes or decoration. Check contrast for important text and controls.

## Motion

Use motion as discipline, not theater. Good motion clarifies state changes, creates continuity, or gives controls tactility. Bad motion loops without purpose, delays the user, or hides poor hierarchy. Respect `prefers-reduced-motion`.

## Artifact standards

Standalone artifacts:

- complete local file
- embedded CSS/JS unless repo architecture requires otherwise
- openable directly in browser
- responsive unless intentionally fixed-size
- no unnecessary dependencies

Decks:

- default 1920x1080, 16:9
- keyboard navigation
- visible slide count
- localStorage persistence for current slide
- print-friendly where practical

Prototypes:

- primary path clickable
- include key states where relevant: default, hover/focus, loading, empty, error, success
- persist important state if useful

## Source-code fidelity

When extending an existing UI:

1. inspect repo tree
2. identify active UI files
3. read tokens/global styles/components
4. lift exact values where appropriate
5. match spacing, radii, shadows, density, copy tone, and interaction patterns
6. then design or modify

Do not build from memory when source files are available.

## Final response format

Keep final responses short:

```text
Created: /path/to/artifact.html
Contains: 3 layout variants + responsive behavior.
Verified: file exists, opened in browser, no console errors.
Next: pick a direction and I’ll tighten copy/motion or implement it in the repo.
```

## Pitfalls

- Do not assume Figma, Claude Code, or any hosted design tool exists.
- Do not claim browser verification unless it happened.
- Do not produce generic SaaS layouts and call them designed.
- Do not over-ask when the user gave enough direction.
- Do not under-ask for high-fidelity external-facing work with missing brand/product context.
- Do not use a standalone artifact when the user asked for production repo implementation.
