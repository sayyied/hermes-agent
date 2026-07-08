---
name: product-image-white-background-cleanup
description: Clean product photos onto white ecommerce backgrounds without crunchy/pixelated cutout artifacts, especially laser-cut cardboard/chipboard templates.
---

# Product Image White Background Cleanup

Use when cleaning product photos for ecommerce/site use: remove table/background strips, whiten background, reduce odd shadows, and keep products presentable.

## Core preference

Travis prefers the smoother/natural look from the original VectorNinja first-six cleanup. Do **not** use hard slot/perimeter masks that make edges look pixelated, crunchy, jagged, or fake.

## Workflow

1. Preserve the product-photo feel.
   - Keep natural material texture, slight laser-burn edge darkness, printed labels, and believable interior slot shading.
   - Avoid over-sharpening and hard binary cutouts.

2. Build a warm-material candidate mask.
   - Select warm brown/chipboard pixels rather than neutral gray/white background shadows.
   - Remove tiny background specks with light opening/closing.
   - Keep the largest product component(s): one for a single template, two for paired quarter panels.

3. Use a smooth silhouette method.
   - Fill holes and build a smooth product silhouette for the outer object(s).
   - Use soft alpha/feathering around the product perimeter.
   - This avoids the pixelated/crunchy look that came from hard-cutting every slot.

4. Clean only the exterior aggressively.
   - Composite against pure white.
   - Force far-exterior alpha/background to #FFFFFF.
   - Remove visible table strips, edge bands, dirt, and stray background pieces.

5. Treat slots carefully.
   - Do not hard-mask every internal slot unless explicitly requested.
   - Preserve natural interior shadows/anti-aliasing so slots look photographed, not pixel-cut.
   - If slots must be whiter, use gentle cleanup only; check for jagged artifacts.

6. Match brightness gently.
   - Lighten midtones slightly toward the existing set.
   - Preserve dark engraving/cut edges by applying less lift to low-luma pixels.
   - Avoid heavy autocontrast or aggressive sharpening.

7. Verify visually.
   - Use a contact sheet and vision/QC pass.
   - Specifically check: no dark table strips, no stray fragments, clean white exterior, product intact, natural texture preserved, no pixelated/crunchy edges.

## Pitfalls

- Hard binary masks around each laser-cut slot can look much worse than the source photo.
- Excess sharpening creates crunchy edges and fake-looking product surfaces.
- Over-whitening slots can destroy the natural dimensional look of laser-cut cardboard.
- A clean white background is not enough; the product must still look natural and premium.

## Naming convention

Use clear output names such as:

- `vectorninja_product_XX_name_white.png`
- optional `vectorninja_product_XX_name_transparent.png`
- contact sheets for review when multiple images are processed.
