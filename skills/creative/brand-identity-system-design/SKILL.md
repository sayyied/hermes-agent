---
name: brand-identity-system-design
description: Design and validate coordinated image emblems, wordmarks, lockups, avatars, favicons, and production vector assets using art direction, image-generation exploration, deterministic typography, and reduction testing.
---

# Brand Identity System Design

Use this skill when a product needs a complete visual identity rather than a single generated logo image.

## Deliverable Contract Gate

Before substantial exploration, explicitly distinguish:

1. **Image emblem** — a symbol or image representing the product.
2. **Name wordmark** — the typographic treatment of the exact product name.
3. **Combined lockup** — emblem plus wordmark and optional descriptor.
4. **Reduction set** — avatar, favicon, monochrome, positive, and reversed versions.

Do not silently reinterpret “logo” as wordmark-only or monogram-only. If the request implies an image “that represents” the product, the image emblem is mandatory.

## Workflow

### 1. Establish semantic and visual boundaries

Record:

- exact name, spelling, descriptor, and pronunciation;
- product behavior the identity should embody;
- forbidden clichés and unacceptable category associations;
- at least one **acceptable neighboring category** (scientific instrument, archival institution, cinematic prop, publishing, luxury object, etc.);
- desired density: emblematic, engineered, pictorial, or iconic;
- required sizes and surfaces.

A figurative mark always inherits category adjacency. Do not reject every adjacency after generation without first establishing what the brand may plausibly resemble.

### 2. Build a reference packet

When the object or image category is not obvious, gather or request:

- 3–6 physical/object references;
- 2–4 identity references showing master-to-favicon reduction;
- notes on what matters: silhouette, material, mechanism, atmosphere, or detail;
- explicit features that may inform the design versus features that must not be copied.

Do not replace missing visual evidence with an increasingly elaborate verbal metaphor.

### 3. Run the solid-silhouette gate

Before detailed generation, reduce each candidate mentally or deterministically to one solid black silhouette.

Reject candidates when:

- the product-specific meaning exists only in internal details;
- the 16–24 px silhouette becomes a generic letter, animal, container, tool, badge, or random fragment;
- the silhouette needs explanatory prose to avoid the wrong category;
- circular avatar crops destroy the identifying feature.

Mechanical survival is not identity success: “recognizable as an insect/tool/bird” is insufficient if it is not recognizably the selected brand mechanism.

### 4. Explore with image generation

Use image generation for:

- visual atmosphere;
- object/category exploration;
- silhouette candidates;
- composition and lockup proportions.

Do **not** treat generated text, exact geometry, or repeated applications as authoritative. A 2×2 identity sheet commonly produces four related redraws rather than one master with deterministic reductions.

Prefer this sequence:

1. generate one master emblem;
2. select one credible topology/silhouette;
3. reconstruct it deterministically as vector geometry;
4. derive reductions from that same vector;
5. assemble the identity sheet afterward.

### 5. Apply bounded art-direction critique

For each direction, define immediate-veto conditions before generation. Permit at most one corrective image round when a credible seed exists.

Stop and pivot when the same wrong-category reading survives one bounded refinement. Do not rationalize a weak concept because the prompt was detailed or many rounds were invested.

Every critique must separate:

- generated-pixel defects;
- structural concept defects;
- typography defects;
- reduction defects;
- subjective refinements.

### 6. Build typography deterministically

Generated lettering is composition evidence only.

For production wordmarks:

- use a real licensed font as construction material;
- verify its source and license;
- convert glyphs to outlines;
- document deterministic glyph modifications and spacing;
- preserve exact spelling;
- test positive and reversed forms;
- retain required font license/copyright notices with editable resources.

### 7. Derive the production system

Produce from authoritative geometry:

- full emblem master;
- simplified 64/32/24 px versions;
- dedicated 16 px raster/vector reduction when necessary;
- wordmark-only asset;
- horizontal and stacked lockups;
- positive, reversed, and monochrome treatments;
- transparent PNG exports;
- SVG masters;
- checksums and reproducible build source where appropriate.

### 8. Verify before presentation

Check:

- exact spelling and descriptor;
- no clipping or accidental overlap;
- consistent emblem geometry across applications;
- actual-size 16/24/32/64 px renders, not enlarged mockups alone;
- circular crop safety;
- positive/reversed optical weight;
- silhouette/category associations without explanation;
- license inclusion;
- repository remains unchanged until the user selects a direction, unless integration was explicitly authorized.

## User-Selection Gate

When several technically viable imagery families remain, show the strongest explorations and ask the user which **family** feels right. Do not ask them to approve known-bad generated pixels as final artwork.

If every speculative concept is vetoed, stop generating. Ask for an acceptable category or visual references. Another metaphor prompt is not progress.

## Supporting References

- See `references/image-mark-wordmark-iteration-lessons.md` for condensed lessons from a multi-round emblem/wordmark exploration.

## Pitfalls

- Wordmark-only delivery when the user requested an image emblem.
- Treating rich semantic rationale as proof that the pixels communicate it.
- Asking one image sheet to prove exact cross-application geometry.
- Tracing generated lettering.
- Infinite prompt refinement after a structural concept trap appears.
- Rejecting all neighboring category associations without selecting any acceptable adjacency.
- Committing branding before user selection.
