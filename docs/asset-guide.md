# Asset Production & Optimization Guide

All visual assets reside in `assets/aot/` alongside the automated contribution snake SVG at `assets/github-contribution-grid-snake.svg`, keeping total asset weight well inside the `15.00 MB` repository cap.

---

## Asset Inventory & Budgets

| Asset Path | Theme / Section | Dimensions | Frames / FPS | Final Size | Budget Limit |
| :--- | :--- | :--- | :--- | :--- | :--- |
| [`assets/aot/hero/aot-peaceful-dawn.gif`](../assets/aot/hero/aot-peaceful-dawn.gif) | Hero — Peaceful Dawn beyond the Walls | `1050×350` | `24` @ `12 FPS` | `2297.4 KB` | `3.00 MB` |
| [`assets/aot/hero/aot-peaceful-dawn.png`](../assets/aot/hero/aot-peaceful-dawn.png) | Documented static hero fallback | `1800×600` | `1` (PNG) | `533.1 KB` | Static PNG |
| [`assets/aot/emblems/aot-wings-crest.png`](../assets/aot/emblems/aot-wings-crest.png) | Beyond The Walls — Survey Corps Wings crest | `512×512` | `1` (PNG) | `66.1 KB` | Static PNG |
| [`assets/aot/banners/aot-fight-action.gif`](../assets/aot/banners/aot-fight-action.gif) | Projects — Shiganshina ODM Scout Action | `1050×240` | `24` @ `12 FPS` | `1679.8 KB` | `1.80 MB` |
| [`assets/aot/dividers/aot-divider.gif`](../assets/aot/dividers/aot-divider.gif) | Section transition horizon pulse | `1050×28` | `24` @ `12 FPS` | `168.0 KB` | `0.25 MB` |
| [`assets/aot/hero/aot-rumbling-finale.gif`](../assets/aot/hero/aot-rumbling-finale.gif) | Closing Horizon — 3D Rumbling Founding Titan | `1050×350` | `24` @ `12 FPS` | `3554.0 KB` | `4.20 MB` |
| [`assets/github-contribution-grid-snake.svg`](../assets/github-contribution-grid-snake.svg) | GitHub Activity contribution snake | Responsive SVG | Animated | `30.8 KB` | Automated |

- **Measured Total Optimized Footprint:** `8.13 MB` (limit: `15.00 MB`)

---

## Generation & Optimization Pipeline

1. **Source Anime Keyframe ([`scripts/inputs/eren-rumbling-hero-raw.jpg`](../scripts/inputs/eren-rumbling-hero-raw.jpg)):**
   - Generated using the `image-generator` integration and restored cleanly (`714,648` bytes).
   - Provides the skeletal Founding Titan silhouette and Colossal Titan sprites composited into `aot-fight-action.gif` (lightning-rim Colossal Titan bust) and `aot-rumbling-finale.gif` (4-layer 3D depth-parallax marching horizon).
2. **Programmatic Compositing & Motion ([`scripts/generate-assets.py`](../scripts/generate-assets.py)):**
   - Synthesizes `aot-peaceful-dawn.gif`/`.png`, `aot-wings-crest.png` (4× supersampled geometric emblem), `aot-divider.gif`, and multi-layer parallax + storm/steam/ODM cable motion in Python (`Pillow`, `NumPy`, `SciPy`), rendered cleanly without external binaries (`ffmpeg` / `magick`) when the image-generation endpoint was under a quota cooldown.
   - Ensures seamless 24-frame (`t ∈ [0, 1)`) modulo-periodic loops for cloud scrolling, water ripples, swaying grass, grappling cables, ash particles, and advancing Colossal Titans.
3. **Palette Quantization & Weight Reduction ([`scripts/optimize-assets.py`](../scripts/optimize-assets.py)):**
   - Computes global shared `MEDIANCUT` palettes sampled evenly across loop phases and searches downward (`160 → 128 → 112 → 96` colors, `FLOYDSTEINBERG` → `NONE`) until each GIF satisfies its per-file budget.
4. **Automated Validation ([`scripts/validate-readme.py`](../scripts/validate-readme.py)):**
   - Verifies local file existence, non-empty `alt` text on all `<img>` tags, absence of forbidden HTML/scripts or unlinked leftover assets in `assets/aot/`, per-GIF budgets, frame counts, total footprint, and live HTTP `200` status across external badges, icons, stats cards, and project URLs.

---

## Rebuilding & Verifying Locally

```powershell
python -B scripts/generate-assets.py
python -B scripts/optimize-assets.py
python -B scripts/validate-readme.py
```

Running Python with `-B` avoids writing `__pycache__` bytecode artifacts into the repository.
