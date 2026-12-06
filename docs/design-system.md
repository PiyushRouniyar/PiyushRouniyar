# THE RUMBLING — VISUAL DESIGN SYSTEM

Design specification for **Piyush Rouniyar's** Attack on Titan ("The Rumbling") GitHub Profile Portfolio (`PiyushRouniyar/PiyushRouniyar`).

---

## 1. Narrative & Art Direction

- **Central Motif:** Eren Yeager's Founding Titan leading the Rumbling — monumental skeletal scale, marching columns of Colossal Titans, billowing volcanic steam, ember-lit clouds, and desolate horizons.
- **Tone:** High-budget dark anime cinematography merged with a restrained, classified military intelligence archive.
- **Visual Rules:**
  - Never substitute an ordinary muscular Titan for Eren's Founding Titan; preserve the recognizable towering bone ribcage cathedral, elongated articulated spine, and diminutive skull head at the front apex.
  - Keep crimson strictly as an accent color against deep obsidian and charcoal surfaces.
  - Zero text embedded inside hero, landscape, or document-texture artwork.
  - Zero generic SaaS gradients, zero cluttered badges, zero unrelated character collages.

---

## 2. Color Palette

| Token | Name | Hex | Role |
|---|---|---|---|
| `--bg-void` | Absolute Black | `#090909` | Primary canvas background, card foundations |
| `--bg-charcoal` | Deep Charcoal | `#141414` | Surface cards, intelligence panels |
| `--bg-slate` | Secondary Charcoal | `#1D1A19` | Elevated borders, subtle contrast layers |
| `--accent-crimson-dark` | Dark Crimson | `#741B1B` | Frame borders, deep atmospheric shadows |
| `--accent-blood` | Blood Red | `#9D2925` | Primary highlights, status marks, active accents |
| `--accent-ember` | Burnt Orange | `#B65A34` | Rim light, steam glow, embers |
| `--text-ash` | Ash Grey | `#77736F` | Muted metadata, timestamps, coordinates |
| `--text-bone` | Bone White | `#D7D0C4` | Display headings, skeletal highlights |
| `--text-parchment` | Muted Parchment | `#B9AE99` | Subtitles, military classifications |
| `--text-primary` | Main Text | `#E9E5DC` | Primary readable copy |

---

## 3. Typography & Hierarchy

Because GitHub README rendering strips arbitrary CSS `@font-face` rules, typography is handled in two layers:

1. **In-README Native Markdown & HTML Hierarchy:**
   - Uppercase display headings (`<h1>`, `<h2>`, `<h3>`) paired with monospace-styled military identifiers (`<code>`, `<kbd>`).
   - High-contrast text hierarchy with generous vertical rhythm and clean `<table>` grids strictly where horizontal alignment improves readability.
2. **Generated Asset & External Badge Typography:**
   - **Cinematic Display:** Cinzel / serif-inspired uppercase letterforms (when rendered in custom plates/SVG cards).
   - **Military Metadata:** `IBM Plex Mono` / `JetBrains Mono` for dossier codes (`PR-001`), sector tags, and stack tokens.
   - **Body / Interface:** `Space Grotesk` / `Inter` / `DM Sans` proportions for crisp readability on desktop and mobile.

---

## 4. Layout & Section Architecture

1. **Section 00 — Opening Cinematic Experience:** Full-width 3:1 `eren-rumbling-hero.gif` centerpiece, identity block (`PIYUSH ROUNIYAR — FULL-STACK & AI ENGINEER`), military metadata line (`PR-001`), and minimal contact badges.
2. **Section 01 — 01 / PERSONNEL FILE:** Two-column dossier pairing Eren Founding Titan portrait (`founding-titan.png`) with verified bio, specialization, interests, and availability.
3. **Section 02 — 02 / TECHNOLOGY ARSENAL:** Categorized inventory (Frontend, Backend, Database, AI & Data, Tools & 3D) displaying only repository-verified technologies.
4. **Section 03 — 03 / CLASSIFIED OPERATIONS:** `colossal-army.gif` transition + dark mission cards featuring custom project thumbnails, verified statuses, stacks, repository links, and verified live URLs.
5. **Section 04 — 04 / EXPEDITION RECORDS:** `apocalyptic-landscape.gif` banner + verified milestones and hackathon records.
6. **Section 05 — 05 / GITHUB INTELLIGENCE:** Crimson-themed live GitHub stats, language breakdown, streak telemetry, and the repository's auto-updated crimson contribution snake (`github-contribution-grid-snake.svg`).
7. **Section 06 — 06 / CURRENT OPERATIONS:** Easy-to-maintain YAML intelligence block covering active building, learning, exploration, and open collaboration tracks.
8. **Section 07 — FINAL TRANSMISSION:** `rumbling-footer.gif`, closing quote (`"THE WORLD IS MUCH LARGER BEYOND THE WALLS."`), contact links, and `founding-titan-emblem.png` insignia.

---

## 5. GitHub Compatibility & Performance Constraints

- **Allowed:** Standard Markdown, GitHub-flavored HTML (`<div>`, `<table>`, `<tr>`, `<td>`, `<p>`, `<img>`, `<a href>`, `<details>`, `<code>`, `<br>`), relative `./assets/...` paths, animated GIFs, verified HTTPS SVG badges/widgets.
- **Prohibited:** Custom `<style>`/`<script>`, JavaScript, unsupported video tags, WebP animations, external widgets returning 4xx/5xx errors.
- **Asset Size Budgets:**
  - Hero GIF (`eren-rumbling-hero.gif`): `<= 5 MB` (target `~3.0–4.5 MB`)
  - Supporting GIFs (`colossal-army.gif`, `apocalyptic-landscape.gif`, `rumbling-footer.gif`): `<= 3 MB` (target `~1.5–2.5 MB`)
  - Dividers & ambient strips (`rumbling-divider.gif`, `ash-steam.gif`): `< 500 KB`
  - Total `assets/` footprint: `< 15 MB`
