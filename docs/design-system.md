# Design System — Multi-Theme Attack on Titan GitHub Profile

## Concept & Narrative Arc

Rather than committing strictly to a single apocalyptic tone, the profile flows through four complementary visual chapters from **Attack on Titan** while maintaining a restrained, scannable engineering portfolio structure:

1. **Peaceful Dawn Beyond the Walls (Hero)** — Quiet determination at sunrise over Paradis green hills and the sea (`aot-peaceful-dawn.gif`), introducing **Piyush Rouniyar · Full-Stack & AI Engineer · Nepal**.
2. **Survey Corps Wings (`Beyond The Walls`)** — 4x supersampled geometric **Wings of Freedom** emblem (`aot-wings-crest.png`) paired with core engineering focus, `Craft → Build → Test → Deploy` cycle, and the verified **IIC Quest 4.0** win.
3. **ODM Scout Action (`Projects`)** — Dynamic Shiganshina night-rooftop battle scene (`aot-fight-action.gif`) introducing a clean, **text-only two-column project grid** (deliberately free of per-card images so code links and technical summaries remain primary).
4. **The Rumbling Horizon (`GitHub Activity` & Finale)** — AoT-themed contribution snake and metrics cards (`#0B0E12`, `#2F4D66`, `#9D2925`, `#D4A156`, `#EDE8DE`), closing with the 3D parallax Founding Titan & advancing Colossal Titans horizon (`aot-rumbling-finale.gif`).

---

## Color Palette

All banners, SVG charts, badges, and GitHub stats cards share a unified dark-slate palette accented sparingly with Survey Corps steel blue, Founding crimson, and dawn/lightning gold:

| Token | Hex | Role |
| :--- | :--- | :--- |
| **Abyssal Slate (`C_VOID`)** | `#0B0E12` | Primary dark background canvas, card surfaces, badge base |
| **Wall Shadow Slate** | `#141920` | Empty contribution tiles, dark cloud troughs |
| **Survey Corps Pine/Depth** | `#1F3144` | Low contribution intensity, secondary badge label |
| **Survey Corps Steel (`C_SEA`)** | `#2F4D66` | Primary borders, Wings inner feathers, horizon divider line |
| **Founding Crimson** | `#9D2925` | High contribution tiles, streak ring accent, Rumbling atmosphere |
| **Dawn / Lightning Gold** | `#D4A156` | Card titles, peak contribution tiles, Wings sword/rings, sunrise glow |
| **Parchment Ivory (`C_TEXT`)** | `#EDE8DE` | Primary readable body/heading ink, contribution snake fill, outer Wings feathers |
| **Ash Muted Slate** | `#8E97A0` | Secondary metadata labels and date captions |

---

## Structural Rules & GitHub Compatibility

- **GitHub-Safe Markup Only:** Uses standard Markdown headings, lists, blockquotes, tables, and safe HTML attributes (`div`, `table`, `tr`, `td`, `img`, `a`, `sub`, `code`, `br`, `p`) — no custom CSS `<style>` blocks, SVG foreignObjects, or `<script>` tags.
- **No Project Card Images:** The six verified projects (`PlateFlow`, `KhanaLens`, `Urban Flow`, `GharSetu`, `Mind Mess`, `Fuel Price Analysis`) are laid out in a uniform two-column text grid under `aot-fight-action.gif` with concise summaries, verified stacks, and direct links.
- **Streamlined Section Budget:** Excludes noisy status tickers or redundant sections such as `Current Operations`, keeping total vertical scroll tight and focused on identity, stack, projects, GitHub metrics, and contact.
- **Automated Snake Sync:** [`.github/workflows/aot-contributions.yml`](../.github/workflows/aot-contributions.yml) keeps [`assets/github-contribution-grid-snake.svg`](../assets/github-contribution-grid-snake.svg) synchronized daily via `Platane/snk@v3` using the exact AoT palette (`#EDE8DE` snake and `#141920,#1F3144,#2F4D66,#9D2925,#D4A156` contribution levels).
