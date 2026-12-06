# RUMBLING PROFILE ASSET GUIDE

Complete inventory, technical specifications, and regeneration instructions for every visual asset in `assets/`.

Total optimized footprint across all 23 assets: **12.79 MB** (budget limit: `15.00 MB`).

---

## 1. Asset Inventory

| Asset Filename | Purpose | Dimensions | Format | File Size | README Location | Generation Method |
|---|---|---|---|---|---|---|
| `assets/rumbling/hero/eren-rumbling-hero.gif` | Primary 3:1 animated centerpiece showing Eren's Founding Titan leading 3D marching Colossal Titans | `1050×350` (24 frames @ 12 FPS) | GIF | `3642.4 KB` (`3.56 MB`) | Section 00 — Opening Cinematic Experience | `image-generator` base (`scripts/inputs/eren-rumbling-hero-raw.jpg`) + Python 1/Z 3D parallax, 3D marching Colossal ranks, stride sway & 3D embers |
| `assets/rumbling/hero/eren-rumbling-hero.png` | Static 3:1 fallback banner for Eren's Founding Titan hero | `1800×600` | PNG | `1343.8 KB` (`1.31 MB`) | Static fallback for Section 00 Hero | `image-generator` base extended & color-graded via `scripts/generate-assets.py` |
| `assets/rumbling/characters/founding-titan.png` | Vertical portrait of Eren Yeager's skeletal Founding Titan | `520×748` | PNG | `546.0 KB` | Section 01 — Personnel File | `image-generator` base (`scripts/inputs/founding-titan-raw.jpg`) color-graded & framed via `scripts/generate-assets.py` |
| `assets/rumbling/banners/colossal-army.gif` | 3:1 animated banner of 3D marching Colossal Titans in dense steam | `900×300` (24 frames @ 12 FPS) | GIF | `1488.4 KB` (`1.45 MB`) | Section 03 — Classified Operations | 3D perspective marching conveyor of biomechanical-deformed anime Colossal Titans + FFT storm sky & 3D embers |
| `assets/rumbling/banners/apocalyptic-landscape.gif` | 3:1 animated 3D parallax apocalyptic landscape with shattered Wall, district ruins & advancing Titans | `900×300` (24 frames @ 12 FPS) | GIF | `1042.0 KB` (`1.02 MB`) | Section 04 — Expedition Records | Multi-plane 1/Z 3D parallax Wall/district silhouettes + advancing 3D Titan horizon & 3D embers |
| `assets/rumbling/emblems/founding-titan-emblem.png` | Minimalist Founding Titan skeletal military insignia | `512×512` | PNG | `97.3 KB` | Section 07 — Final Transmission & Dossier Plate | 4× supersampled (`2048×2048 → 512×512`) programmatic vector geometry in `scripts/generate-assets.py` |
| `assets/rumbling/dividers/rumbling-divider.gif` | Thin horizontal animated divider with 3D marching Colossal Titans | `1050×48` (24 frames @ 12 FPS) | GIF | `371.9 KB` | Between all major README sections | 3D perspective marching Colossal Titans + crimson horizon haze & 3D sparks |
| `assets/rumbling/backgrounds/classified-document.png` | Weathered dark military archive paper texture (no readable text) | `960×240` | PNG | `342.9 KB` | Section 01 — Personnel File & base texture for cards | `image-generator` base (`scripts/inputs/classified-document-raw.jpg`) cropped & graded via `scripts/generate-assets.py` |
| `assets/rumbling/animations/ash-steam.gif` | Atmospheric obsidian ash, smoke wisps & 3D embers ribbon | `1050×68` (24 frames @ 12 FPS) | GIF | `350.5 KB` | Section 06 — Current Operations | Toroidal FFT smoke field + 3D looping ember projection |
| `assets/rumbling/project-cards/plateflow.png` | Tactical thumbnail for PlateFlow Restaurant SaaS | `760×360` | PNG | `267.6 KB` | Section 03 — `OP-01` PlateFlow | 2× supersampled programmatic tactical card on `classified-document` grain |
| `assets/rumbling/project-cards/khanalens.png` | Tactical thumbnail for KhanaLens AI Food Analysis | `760×360` | PNG | `268.6 KB` | Section 03 — `OP-02` KhanaLens | 2× supersampled programmatic tactical card on `classified-document` grain |
| `assets/rumbling/project-cards/urban-flow.png` | Tactical thumbnail for Urban Flow 3D Smart-City Traffic Simulator | `760×360` | PNG | `168.5 KB` | Section 03 — `OP-03` Urban Flow | 2× supersampled programmatic tactical card on `classified-document` grain |
| `assets/rumbling/project-cards/gharsetu.png` | Tactical thumbnail for GharSetu Hyperlocal Marketplace | `760×360` | PNG | `280.7 KB` | Section 03 — `OP-04` GharSetu | 2× supersampled programmatic tactical card on `classified-document` grain |
| `assets/rumbling/project-cards/mind-mess.png` | Tactical thumbnail for Mind Mess Chaotic AI Experiment | `760×360` | PNG | `306.6 KB` | Section 03 — `OP-05` Mind Mess | 2× supersampled programmatic tactical card on `classified-document` grain |
| `assets/rumbling/project-cards/fuel-price-analysis.png` | Tactical thumbnail for Global Fuel Price Analysis | `760×360` | PNG | `286.6 KB` | Section 03 — `OP-06` Fuel Price Analysis | 2× supersampled programmatic tactical card on `classified-document` grain |
| `assets/rumbling/thumbnails/dossier-plate.png` | Personnel Dossier `PR-001` header plate | `640×110` | PNG | `81.7 KB` | Section 01 — Personnel File | Composited `classified-document` + `founding-titan-emblem` |
| `assets/rumbling/thumbnails/expedition-plate.png` | IIC Quest 4.0 Winner expedition banner plate | `640×110` | PNG | `77.4 KB` | Section 04 — Expedition Records | Composited `classified-document` tactical award plate |
| `assets/rumbling/hero/rumbling-footer.gif` | Closing wide 3D cinematic scene of the Rumbling receding into crimson fog | `900×300` (24 frames @ 12 FPS) | GIF | `1556.3 KB` (`1.52 MB`) | Section 07 — Final Transmission | Receding 3D parallax Founding Titan + live 3D marching Colossal ranks & 3D ground/sky embers |
| `assets/rumbling/static/colossal-army.png` | Static 3:1 fallback for `colossal-army.gif` | `960×320` | PNG | `206.2 KB` | Static fallback (documented) | Same 3D pipeline base as `colossal-army.gif` |
| `assets/rumbling/static/apocalyptic-landscape.png` | Static 3:1 fallback for `apocalyptic-landscape.gif` | `960×320` | PNG | `138.2 KB` | Static fallback (documented) | Same 3D pipeline base as `apocalyptic-landscape.gif` |
| `assets/rumbling/static/rumbling-footer.png` | Static 3:1 fallback for `rumbling-footer.gif` | `960×320` | PNG | `185.9 KB` | Static fallback (documented) | Same 3D pipeline base as `rumbling-footer.gif` |
| `assets/rumbling/static/github-intelligence-fallback.png` | Static verified GitHub telemetry snapshot fallback | `900×240` | PNG | `16.4 KB` | Section 05 — Collapsible archive fallback | Rendered via Pillow from verified profile telemetry |
| `assets/github-contribution-grid-snake.svg` | Crimson Rumbling contribution snake graph | `880×192` | SVG | `30.8 KB` | Section 05 — GitHub Intelligence | Generated & updated daily via `.github/workflows/rumbling-contributions.yml` (`Platane/snk@v3`) |

