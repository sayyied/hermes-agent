---
name: reference-logo-monogram-generation
description: Recreate a user-provided logo, initials, or monogram as a clean standalone black-on-white image for vector tracing, laser cutting, or design production.
triggers: [logo from image, monogram, initials, vectorize, laser cut, black on white, recreate font, fused letters, image2, OpenAI image]
---

# Reference Logo / Monogram Generation

Use this when Travis provides an image of a logo, initials, or monogram and asks for a standalone image suitable for vector conversion or laser cutting.

## Core Workflow

1. Inspect the reference first.
   - Use `vision_analyze` when available.
   - If vision fails, fall back to local image processing: check image dimensions, locate colored circles/annotations, crop the likely target, enlarge the crop, and use contrast/threshold/component analysis to infer the shape.
2. Do not treat the task as generic typography unless the reference truly is generic type.
   - If the user says the letters are fused, shared, interlocked, or completing each other, prompt for a ligature/monogram geometry rather than “same font.”
3. Use `image_generate` directly when Travis asks for the OpenAI image tool. Current `image_generate` can route through OpenAI `gpt-image-2` / `openai-codex`; do not call this Stable Diffusion.
4. Prompt for production constraints explicitly:
   - “solid flat black only”
   - “pure white background”
   - “centered”
   - “crisp edges, no blur, no gray, no texture, no shadow”
   - “vector-trace friendly / laser-cut friendly”
   - “no extra letters, words, borders, mockups, or decorations”
5. Deliver the generated media path and state the actual model/provider used.

## Local Reference Inspection Fallback

When image vision is unavailable or insufficient:

```bash
python3 - <<'PY'
from PIL import Image
p='/path/to/reference.jpg'
im=Image.open(p).convert('RGB')
print(im.size, im.mode)
PY
```

Use Python/Pillow to find annotation colors and save enlarged crops:

```python
from PIL import Image
import numpy as np, os
p='/path/to/reference.jpg'
im=Image.open(p).convert('RGB')
a=np.array(im)
red=(a[:,:,0]>150)&(a[:,:,1]<130)&(a[:,:,2]<140)&((a[:,:,0].astype(int)-a[:,:,1].astype(int))>40)
ys,xs=np.where(red)
print('red count', red.sum())
if len(xs):
    box=(max(0,xs.min()-30), max(0,ys.min()-30), min(im.width,xs.max()+30), min(im.height,ys.max()+30))
    crop=im.crop(box)
    os.makedirs('/home/tcf/.hermes/outputs', exist_ok=True)
    crop.resize((crop.width*5,crop.height*5), Image.Resampling.LANCZOS).save('/home/tcf/.hermes/outputs/logo_crop_5x.png')
    print(box)
```

If needed, create contrast/threshold variants to study stroke layout. The goal is not to perfectly vectorize locally, but to extract enough geometry for the image prompt.

## Prompt Pattern for Fused Initial Monograms

For fused initials, describe exact shared-stroke geometry. Example:

```text
Create a clean standalone black-on-white image of a fused “KW” initial monogram based on a blurred reference where the two letters complete each other. The mark should read as one continuous interlocking glyph, not separate K and W. Geometry: a tall left vertical stem forms the K. From the mid-left stem, a sharp diagonal stroke rises to the upper center; another diagonal descends from the stem to a lower center valley. Those two K diagonals are also the left half of the W. The W is completed by a second valley and a tall right upstroke, so the overall silhouette looks like a K transforming into a W through shared diagonal strokes. Use elegant high-fashion serif/calligraphic display lettering, with thick-to-thin contrast, pointed wedge terminals, small sharp serifs, angular cuts, and clean negative spaces. Make it flat solid black only on pure white background, centered, crisp, high contrast, no blur, no grey, no texture, no shadow, no border, no extra letters or words. Vector tracing and laser-cut friendly.
```

## Pitfalls / Lessons Learned

- “Exact same font” can be misleading if the reference is actually a custom ligature. Look for whether letters share strokes or use parts of each other to complete the form.
- For KW specifically, Travis corrected that the K and W are fused: the K’s diagonal strokes should also form the left side of the W. Avoid generating two separate adjacent letters.
- If the first result is wrong, ask what structural feature was missed or use the user's correction as primary ground truth; update the prompt geometry, not just style words.
- For vector/laser-cut outputs, avoid photorealistic, textured, gray, blurred, or shadowed prompts. Use flat black on pure white with crisp contours.
- When a user specifically says OpenAI image tool / image2, mention and use `gpt-image-2` via `image_generate`; do not describe it as Stable Diffusion.
