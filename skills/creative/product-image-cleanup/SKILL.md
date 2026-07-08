---
name: product-image-cleanup
description: "Clean user-provided product photos for ecommerce/site use: remove backgrounds, replace with pure white or transparent background, crop/pad consistently, suppress stray shadows/scraps, generate PNG deliverables and a contact sheet, then visually QC before delivery."
triggers:
  - product photo cleanup
  - remove product image background
  - white ecommerce background
  - website product images
  - catalog image cleanup
  - Shopify/static site product image prep
---

# Product Image Cleanup

Use this when Travis provides product photos for a site/store/catalog and asks to make them presentable: background removal, pure white background, shadow cleanup, artifact removal, consistent PNG exports, or contact sheets.

## Operating rule

Do the actual image work. Do not stop at advice. If files/images are available, process them, verify the outputs visually, and deliver media paths plus a zip when there are multiple files.

## Workflow

1. **Collect inputs**
   - Use supplied image paths or image-cache paths from the platform message.
   - If the user gives a count correction, trust the corrected count and process all supplied images.
   - Preserve originals; write cleaned outputs to a new output directory.

2. **Inspect before processing**
   - Use vision on thumbnails/contact sheets or individual images when needed.
   - Distinguish real product photos from marketing graphics/contact-sheet screenshots. Do not force a dark poster/banner into a white-background product image unless the user explicitly wants asset extraction.

3. **Segment the product, not the entire scene**
   - Prefer color/material cues plus connected-component filtering for product photos with white tables/sheets.
   - Keep the largest connected product component(s), not every brown/gray fragment in the frame.
   - If a single product image intentionally contains multiple pieces, keep the expected number of largest components; otherwise remove edge scraps and partial background objects.

4. **Composite clean deliverables**
   - Replace non-product pixels with `#FFFFFF` for requested white-background PNGs.
   - Also create transparent cutouts when cheap/useful, but make the user-requested white PNGs primary.
   - Crop to product bounds with generous padding; avoid chopping product edges.
   - Preserve real material texture, branding, cut slots, laser-burned edges, and natural product detail. Do not over-erase until the object looks fake.

5. **Batch output structure**
   - Name files predictably, e.g. `product_01_white.png` ... `product_N_white.png`.
   - Generate a contact sheet for QC.
   - Zip the cleaned PNGs and contact sheet for convenient delivery when N > 1.

6. **Visual QC gate before final**
   - Inspect the contact sheet with vision.
   - Look specifically for:
     - non-white background contamination
     - stray fragments or partial product scraps from the original scene
     - accidental removal of real product holes/slots/text
     - halos, jagged edges, or shadow stains
     - awkward crops or inconsistent padding
     - one image that is visibly darker/warmer than the set after cleanup
     - contact-sheet layout artifacts such as blank gray tiles or incomplete grids
   - If QC catches artifacts, reprocess and re-check. Do not deliver the first pass when obvious fragments remain.
   - If Travis says one item is “a little off,” treat that as an image-matching request: adjust exposure/midtones for that item, rebuild the contact sheet/zip, and QC it against the set.

## Practical technique: warm chipboard on white surface

For brown laser-cut chipboard/cardboard photographed on white paper/table:

- Segment with warm color and saturation rather than brightness alone. White-table shadows are usually low-saturation gray; the product is warm brown.
- Use connected components and keep only the expected largest component count.
- For pieces with many cut-through slots/holes, decide whether to preserve holes as white openings. Do **not** blindly `binary_fill_holes` if slots should show the white background; fill only when the product is a solid silhouette or when holes are not real product openings.
- Expand/feather alpha slightly to avoid ragged edges, then force exterior pixels to exact white.
- Preserve dark laser-burned cut edges and engraved text; these are product detail, not dirt.
- Remaining mild edge darkness can be acceptable if it represents the real material.
- Tone-match across the set: if one cleaned product is visibly darker/warmer, lift product midtones toward white while protecting dark engraving/slot edges.

See `references/vectorninja-chipboard-white-background.md` for the session-specific pattern and QC lesson.

## Script support

- `scripts/chipboard_white_background_cleanup.py` is a reusable starting point for batch-cleaning warm brown chipboard/cardboard product photos on white backgrounds. Copy it into a working directory and adjust `INPUTS`, `OUTDIR`, `keep_count`, and the hole/slot policy per image.

## Final response pattern

Keep the delivery concise:

- State what was completed.
- Attach/list the cleaned PNGs.
- Attach/list the contact sheet.
- Attach/list the zip if created.
- Include only meaningful QC caveats, not a long process explanation.