---

## 2. Generation Notes & Limitations

- **AI Image Generation Coverage:** The three core base plates (`eren-rumbling-hero-raw.jpg`, `founding-titan-raw.jpg`, and `classified-document-raw.jpg` in `scripts/inputs/`) were produced via the `image-generator` integration. After those three generations, the image-generation quota reached its ~5-hour capacity limit (`HTTP 429`), so the remaining illustrations, emblems, project thumbnails, and static telemetry fallback were engineered deterministically in Python (`Pillow` + `NumPy`) using clean non-mirrored elements from the generated scenes, 2×–4× supersampled vector drawing, and toroidal FFT atmospheric synthesis.
- **Animation Strategy:** Because `ffmpeg` and ImageMagick are not installed in the workspace environment, all looping GIFs are assembled and palette-quantized directly in Python via `Pillow` (`MEDIANCUT` shared global palettes across frames to eliminate inter-frame flicker).

---

## 3. Regeneration Instructions

Re-run the full generation, optimization, and validation suite from the repository root:

```powershell
python scripts/generate-assets.py
python scripts/optimize-assets.py
python scripts/validate-readme.py
```

- `scripts/generate-assets.py` deterministically rebuilds all 22 Rumbling raster/animated files from `scripts/inputs/`.
- `scripts/optimize-assets.py` enforces per-asset GIF budgets and keeps the total `assets/` directory below `15.00 MB`.
- `scripts/validate-readme.py` verifies all local paths, alt attributes, GitHub HTML compatibility, asset budgets, non-empty directories, and live external HTTP endpoints.
