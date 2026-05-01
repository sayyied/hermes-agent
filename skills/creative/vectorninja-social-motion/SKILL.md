---
name: vectorninja-social-motion
description: "Create VectorNinja TikTok/Instagram motion assets from Travis-provided logo and footwear/pattern-piece PNGs. Preserves the shuriken V logo exactly while building vertical pattern-lab animations with technical footwear blueprint aesthetics."
version: 1.0.0
metadata:
  hermes:
    tags: [creative, motion-graphics, vectorninja, social-video, footwear, patternmaking, logo-animation]
    related_skills: [p5js, ascii-video, luxury-sneaker-image-mockups]
---

# VectorNinja Social Motion

Use this when Travis asks to create, revise, or ideate TikTok/Instagram content for VectorNinja using the VectorNinja logo, shuriken V, footwear pattern pieces, heel counters, insoles, or technical pattern sheets.

## Brand Rules

- The blue angular V is a shuriken, not a generic V or blade.
- Preserve the exact shuriken geometry/aesthetics. Do not morph, round, smooth, redesign, or distort it.
- Motion may reveal, trace, mask-wipe, glow, pulse, or carefully rotate the mark, but the final mark must remain exact.
- Pattern pieces are supporting proof-of-craft assets, not replacements for the logo.
- Visual lane: black drafting table + electric blue vector energy + technical footwear patternmaking + stealth/shuriken precision + premium design lab.

## Preferred Social Format

- Vertical MP4: 1080x1920, 30fps, 4–6 seconds for TikTok/Reels.
- Keep file size Telegram/social friendly; CRF 18–23 is usually fine.
- Verify with ffprobe: width, height, duration, fps, frame count, file size.
- Extract/inspect midpoint and final frames before delivery.

## Asset Handling

- User may send images into `/home/tcf/.hermes/image_cache/` as JPG/PNG.
- Inspect dimensions/modes with Pillow before rendering.
- User may say an asset is transparent even if the platform preview appears black; treat black backgrounds cautiously and extract line art by luminance/color rather than assuming alpha exists.
- For technical pattern drawings:
  - White background/dark lines: alpha = dark pixels.
  - Black background/light lines: alpha = light pixels.
  - Recolor extracted lines to cyan/blue/white with low-to-medium opacity.
- For the VectorNinja logo:
  - Extract shuriken by blue/cyan color threshold and crop its bbox.
  - Preserve original blue pixels when possible.
  - Brighten gray/wordmark pixels only for final mobile readability if needed.

## Visual Hierarchy

1. Shuriken V/logo: 100% clarity, exact geometry, strongest contrast.
2. Hero pattern pieces: heel counter, insole/footbed, simple readable footwear components.
3. Dense pattern sheets: visible background technical texture, not just faint generic ambience.
4. Motion details: scanner bands, trace lines, anchor points, dashed stitch/cut indicators, notches, vector cursor traces.
5. Text: short, high-contrast, mobile-readable. Good phrases: `TRACE // CUT // STRIKE`, `VECTORNINJA PATTERN LAB`.

Default to pattern-piece-driven motion, not particles. Travis corrected an initial render that used a particle/flow-field look: it felt like a deviation from the original pattern-lab plan. Use particles only if explicitly requested, and keep them minimal.

## Proven First Concept: Shuriken Pattern Lab

Timeline for a 5s vertical loop/test:

1. 0.0–0.7s: dark charcoal field, subtle grid/noise/scanlines, faint pattern silhouettes.
2. 0.7–1.6s: footwear pattern sheets slide vertically like a technical scanner feed.
3. 1.6–2.5s: cyan vector cursor/tracing effect lights selected pattern outlines, notches, holes, dashed lines, and anchor points.
4. 2.5–3.3s: shuriken V reveals as itself via mask wipe/stroke/glow; no geometry distortion.
5. 3.3–5.0s: pattern pieces drift/orbit/pan behind the shuriken, scanner/trace elements continue subtly, final wordmark locks in. Avoid particle fields by default.

## Implementation Pattern

Python/Pillow + ffmpeg works well for quick Telegram-ready motion tests:

1. Read source images from image cache.
2. Convert pattern assets into transparent cyan line-art layers.
3. Extract shuriken/logo layer separately.
4. Render frames at 1080x1920 with:
   - dark noisy/grid background,
   - visible drifting dense pattern sheets,
   - larger hero heel counter/insole assets,
   - scanner band,
   - vector trace lines / anchor points / notch highlights,
   - diagonal or horizontal logo reveal,
   - final wordmark lockup.
5. Keep all lower-third text inside safe margins. Do not place text near x=70; use ~x=130+ for 1080x1920 to avoid Telegram/TikTok preview/crop clipping the first letter.
6. Encode:
   `ffmpeg -y -framerate 30 -i frame_%04d.jpg -c:v libx264 -pix_fmt yuv420p -crf 18 -movflags +faststart output.mp4`
7. Verify:
   `ffprobe -v error -select_streams v:0 -show_entries stream=width,height,r_frame_rate,duration,nb_frames -show_entries format=size -of default=noprint_wrappers=1 output.mp4`
8. Extract midpoint/final frames and run vision or visual review.

## Pitfalls

- Do not default to particle/flow-field animation for VectorNinja social motion. Travis specifically corrected this as a deviation; the real pattern pieces should drive the visual system.
- Pattern pieces must be prominent enough to read as footwear/patternmaking, not hidden as barely visible texture.
- Dense pattern sheets can clutter the final logo lockup; control them with layering/opacity, but do not erase the pattern-lab identity.
- Lower-third text can be clipped by Telegram/TikTok previews if too far left; keep text within safe margins, around x=130+ on 1080-wide renders.
- Small labels can become illegible on mobile; use them as texture unless intentionally large.
- Do not treat ASCII/glitch as the main VectorNinja identity; use it as a transition/accent only.
- Avoid generic cyberpunk. The differentiator is real footwear patternmaking and exact shuriken branding.
