---
name: luxury-sneaker-image-mockups
description: Generate and iterate luxury sneaker concept mockups with OpenAI image generation, especially when the user provides construction-level design constraints such as panel colors, trim placement, piping, or material blocking.
triggers: [sneaker mockup, shoe concept, AJ1 Low, Air Jordan custom, python leather, trim placement, product render, openai image, footwear design]
---

# Luxury Sneaker Image Mockups

Use this when Travis asks for sneaker/shoe mockups or iterative footwear concept images, especially custom handmade sneakers with precise material blocking.

## Core Workflow

1. Track variants with `todo` when producing multiple mockups or revisions.
2. If the user provides a reference image, use `vision_analyze` if it can add grounding, but do not rely on it blindly; preserve the user's stated corrections as the source of truth.
3. Use `image_generate` directly. Travis may specifically ask to use the OpenAI image skill/provider; current image generation can route through `openai-codex`/`gpt-image-2`.
4. Prompt like a footwear tech-pack, not like generic fashion art:
   - silhouette and viewing angle
   - panel layout
   - material per panel
   - trim/underlay placement
   - negative constraints for unwanted color/material
   - construction cues such as stitching, overlay, underlay, binding, piping, edge paint
5. Deliver media paths and a concise design read: what changed, which option best matches the desired direction, and any production caveats.

## Prompt Pattern

Include these sections in one tight prompt:

- "Photorealistic luxury custom low-top sneaker concept"
- "AJ1 Low inspired / classic 1980s low-top basketball panel layout, generic, no logos, no text"
- exact view: "3/4 lateral side product render"
- material hierarchy: e.g. "black python overlays; charcoal gray python toe box and full quarter panel"
- explicit trim rule: e.g. "deep aubergine purple python trim ONLY under the swoosh, bottom edge of heel tab, and tongue trim"
- explicit negative rules: "no purple collar piping, no purple vamp, no purple heel panel, no extra purple edge paint"
- construction correction: "the side quarter panel is continuous gray, including the upper section above the security stitch; the stitch visually divides the panel but does not change material/color"
- finish: laces, midsole, outsole, studio background, quiet-luxury tone

## Reusable Example Prompt

```text
Photorealistic ultra-luxury custom low-top basketball sneaker concept, Air Jordan 1 Low inspired panel layout but generic/no logos/no text, exact 3/4 lateral side product render on dark warm gray studio background. Exotic black and charcoal gray python snakeskin upper with realistic scale texture and subtle gloss. IMPORTANT PANEL COLORS: the entire side quarter panel is continuous charcoal gray python, including the upper portion above the diagonal security stitch that passes through the swoosh area; do not make that upper quarter-panel section black, it should read as one gray side panel visually divided only by stitching. Black python overlays: toe mudguard, eyestay, collar overlay, heel overlay, and swoosh-shaped side overlay. Gray python toe box and full quarter panel. Purple placement is extremely restrained: deep aubergine purple python trim ONLY as a thin underlay/reveal beneath the black swoosh-shaped side overlay, a thin strip at the bottom edge of the heel tab, and thin trim/binding around the tongue edge. No purple collar piping, no purple vamp, no purple heel panel, no purple edge paint elsewhere. Black flat waxed laces, black tongue with aubergine python trim, off-white aged sail midsole, black outsole. Bespoke handmade exotic leather, quiet luxury fashion-house energy, precise stitching, clean silhouette, high detail.
```

## Lessons Learned

- For ultra-lux results, restrained color is better than broad color blocking. Purple worked best as a bespoke underlay/trim, not full vamp/heel unless the goal is loud streetwear.
- For AJ1 Low side panels, call out the security stitch explicitly. Image models often treat the area above the swoosh/security stitch as a separate black panel unless instructed that it remains one continuous quarter panel in the same material/color. Use strong language like: "the entire side quarter panel behind and around the swoosh is ONE continuous [color/material] from bottom to top; the area above the swoosh/security stitch is also [same color], not black; the security stitch is stitching only, not a color break or material change."
- For AJ1 Low heel geometry, be precise about the rear tab/backstay. If the desired look is the broad AJ1 Low heel tab, say "wide heel tab/backstay spanning most of the rear width" and explicitly negate "small square tab," "narrow pull tab," and "running shoe heel tab."
- For trim on the wide heel tab, distinguish "bottom-edge binding/reveal on the tab itself" from an inserted strip between the heel tab and heel. Say the wide heel tab sits directly on top of the heel overlay, physically attached/overlaid normally; the accent is only a tiny reveal along the bottom edge of that same tab. Explicitly negate: no gap, no floating tab, no separate horizontal band between heel tab and heel, no heel perimeter/edge trim.
- For Swoosh accent underlays, prevent artifacts by specifying that the accent is a single die-cut under-Swoosh silhouette, evenly 1 mm visible, clipped flush at the Swoosh tail, with no trailing sliver, stretched strip, smear, or loose extension toward the heel.
- For multi-shot design boards, bottom-row closeups can hallucinate random objects. Specify the exact count and left-to-right content of each inset. For any material macro inset, describe it as a simple accurate close-up of the material surface with stitching/edge finish only, and negate strange invented objects, extra shoes, fake hardware, abstract shapes, or extra swooshes.
- When Travis likes a design-board output, preserve the board format: main lateral sneaker render, three vertical material swatches, and bottom close-up insets for python texture, lacing/eyestay, Swoosh trim, and heel-tab trim.
- "Piping" can be visually overdone in image models. If the user wants subtle luxury, use terms like "thin underlay/reveal," "flat trim," "binding," and "bottom edge strip" rather than broad "purple piping everywhere."
- Use negative constraints aggressively: specify where the accent must not appear.
- If OpenAI image generation fails transiently, retry with a shorter/tighter prompt preserving the critical constraints.

## Production Advice Pattern

When discussing physical construction, separate:

- flat inserted trim/underlay: best for thin luxury reveal around swoosh or between panels
- corded piping: best used sparingly at collar/topline; can look bulky on sneakers
- binding: best for tongue edges
- edge paint: cleanest minimal accent but less dimensional than trim

For handmade python sneakers, warn to test strips first, back fragile python, skive buried allowances thin, avoid thick folds in flex zones, and keep visible purple reveal around 1–2 mm for luxury restraint.
