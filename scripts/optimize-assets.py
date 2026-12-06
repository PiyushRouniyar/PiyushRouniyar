"""Optimize static PNG and animated GIF assets for GitHub README performance budgets."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Iterable

from PIL import Image, ImageSequence

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"

# Byte budgets matching docs/design-system.md
GIF_BUDGETS_MB: dict[str, float] = {
    "eren-rumbling-hero.gif": 4.2,
    "colossal-army.gif": 1.65,
    "apocalyptic-landscape.gif": 1.55,
    "rumbling-footer.gif": 1.65,
    "rumbling-divider.gif": 0.45,
    "ash-steam.gif": 0.40,
}
DEFAULT_GIF_BUDGET_MB = 2.5
TOTAL_ASSETS_BUDGET_MB = 15.0


def build_global_palette(frames: list[Image.Image], colors: int) -> Image.Image:
    """Build a single shared adaptive palette image from sampled frames to avoid flicker."""
    sample_indices = sorted({0, len(frames) // 4, len(frames) // 2, (3 * len(frames)) // 4, len(frames) - 1})
    w, h = frames[0].size
    strip = Image.new("RGB", (w, h * len(sample_indices)))
    for idx, frame_idx in enumerate(sample_indices):
        strip.paste(frames[frame_idx].convert("RGB"), (0, idx * h))
    return strip.quantize(colors=colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)


def save_optimized_gif(
    frames: list[Image.Image],
    durations: list[int],
    dest: Path,
    colors: int,
    dither: Image.Dither = Image.Dither.FLOYDSTEINBERG,
) -> int:
    """Quantize frames against a shared global palette and save an optimized looping GIF."""
    palette_img = build_global_palette(frames, colors=colors)
    quantized = [
        f.convert("RGB").quantize(palette=palette_img, dither=dither)
        for f in frames
    ]
    quantized[0].save(
        dest,
        save_all=True,
        append_images=quantized[1:],
        optimize=True,
        loop=0,
        duration=durations,
        disposal=2,
    )
    return dest.stat().st_size


def optimize_gif(path: Path, max_mb: float) -> tuple[int, int, str]:
    """Optimize an animated GIF until it sits safely below max_mb."""
    before = path.stat().st_size
    max_bytes = int(max_mb * 1024 * 1024)

    with Image.open(path) as img:
        frames: list[Image.Image] = []
        durations: list[int] = []
        for frame in ImageSequence.Iterator(img):
            frames.append(frame.convert("RGB"))
            durations.append(int(frame.info.get("duration", 70) or 70))

    if len(frames) <= 1:
        return before, before, "skipped (single frame)"

    # Progressive palette / subtle frame-decimation ladder to preserve smooth framerate first
    attempts: list[tuple[int, int, Image.Dither]] = [
        (160, 1, Image.Dither.FLOYDSTEINBERG),
        (128, 1, Image.Dither.FLOYDSTEINBERG),
        (112, 1, Image.Dither.FLOYDSTEINBERG),
        (112, 1, Image.Dither.NONE),
        (96, 1, Image.Dither.NONE),
        (128, 2, Image.Dither.FLOYDSTEINBERG),
    ]

    chosen_note = "no change"
    best_size = before
    tmp_path = path.with_suffix(".opt.tmp.gif")

    try:
        for colors, stride, dither in attempts:
            sub_frames = frames[::stride]
            sub_durations = [
                sum(durations[i : i + stride]) for i in range(0, len(durations), stride)
            ]
            size = save_optimized_gif(sub_frames, sub_durations, tmp_path, colors=colors, dither=dither)
            chosen_note = f"{colors} colors, stride={stride}, dither={dither.name}"
            if size < best_size or before > max_bytes:
                best_size = size
                tmp_path.replace(path)
            if size <= max_bytes:
                break
        if tmp_path.exists():
            tmp_path.unlink()
    finally:
        if tmp_path.exists():
            tmp_path.unlink()

    after = path.stat().st_size
    return before, after, chosen_note


def optimize_png(path: Path) -> tuple[int, int]:
    """Losslessly re-compress a PNG asset with maximum zlib compression."""
    before = path.stat().st_size
    tmp_path = path.with_suffix(".opt.tmp.png")
    try:
        with Image.open(path) as img:
            mode_img = img.convert("RGBA") if "A" in img.getbands() else img.convert("RGB")
            mode_img.save(tmp_path, format="PNG", optimize=True, compress_level=9)
        after_candidate = tmp_path.stat().st_size
        if after_candidate < before:
            tmp_path.replace(path)
            return before, after_candidate
        tmp_path.unlink()
        return before, before
    finally:
        if tmp_path.exists():
            tmp_path.unlink()


def iter_assets(root: Path) -> Iterable[Path]:
    """Yield all files inside the assets directory sorted deterministically."""
    for p in sorted(root.rglob("*")):
        if p.is_file():
            yield p


def main() -> int:
    parser = argparse.ArgumentParser(description="Optimize PNG and GIF assets for GitHub README.")
    parser.add_argument("--assets-dir", type=Path, default=ASSETS_DIR, help="Path to assets directory")
    args = parser.parse_args()

    total_before = 0
    total_after = 0

    for asset in iter_assets(args.assets_dir):
        if asset.name.endswith("-raw.png"):
            continue
        suffix = asset.suffix.lower()
        if suffix == ".gif":
            budget_mb = GIF_BUDGETS_MB.get(asset.name, DEFAULT_GIF_BUDGET_MB)
            b, a, note = optimize_gif(asset, max_mb=budget_mb)
            total_before += b
            total_after += a
            print(f"[GIF] {asset.relative_to(ROOT)}: {b/1024:.1f} KB -> {a/1024:.1f} KB (budget {budget_mb:.2f} MB | {note})")
        elif suffix == ".png":
            b, a = optimize_png(asset)
            total_before += b
            total_after += a
            print(f"[PNG] {asset.relative_to(ROOT)}: {b/1024:.1f} KB -> {a/1024:.1f} KB")
        else:
            sz = asset.stat().st_size
            total_before += sz
            total_after += sz
            print(f"[OTHER] {asset.relative_to(ROOT)}: {sz/1024:.1f} KB")

    total_mb = total_after / (1024 * 1024)
    print(f"\nTotal optimized asset footprint: {total_before/(1024*1024):.2f} MB -> {total_mb:.2f} MB (limit {TOTAL_ASSETS_BUDGET_MB:.2f} MB)")
    if total_mb > TOTAL_ASSETS_BUDGET_MB:
        print("WARNING: Total asset size exceeds 15 MB budget.")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
