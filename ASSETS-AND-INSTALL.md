# GitHub Profile README — installation

This package is intended for the special GitHub profile repository named exactly:

`Sahil-Psyche/Sahil-Psyche`

## Files

- `README.md` — the profile README.
- `assets/aot-banner.jpg` — cropped cinematic banner from the approved design reference.
- `assets/pixel-eagle.gif` — looping 40-frame pixel eagle animation.
- `assets/pixel-eagle-preview.png` — still frame from the animation, useful as a fallback or thumbnail.
- `assets/levi-quote.jpg` — Levi portrait crop for the closing quotation.
- `tools/pixel_eagle_animation.py` — Python source that generates the GIF and preview.

## Publish on GitHub

1. Create a **public** repository named `Sahil-Psyche` under the `Sahil-Psyche` account (if it does not already exist).
2. Upload `README.md`, the complete `assets/` folder, and the `tools/` folder, preserving their paths.
3. Commit to the default branch.
4. Visit `https://github.com/Sahil-Psyche` and check the rendered profile.

Do not upload only `README.md`: the banner, animated eagle, and Levi portrait are local relative assets and must be uploaded too.

## Regenerate the animated eagle

Requires Python 3 and Pillow:

```bash
python -m pip install Pillow
python tools/pixel_eagle_animation.py
```

The script writes `assets/pixel-eagle.gif` and `assets/pixel-eagle-preview.png`.

## Animation notes

- 40 frames at 80 ms per frame, 620 × 528 px, seamless loop.
- Two wingbeats per loop with articulated tips, a breathing body, a blinking eye, a swaying tail, drifting embers, and a light sweep across the feathers.
- Cells are drawn from a 40 × 34 grid; the eye, beak hook, and chest glint use sub-cell detail so the face reads at README size.
- The background is static so GIF delta frames stay small. The final GIF is roughly 1.3 MB.

## Content notes

- The README intentionally omits fabricated star, fork, commit, and download counts.
- Project descriptions were checked against the public repositories.
- The Morrow card links to the public `v0.2.0` release and distinguishes it from the privately maintained application source.
- The `sunny-automates` card describes the public repository accurately: a process-first portfolio with interactive n8n workflow case studies.
- No live-site links are included for projects whose deployed URLs are not currently available.
