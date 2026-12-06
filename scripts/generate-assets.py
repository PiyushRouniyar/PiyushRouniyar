"""Generate and animate all Attack on Titan 'The Rumbling' visual assets.

Uses bespoke image-generator base plates in `scripts/inputs/` for the primary
scenes (Eren Founding Titan Hero, Founding Titan Portrait, Classified Document)
paired with deterministic NumPy/Pillow multi-layer matte compositing, toroidal
FFT steam simulation, and seamless periodic loop animation.
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
INPUTS = ROOT / "scripts" / "inputs"
RUMBLING = ROOT / "assets" / "rumbling"

# Controlled Rumbling Color Palette
C_VOID = (9, 9, 9)
C_CHARCOAL = (20, 20, 20)
C_SLATE = (29, 26, 25)
C_CRIMSON_DARK = (116, 27, 27)
C_BLOOD = (157, 41, 37)
C_EMBER = (182, 90, 52)
C_ASH = (119, 115, 111)
C_BONE = (215, 208, 196)
C_PARCHMENT = (185, 174, 153)
C_TEXT = (233, 229, 220)


def ensure_dirs() -> None:
    """Create all target Rumbling asset directories."""
    for sub in (
        "hero",
        "characters",
        "banners",
        "animations",
        "dividers",
        "backgrounds",
        "emblems",
        "project-cards",
        "thumbnails",
        "static",
    ):
        (RUMBLING / sub).mkdir(parents=True, exist_ok=True)


def get_font(size: int, mono: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """Load clean system font if available for technical fallback/card labels."""
    candidates = (
        [
            r"C:\Windows\Fonts\consola.ttf",
            r"C:\Windows\Fonts\cour.ttf",
        ]
        if mono
        else [
            r"C:\Windows\Fonts\segoeuib.ttf",
            r"C:\Windows\Fonts\segoeui.ttf",
            r"C:\Windows\Fonts\arial.ttf",
        ]
    )
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def periodic_fbm(height: int, width: int, seed: int, power: float = 2.15, cutoff: float = 0.015) -> np.ndarray:
    """Generate a 100% tileable [0, 1] 2D fractional Brownian noise field via FFT."""
    rng = np.random.default_rng(seed)
    white = rng.standard_normal((height, width))
    fy = np.fft.fftfreq(height)[:, None]
    fx = np.fft.rfftfreq(width)[None, :]
    freq = np.sqrt(fx * fx + fy * fy)
    envelope = 1.0 / np.power(freq * freq + cutoff * cutoff, power / 2.0)
    envelope[0, 0] = 0.0
    spec = np.fft.rfft2(white) * envelope
    field = np.fft.irfft2(spec, s=(height, width))
    field -= field.min()
    field /= field.max() + 1e-8
    return field.astype(np.float32)


def roll_periodic(arr: np.ndarray, dy: float, dx: float) -> np.ndarray:
    """Smoothly shift a tileable 2D array with bilinear interpolation modulo size."""
    h, w = arr.shape[:2]
    y0 = int(math.floor(dy))
    x0 = int(math.floor(dx))
    fy = dy - y0
    fx = dx - x0
    a00 = np.roll(np.roll(arr, y0 % h, axis=0), x0 % w, axis=1)
    a01 = np.roll(np.roll(arr, y0 % h, axis=0), (x0 + 1) % w, axis=1)
    a10 = np.roll(np.roll(arr, (y0 + 1) % h, axis=0), x0 % w, axis=1)
    a11 = np.roll(np.roll(arr, (y0 + 1) % h, axis=0), (x0 + 1) % w, axis=1)
    return (
        a00 * (1 - fy) * (1 - fx)
        + a01 * (1 - fy) * fx
        + a10 * fy * (1 - fx)
        + a11 * fy * fx
    )


def grade_rumbling(img: Image.Image, vignette_strength: float = 0.35, crimson_tint: float = 0.06) -> Image.Image:
    """Apply consistent obsidian-charcoal-crimson Rumbling color grading and edge vignette."""
    arr = np.asarray(img.convert("RGB"), dtype=np.float32) / 255.0
    arr = np.clip((arr - 0.02) * 1.04, 0.0, 1.0)
    arr = np.power(arr, 1.03)
    lum = 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]
    mid_mask = np.clip(1.0 - np.abs(lum - 0.45) * 2.0, 0.0, 1.0)[..., None]
    arr[..., 0] = np.clip(arr[..., 0] + crimson_tint * mid_mask[..., 0], 0.0, 1.0)
    arr[..., 2] = np.clip(arr[..., 2] * (1.0 - 0.05 * mid_mask[..., 0]), 0.0, 1.0)

    h, w = arr.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = (xx / max(w - 1, 1)) * 2.0 - 1.0
    ny = (yy / max(h - 1, 1)) * 2.0 - 1.0
    rad = np.sqrt(nx * nx * 0.85 + ny * ny * 1.15)
    vig = 1.0 - vignette_strength * np.clip((rad - 0.55) / 0.85, 0.0, 1.0) ** 1.7
    arr = arr * vig[..., None] + (1.0 - vig[..., None]) * (9.0 / 255.0)
    return Image.fromarray((np.clip(arr, 0.0, 1.0) * 255).astype(np.uint8), mode="RGB")


def add_frame_border(img: Image.Image, color: tuple[int, int, int] = C_CRIMSON_DARK) -> Image.Image:
    """Add a clean 1px tactical border around static visual plates."""
    out = img.copy()
    draw = ImageDraw.Draw(out)
    w, h = out.size
    draw.rectangle([0, 0, w - 1, h - 1], outline=color, width=1)
    return out


def build_hero_base() -> tuple[Image.Image, np.ndarray]:
    """Produce exact 3:1 (1800x600) Eren Founding Titan Hero without clipping or mirror artifacts."""
    raw = Image.open(INPUTS / "eren-rumbling-hero-raw.jpg").convert("RGB")
    rw, rh = raw.size  # 1376 x 768
    y_top = int(rh * 0.095)
    y_bot = int(rh * 0.845)
    band = raw.crop((0, y_top, rw, y_bot))  # 1376 x 576
    bh = band.height
    target_w = bh * 3  # 1728 for exact 3:1
    left_ext = 224
    right_ext = target_w - rw - left_ext  # 128

    arr = np.asarray(band, dtype=np.float32)
    canvas = np.zeros((bh, target_w, 3), dtype=np.float32)
    canvas[:, left_ext : left_ext + rw, :] = arr

    # Non-mirrored translated Colossal Titan extension on the left (strictly x < 295 so Eren's tail is excluded)
    blend_w = 80
    left_src = arr[:, 15 : 15 + left_ext + blend_w, :]
    # Subtle downward shift & mist tint on extended left column
    left_shifted = np.roll(left_src, 5, axis=0)
    alpha_l = np.linspace(0.0, 1.0, blend_w, dtype=np.float32)[None, :, None]
    alpha_l = 0.5 - 0.5 * np.cos(alpha_l * math.pi)
    canvas[:, :left_ext, :] = left_shifted[:, :left_ext, :]
    canvas[:, left_ext : left_ext + blend_w, :] = (
        left_shifted[:, left_ext : left_ext + blend_w, :] * (1.0 - alpha_l)
        + arr[:, :blend_w, :] * alpha_l
    )

    # Non-mirrored distant Titan extension on the right (strictly x >= 1168 so Eren's skull/hair is excluded)
    right_src = arr[:, rw - (right_ext + blend_w) : rw, :]
    right_shifted = np.roll(right_src, 4, axis=0)
    alpha_r = np.linspace(1.0, 0.0, blend_w, dtype=np.float32)[None, :, None]
    alpha_r = 0.5 - 0.5 * np.cos(alpha_r * math.pi)
    seam_x = left_ext + rw - blend_w
    canvas[:, left_ext + rw :, :] = right_shifted[:, blend_w:, :]
    canvas[:, seam_x : seam_x + blend_w, :] = (
        arr[:, rw - blend_w :, :] * alpha_r
        + right_shifted[:, :blend_w, :] * (1.0 - alpha_r)
    )

    # Paint organic FBM crimson smoke veil softly across the two seam bands & outer edges
    cloud = periodic_fbm(bh, target_w, seed=55, power=2.2, cutoff=0.016)
    xx_norm = np.linspace(0.0, 1.0, target_w, dtype=np.float32)[None, :]
    yy_norm = np.linspace(0.0, 1.0, bh, dtype=np.float32)[:, None]
    seam1 = np.exp(-((xx_norm - (left_ext / target_w)) / 0.05) ** 2) * (1.0 - 0.6 * yy_norm)
    seam2 = np.exp(-((xx_norm - (seam_x / target_w)) / 0.04) ** 2) * (1.0 - 0.6 * yy_norm)
    edge_fog = np.clip((0.06 - xx_norm) / 0.06, 0.0, 1.0) * 0.25 + np.clip((xx_norm - 0.94) / 0.06, 0.0, 1.0) * 0.25
    veil = np.clip((seam1 + seam2) * 0.28 * cloud + edge_fog, 0.0, 0.45)[..., None]
    smoke_col = np.array([48.0, 18.0, 16.0], dtype=np.float32)
    canvas = canvas * (1.0 - veil) + smoke_col * veil

    hero_1800 = Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8)).resize(
        (1800, 600), Image.Resampling.LANCZOS
    )
    hero_1800 = grade_rumbling(hero_1800, vignette_strength=0.28, crimson_tint=0.05)

    # Protection mask around Eren's Founding Titan (off-center right)
    yy, xx_px = np.mgrid[0:600, 0:1800].astype(np.float32)
    ex = (xx_px - 1800 * 0.61) / (1800 * 0.27)
    ey = (yy - 600 * 0.46) / (600 * 0.42)
    eren_zone = np.clip(1.0 - np.sqrt(ex * ex + ey * ey), 0.0, 1.0)
    mask = np.clip(eren_zone * 1.4, 0.0, 1.0)
    return hero_1800, mask


def build_founding_titan_portrait() -> Image.Image:
    """Build Asset 02: Eren Founding Titan vertical portrait (520x748)."""
    raw = Image.open(INPUTS / "founding-titan-raw.jpg").convert("RGB")
    portrait = raw.resize((520, 775), Image.Resampling.LANCZOS).crop((0, 10, 520, 758))
    portrait = grade_rumbling(portrait, vignette_strength=0.38, crimson_tint=0.06)
    return add_frame_border(portrait, C_CRIMSON_DARK)


def build_classified_document() -> Image.Image:
    """Build Asset 07: Weathered classified military document texture (960x240, no text)."""
    raw = Image.open(INPUTS / "classified-document-raw.jpg").convert("RGB")
    rw, rh = raw.size
    crop = raw.crop((0, int(rh * 0.14), rw, int(rh * 0.60))).resize((960, 240), Image.Resampling.LANCZOS)
    doc = grade_rumbling(crop, vignette_strength=0.34, crimson_tint=0.03)
    return add_frame_border(doc, C_SLATE)


def build_founding_titan_emblem() -> Image.Image:
    """Build Asset 05: Supersampled minimalist Founding Titan skeletal military insignia (512x512)."""
    s = 2048
    img = Image.new("RGBA", (s, s), (*C_VOID, 255))
    draw = ImageDraw.Draw(img)
    cx, cy = s // 2, s // 2

    draw.ellipse([cx - 860, cy - 860, cx + 860, cy + 860], outline=(*C_SLATE, 255), width=6)
    draw.ellipse([cx - 820, cy - 820, cx + 820, cy + 820], outline=(*C_CRIMSON_DARK, 220), width=10)
    draw.ellipse([cx - 720, cy - 720, cx + 720, cy + 720], outline=(*C_ASH, 110), width=4)

    for deg in range(0, 360, 15):
        ang = math.radians(deg)
        r0 = 820
        r1 = 875 if deg % 45 == 0 else 845
        col = (*C_BLOOD, 255) if deg % 90 == 0 else (*C_ASH, 180)
        w = 8 if deg % 45 == 0 else 4
        draw.line(
            [cx + r0 * math.cos(ang), cy + r0 * math.sin(ang), cx + r1 * math.cos(ang), cy + r1 * math.sin(ang)],
            fill=col,
            width=w,
        )

    for deg in (45, 135, 225, 315):
        ang = math.radians(deg)
        draw.line(
            [cx + 520 * math.cos(ang), cy + 520 * math.sin(ang), cx + 710 * math.cos(ang), cy + 710 * math.sin(ang)],
            fill=(*C_CRIMSON_DARK, 180),
            width=4,
        )

    draw.line([cx, cy - 610, cx, cy + 580], fill=(*C_BONE, 240), width=16)
    for idx, y in enumerate(range(cy - 540, cy + 540, 96)):
        r = 22 if idx % 2 == 0 else 15
        fill_c = (*C_BLOOD, 255) if idx in (1, 2) else (*C_VOID, 255)
        draw.polygon([(cx, y - r), (cx + r, y), (cx, y + r), (cx - r, y)], fill=fill_c, outline=(*C_BONE, 255), width=6)

    for idx in range(8):
        y_top = cy - 410 + idx * 82
        span_x = 580 - idx * 36
        drop_y = 460 - idx * 24
        width = 16 if idx < 4 else 12
        col = (*C_BONE, 235) if idx < 6 else (*C_PARCHMENT, 200)
        for sign in (-1, 1):
            pts = []
            for step in range(41):
                t = step / 40.0
                bx = cx + sign * (span_x * math.sin(t * math.pi * 0.56) * (1.0 - 0.14 * t * t))
                by = y_top + drop_y * (t ** 1.45) - 60 * math.sin(t * math.pi)
                pts.append((bx, by))
            draw.line(pts, fill=col, width=width, joint="curve")

    for sign in (-1, 1):
        draw.line(
            [(cx + sign * 120, cy - 390), (cx + sign * 255, cy - 230), (cx + sign * 235, cy + 85), (cx + sign * 215, cy + 310)],
            fill=(*C_PARCHMENT, 230),
            width=10,
        )
        draw.ellipse([cx + sign * 255 - 16, cy - 230 - 16, cx + sign * 255 + 16, cy - 230 + 16], fill=(*C_BLOOD, 255))

    skull = [
        (cx, cy - 585),
        (cx + 68, cy - 510),
        (cx + 46, cy - 415),
        (cx, cy - 380),
        (cx - 46, cy - 415),
        (cx - 68, cy - 510),
    ]
    draw.polygon(skull, fill=(*C_VOID, 255), outline=(*C_BONE, 255), width=12)
    for sign in (-1, 1):
        draw.polygon(
            [(cx + sign * 12, cy - 490), (cx + sign * 42, cy - 505), (cx + sign * 32, cy - 476)],
            fill=(*C_BLOOD, 255),
        )

    return img.convert("RGB").resize((512, 512), Image.Resampling.LANCZOS)


def extract_clean_colossal_strips() -> tuple[Image.Image, Image.Image]:
    """Extract clean Colossal Titan slices from hero without any Eren bone/tail/hair overlap."""
    hero = Image.open(INPUTS / "eren-rumbling-hero-raw.jpg").convert("RGB")
    # Pure marching Colossal phalanx strictly left of Eren's tail (x: 0..305, y: 280..595)
    fg_colossal = hero.crop((0, 280, 305, 595))
    # Distant horizon Colossal line strictly right of Eren's skull (x: 1170..1376, y: 340..570)
    far_colossal = hero.crop((1170, 340, 1376, 570))
    return fg_colossal, far_colossal


def build_colossal_army_base() -> Image.Image:
    """Build Asset 03 static base (960x320, 3:1): pure marching Colossal Titan wall."""
    w, h = 960, 320
    fg_colossal, far_colossal = extract_clean_colossal_strips()

    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    ny = yy / h
    cloud1 = periodic_fbm(h, w, seed=101, power=2.25, cutoff=0.015)
    cloud2 = periodic_fbm(h, w, seed=202, power=2.05, cutoff=0.026)
    clouds = 0.65 * cloud1 + 0.35 * cloud2

    # Seamless glowing crimson-ember storm sky
    sky = np.zeros((h, w, 3), dtype=np.float32)
    horizon_glow = np.exp(-((ny - 0.56) / 0.28) ** 2)
    sky[..., 0] = 14 + 145 * horizon_glow + 85 * clouds * (0.35 + 0.65 * horizon_glow)
    sky[..., 1] = 9 + 46 * (horizon_glow ** 1.4) + 25 * clouds * horizon_glow
    sky[..., 2] = 9 + 22 * (horizon_glow ** 1.6) + 16 * clouds * 0.35

    canvas = Image.fromarray(np.clip(sky, 0, 255).astype(np.uint8), mode="RGB").convert("RGBA")

    # Background horizon Colossal line (no mirror artifacts; non-uniform scales & offsets)
    far_a = far_colossal.resize((360, 190), Image.Resampling.LANCZOS)
    far_b = far_colossal.resize((400, 200), Image.Resampling.LANCZOS)
    far_c = far_colossal.resize((340, 185), Image.Resampling.LANCZOS)
    for x_pos, y_pos, tile in [(-15, 76, far_a), (305, 72, far_b), (645, 78, far_c)]:
        arr_t = np.asarray(tile, dtype=np.float32)
        th, tw = arr_t.shape[:2]
        sx = np.linspace(0, 1, tw)[None, :]
        sy = np.linspace(0, 1, th)[:, None]
        # Feather top strongly into clouds so there is no rectangular seam
        fade_x = np.clip(np.minimum(sx / 0.18, (1 - sx) / 0.18), 0, 1)
        fade_y = (np.clip(sy / 0.34, 0, 1) ** 1.5) * np.clip((1 - sy) / 0.18, 0, 1)
        alpha = (fade_x * fade_y * 205).astype(np.uint8)
        canvas.alpha_composite(Image.fromarray(np.dstack([arr_t.astype(np.uint8), alpha]), mode="RGBA"), (x_pos, y_pos))

    # Main marching Colossal Titan columns across width (scaled differently & smoothly feathered)
    m_left = fg_colossal.resize((350, 268), Image.Resampling.LANCZOS)
    m_mid1 = fg_colossal.crop((15, 5, 295, 305)).resize((325, 260), Image.Resampling.LANCZOS)
    m_mid2 = fg_colossal.crop((0, 0, 280, 310)).resize((340, 272), Image.Resampling.LANCZOS)
    m_right = fg_colossal.crop((25, 8, 305, 310)).resize((330, 262), Image.Resampling.LANCZOS)
    for x_pos, y_pos, tile in [(-20, 46, m_left), (235, 54, m_mid1), (465, 42, m_mid2), (695, 50, m_right)]:
        t_arr = np.asarray(tile, dtype=np.float32)
        th, tw = t_arr.shape[:2]
        sx = np.linspace(0, 1, tw)[None, :]
        sy = np.linspace(0, 1, th)[:, None]
        fade_x = np.clip(np.minimum(sx / 0.18, (1 - sx) / 0.18), 0, 1)
        fade_y = (np.clip(sy / 0.36, 0, 1) ** 1.4) * np.clip((1 - sy) / 0.14, 0, 1)
        alpha = (fade_x * fade_y * 235).astype(np.uint8)
        canvas.alpha_composite(Image.fromarray(np.dstack([t_arr.astype(np.uint8), alpha]), mode="RGBA"), (x_pos, y_pos))

    # Thick rising steam blanket & scorched wasteland ground
    base_rgb = np.asarray(canvas.convert("RGB"), dtype=np.float32)
    steam = periodic_fbm(h, w, seed=303, power=2.3, cutoff=0.019)
    steam_band = np.exp(-((ny - 0.74) / 0.16) ** 2) * (0.40 + 0.60 * steam)
    base_rgb = base_rgb * (1 - 0.50 * steam_band[..., None]) + np.array([152, 130, 120], dtype=np.float32) * (0.50 * steam_band[..., None])

    ridge_noise = 0.025 * np.sin(xx * 0.025) + 0.018 * np.cos(xx * 0.055) + 0.025 * steam[h // 2, :]
    ground_mask = np.clip((ny - (0.86 + ridge_noise)) / 0.03, 0.0, 1.0)[..., None]
    base_rgb = base_rgb * (1.0 - ground_mask) + np.array([11, 9, 9], dtype=np.float32) * ground_mask

    img = Image.fromarray(np.clip(base_rgb, 0, 255).astype(np.uint8), mode="RGB")
    return grade_rumbling(img, vignette_strength=0.35, crimson_tint=0.05)


def build_apocalyptic_landscape_base() -> Image.Image:
    """Build Asset 04 static base (960x320, 3:1): Rumbling approaching shattered Wall & district."""
    w, h = 960, 320
    _, far_colossal = extract_clean_colossal_strips()

    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    ny = yy / h
    nx = xx / w

    sky_noise = periodic_fbm(h, w, seed=404, power=2.15, cutoff=0.014)
    smoke_noise = periodic_fbm(h, w, seed=505, power=2.3, cutoff=0.022)

    sky = np.zeros((h, w, 3), dtype=np.float32)
    horizon_glow = np.exp(-((ny - 0.54) / 0.25) ** 2)
    sky[..., 0] = 14 + 158 * horizon_glow + 84 * sky_noise * (0.35 + 0.65 * horizon_glow)
    sky[..., 1] = 9 + 54 * (horizon_glow ** 1.45) + 26 * sky_noise * horizon_glow
    sky[..., 2] = 9 + 20 * (horizon_glow ** 1.6) + 14 * sky_noise * 0.3

    canvas = Image.fromarray(np.clip(sky, 0, 255).astype(np.uint8), mode="RGB").convert("RGBA")

    # Distant Colossal Titans looming across horizon behind mountain range
    t1 = far_colossal.resize((410, 175), Image.Resampling.LANCZOS)
    t2 = far_colossal.crop((15, 0, 195, 220)).resize((355, 165), Image.Resampling.LANCZOS)
    for x_pos, y_pos, tile in [(240, 52, t1), (560, 58, t2)]:
        arr_t = np.asarray(tile, dtype=np.float32)
        th, tw = arr_t.shape[:2]
        sx = np.linspace(0, 1, tw)[None, :]
        sy = np.linspace(0, 1, th)[:, None]
        fade_x = np.clip(np.minimum(sx / 0.22, (1 - sx) / 0.22), 0, 1)
        fade_y = (np.clip(sy / 0.35, 0, 1) ** 1.4) * np.clip((1 - sy) / 0.20, 0, 1)
        alpha = (fade_x * fade_y * 195).astype(np.uint8)
        canvas.alpha_composite(Image.fromarray(np.dstack([arr_t.astype(np.uint8), alpha]), mode="RGBA"), (x_pos, y_pos))

    # Diagonal rising ash/smoke plumes from breached perimeter
    arr = np.asarray(canvas.convert("RGB"), dtype=np.float32)
    plume = np.exp(-((nx - 0.34) / 0.16) ** 2) * np.clip(1.0 - ny / 0.85, 0, 1) * smoke_noise
    plume += np.exp(-((nx - 0.68) / 0.18) ** 2) * np.clip(1.0 - ny / 0.85, 0, 1) * smoke_noise * 0.85
    arr = arr * (1 - 0.48 * plume[..., None]) + np.array([112, 74, 68], dtype=np.float32) * (0.48 * plume[..., None])

    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB")
    draw = ImageDraw.Draw(img)

    # Distant jagged mountain range
    mtn_pts = [(0, h)]
    for x in range(0, w + 16, 16):
        my = 192 + 15 * math.sin(x * 0.011) + 9 * math.cos(x * 0.029) + 5 * math.sin(x * 0.07)
        mtn_pts.append((x, my))
    mtn_pts.append((w, h))
    draw.polygon(mtn_pts, fill=(24, 17, 17))

    # Shattered Wall Maria masonry silhouette on the left flank
    wall_pts = [
        (0, h), (0, 162), (48, 160), (62, 174), (96, 158), (118, 168),
        (134, 195), (168, 206), (195, 224), (265, 240), (w, 242), (w, h),
    ]
    draw.polygon(wall_pts, fill=(14, 11, 11))

    # European/AoT-style pitched rooftops, shattered gables, and broken clock spire in dark silhouette
    roofs = [
        [(310, h), (310, 228), (345, 205), (380, 228), (380, h)],
        [(372, h), (372, 236), (402, 218), (432, 236), (432, h)],
        # Broken clock/bell tower spire silhouette
        [(448, h), (448, 186), (464, 148), (474, 156), (482, 186), (482, h)],
        [(490, h), (490, 232), (528, 208), (566, 232), (566, h)],
        [(575, h), (575, 242), (610, 222), (645, 242), (645, h)],
        [(652, h), (652, 218), (682, 195), (712, 218), (712, h)],
        [(720, h), (720, 234), (758, 212), (796, 234), (796, h)],
        [(804, h), (804, 225), (848, 198), (892, 225), (892, h)],
        [(896, h), (896, 238), (934, 216), (960, 232), (960, h)],
    ]
    for poly in roofs:
        draw.polygon(poly, fill=(10, 9, 9))

    # Subtle glowing ember sparks near shattered rubble base
    rng = np.random.default_rng(77)
    for _ in range(18):
        ex = int(rng.integers(290, 930))
        ey = int(rng.integers(230, 265))
        draw.ellipse([ex - 1, ey - 1, ex + 2, ey + 2], fill=C_EMBER)

    # Dark scorched foreground debris ridge
    draw.polygon([(0, h), (0, 262), (240, 278), (580, 268), (960, 258), (960, h)], fill=C_VOID)
    return grade_rumbling(img, vignette_strength=0.38, crimson_tint=0.05)


def build_footer_base() -> Image.Image:
    """Build Asset 10 static base (960x320, 3:1): Rumbling receding far into crimson fog."""
    hero = Image.open(RUMBLING / "hero" / "eren-rumbling-hero.png").convert("RGB")
    w, h = 960, 320

    # Sky & crimson mist backdrop
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    ny = yy / h
    fog = periodic_fbm(h, w, seed=606, power=2.3, cutoff=0.015)

    backdrop = np.zeros((h, w, 3), dtype=np.float32)
    glow = np.exp(-((ny - 0.48) / 0.26) ** 2)
    backdrop[..., 0] = 12 + 125 * glow + 55 * fog * glow
    backdrop[..., 1] = 9 + 34 * (glow ** 1.5) + 18 * fog * glow
    backdrop[..., 2] = 9 + 20 * (glow ** 1.6) + 12 * fog * 0.4

    canvas = Image.fromarray(np.clip(backdrop, 0, 255).astype(np.uint8), mode="RGB").convert("RGBA")

    # Receding smaller perspective view of Eren & Colossal Titan line veiled in mist
    distant = hero.transpose(Image.Transpose.FLIP_LEFT_RIGHT).resize((760, 254), Image.Resampling.LANCZOS)
    d_arr = np.asarray(distant, dtype=np.float32)
    dh, dw = d_arr.shape[:2]
    sx = np.linspace(0, 1, dw)[None, :]
    sy = np.linspace(0, 1, dh)[:, None]
    edge = np.clip(np.minimum(sx / 0.16, (1 - sx) / 0.16), 0, 1) * np.clip(np.minimum(sy / 0.25, (1 - sy) / 0.22), 0, 1)
    # Atmospheric aerial perspective blend
    d_arr = d_arr * 0.65 + np.array([82.0, 22.0, 20.0], dtype=np.float32) * 0.35
    alpha = (edge * 195).astype(np.uint8)
    canvas.alpha_composite(Image.fromarray(np.dstack([d_arr.astype(np.uint8), alpha]), mode="RGBA"), ((w - dw) // 2, 24))

    arr = np.asarray(canvas.convert("RGB"), dtype=np.float32)
    # Heavy rolling mist veil + scorched foreground footprint earth
    mist = np.exp(-((ny - 0.58) / 0.20) ** 2) * (0.45 + 0.55 * fog)
    arr = arr * (1 - 0.52 * mist[..., None]) + np.array([104.0, 32.0, 28.0], dtype=np.float32) * (0.52 * mist[..., None])
    fg = np.clip((ny - 0.72) / 0.22, 0.0, 1.0)[..., None]
    arr = arr * (1.0 - 0.90 * fg) + np.array([9.0, 9.0, 9.0], dtype=np.float32) * (0.90 * fg)

    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB")
    # Faint smoldering footprint embers blended organically into foreground ash
    ember_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    edraw = ImageDraw.Draw(ember_layer)
    rng = np.random.default_rng(609)
    for _ in range(32):
        ex = int(rng.integers(100, w - 100))
        ey = int(rng.integers(248, 304))
        col = (*C_EMBER, 155) if rng.random() < 0.6 else (*C_BLOOD, 140)
        edraw.ellipse([ex - 3, ey - 1, ex + 3, ey + 1], fill=col)
    from PIL import ImageFilter
    ember_blur = ember_layer.filter(ImageFilter.GaussianBlur(radius=1.2))
    img = Image.alpha_composite(img.convert("RGBA"), ember_blur).convert("RGB")

    return grade_rumbling(img, vignette_strength=0.45, crimson_tint=0.05)


def synthesize_rumbling_gif(
    base_img: Image.Image,
    out_path: Path,
    target_size: tuple[int, int],
    n_frames: int = 24,
    fps: int = 12,
    protect_mask: np.ndarray | None = None,
    march_band: tuple[float, float, float, float] | None = None,
    seed: int = 99,
    steam_strength: float = 0.28,
    ember_count: int = 120,
) -> None:
    """Create a 100% seamless periodic multi-layer animated GIF (steam, march tremor, embers, sky glow)."""
    w, h = target_size
    base = base_img.resize((w, h), Image.Resampling.LANCZOS)
    base_arr = np.asarray(base, dtype=np.float32)

    lum = (0.299 * base_arr[..., 0] + 0.587 * base_arr[..., 1] + 0.114 * base_arr[..., 2]) / 255.0
    fg_silhouette = np.clip((0.18 - lum) / 0.16, 0.0, 1.0)

    if protect_mask is not None:
        pm_img = Image.fromarray((protect_mask * 255).astype(np.uint8)).resize((w, h), Image.Resampling.BILINEAR)
        p_mask = np.asarray(pm_img, dtype=np.float32) / 255.0
    else:
        p_mask = np.zeros((h, w), dtype=np.float32)

    steam_a = periodic_fbm(h, w, seed=seed, power=2.25, cutoff=0.018)
    steam_b = periodic_fbm(h, w, seed=seed + 17, power=2.05, cutoff=0.028)

    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    steam_zone = np.exp(-((yy - 0.65) / 0.28) ** 2)
    sky_zone = np.clip(1.0 - yy / 0.65, 0.0, 1.0) * np.clip((lum - 0.18) / 0.45, 0.0, 1.0)

    rng = np.random.default_rng(seed + 42)
    particles = []
    for _ in range(ember_count):
        particles.append({
            "x0": float(rng.uniform(0, w)),
            "y0": float(rng.uniform(0, h)),
            "vx": float(rng.integers(1, 3) * w * 0.08) * (1 if rng.random() > 0.25 else -1),
            "vy": float(rng.integers(1, 3) * h * 0.28),
            "r": float(rng.uniform(0.9, 2.1)),
            "phase": float(rng.uniform(0.0, 1.0)),
            "is_ember": bool(rng.random() < 0.48),
        })

    frames: list[Image.Image] = []
    duration_ms = int(round(1000 / fps))

    for i in range(n_frames):
        t = i / n_frames
        theta = 2.0 * math.pi * t
        frame = base_arr.copy()

        if march_band is not None:
            x0f, x1f, y0f, y1f = march_band
            x0, x1 = int(w * x0f), int(w * x1f)
            y0, y1 = int(h * y0f), int(h * y1f)
            cols = 4
            cw = max(1, (x1 - x0) // cols)
            for c in range(cols):
                cx0 = x0 + c * cw
                cx1 = x1 if c == cols - 1 else cx0 + cw
                shift_y = int(round(1.3 * math.sin(theta * 2.0 + c * 1.4)))
                if shift_y != 0:
                    slice_orig = base_arr[y0:y1, cx0:cx1, :]
                    slice_shifted = np.roll(slice_orig, shift_y, axis=0)
                    pm_sub = p_mask[y0:y1, cx0:cx1]
                    vy = np.sin(np.linspace(0, math.pi, y1 - y0))[:, None]
                    vx = np.sin(np.linspace(0, math.pi, cx1 - cx0))[None, :]
                    weight = np.clip((1.0 - pm_sub) * vy * vx * 0.9, 0.0, 1.0)[..., None]
                    frame[y0:y1, cx0:cx1, :] = frame[y0:y1, cx0:cx1, :] * (1.0 - weight) + slice_shifted * weight

        rumble = 0.45 * math.sin(theta * 2.0)
        if abs(rumble) > 0.25:
            dy_pix = 1 if rumble > 0 else -1
            tremor = np.roll(frame, dy_pix, axis=0)
            t_w = np.clip((yy - 0.45) / 0.4, 0.0, 0.30)[..., None]
            frame = frame * (1.0 - t_w) + tremor * t_w

        s1 = roll_periodic(steam_a, dy=-t * h * 1.0, dx=t * w * 0.16)
        s2 = roll_periodic(steam_b, dy=-t * h * 2.0, dx=-t * w * 0.08)
        steam_val = np.clip((0.62 * s1 + 0.38 * s2 - 0.32) / 0.68, 0.0, 1.0)
        steam_alpha = steam_strength * steam_val * steam_zone * (1.0 - 0.78 * fg_silhouette) * (1.0 - 0.45 * p_mask)
        steam_color = np.array([186.0, 150.0, 140.0], dtype=np.float32)
        frame = frame * (1.0 - steam_alpha[..., None]) + steam_color * steam_alpha[..., None]

        glow_pulse = 0.06 * math.sin(theta) + 0.03 * math.cos(2.0 * theta)
        frame[..., 0] = np.clip(frame[..., 0] * (1.0 + glow_pulse * sky_zone), 0, 255)
        frame[..., 1] = np.clip(frame[..., 1] * (1.0 + 0.55 * glow_pulse * sky_zone), 0, 255)

        pil_frame = Image.fromarray(np.clip(frame, 0, 255).astype(np.uint8), mode="RGB").convert("RGBA")
        overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        odraw = ImageDraw.Draw(overlay)
        for p in particles:
            px = (p["x0"] + p["vx"] * t) % w
            py = (p["y0"] - p["vy"] * t) % h
            twinkle = math.sin(math.pi * ((t + p["phase"]) % 1.0)) ** 1.3
            alpha = int(210 * twinkle)
            if alpha < 12:
                continue
            r = p["r"]
            if p["is_ember"]:
                odraw.ellipse([px - r, py - r, px + r, py + r], fill=(232, 118, 58, alpha))
            else:
                odraw.ellipse([px - r * 0.9, py - r * 0.6, px + r * 0.9, py + r * 0.6], fill=(145, 138, 132, int(alpha * 0.65)))

        frames.append(Image.alpha_composite(pil_frame, overlay).convert("RGB"))

    frames[0].save(
        out_path,
        save_all=True,
        append_images=frames[1:],
        optimize=True,
        loop=0,
        duration=[duration_ms] * len(frames),
        disposal=2,
    )


def build_rumbling_divider_gif() -> None:
    """Build Asset 06: Thin horizontal marching Colossal silhouette divider (1050x44)."""
    w, h = 1050, 44
    n_frames = 24
    fps = 12
    duration_ms = int(round(1000 / fps))

    steam_tile = periodic_fbm(h, w, seed=711, power=2.1, cutoff=0.04)
    rng = np.random.default_rng(712)
    titan_x = [60, 140, 215, 305, 390, 480, 565, 655, 745, 830, 915, 998]
    titan_h = [24, 26, 22, 27, 24, 26, 25, 27, 23, 26, 24, 25]
    embs = [(float(rng.uniform(0, w)), float(rng.uniform(4, h - 4)), float(rng.uniform(0.0, 1.0))) for _ in range(44)]

    frames: list[Image.Image] = []
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    glow = np.exp(-((yy - 0.62) / 0.28) ** 2)

    for i in range(n_frames):
        t = i / n_frames
        theta = 2.0 * math.pi * t
        arr = np.zeros((h, w, 3), dtype=np.float32)
        arr[..., :] = np.array(C_VOID, dtype=np.float32)

        s = roll_periodic(steam_tile, dy=-t * h, dx=t * w * 0.25)
        arr[..., 0] += glow * (44 + 48 * s)
        arr[..., 1] += glow * (10 + 15 * s)
        arr[..., 2] += glow * (10 + 10 * s)

        # Render silhouettes at 2x scale for crisp rounded shoulders and domed craniums
        sil = Image.new("RGBA", (w * 2, h * 2), (0, 0, 0, 0))
        sdraw = ImageDraw.Draw(sil)
        for idx, (tx, th_val) in enumerate(zip(titan_x, titan_h)):
            stride = 1.4 * math.sin(theta * 2.0 + idx * 1.1)
            bx = tx * 2
            by = (h - 2) * 2
            top = int((h - 3 - th_val + stride) * 2)
            # Rounded head
            sdraw.ellipse([bx - 8, top, bx + 8, top + 18], fill=(11, 9, 9, 255))
            # Neck & sloped anatomical traps/shoulders/torso
            sdraw.polygon(
                [
                    (bx - 28, by), (bx - 25, top + 24), (bx - 16, top + 17),
                    (bx - 6, top + 14), (bx + 6, top + 14), (bx + 16, top + 17),
                    (bx + 25, top + 24), (bx + 28, by),
                ],
                fill=(11, 9, 9, 255),
            )
        sil_1x = sil.resize((w, h), Image.Resampling.LANCZOS)

        img = Image.alpha_composite(
            Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB").convert("RGBA"),
            sil_1x,
        ).convert("RGB")
        draw = ImageDraw.Draw(img)

        draw.line([(0, h - 2), (w, h - 2)], fill=C_CRIMSON_DARK, width=1)
        for ex, ey, ph in embs:
            px = (ex + t * 90) % w
            py = (ey - t * h) % h
            tw = math.sin(math.pi * ((t + ph) % 1.0))
            if tw > 0.35:
                c = int(120 + 110 * tw)
                draw.point((int(px), int(py)), fill=(c, int(c * 0.4), int(c * 0.2)))

        frames.append(img)

    frames[0].save(
        RUMBLING / "dividers" / "rumbling-divider.gif",
        save_all=True,
        append_images=frames[1:],
        optimize=True,
        loop=0,
        duration=[duration_ms] * len(frames),
        disposal=2,
    )


def build_ash_steam_gif() -> None:
    """Build Asset 08: Subtle obsidian ash, smoke wisps & embers strip (1050x68)."""
    w, h = 1050, 68
    n_frames = 24
    fps = 12
    duration_ms = int(round(1000 / fps))
    steam = periodic_fbm(h, w, seed=811, power=2.2, cutoff=0.028)
    rng = np.random.default_rng(812)
    motes = [
        (float(rng.uniform(0, w)), float(rng.uniform(0, h)), float(rng.uniform(0.6, 1.3)), float(rng.uniform(0, 1)), rng.random() < 0.52)
        for _ in range(95)
    ]

    frames: list[Image.Image] = []
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    fade_v = np.sin(yy * math.pi)

    for i in range(n_frames):
        t = i / n_frames
        s = roll_periodic(steam, dy=-t * h, dx=t * w * 0.25)
        smoke = np.clip((s - 0.34) / 0.66, 0.0, 1.0) * fade_v
        arr = np.zeros((h, w, 3), dtype=np.float32)
        arr[..., 0] = 9 + 50 * smoke
        arr[..., 1] = 9 + 22 * smoke
        arr[..., 2] = 9 + 20 * smoke
        img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB")
        draw = ImageDraw.Draw(img)
        for x0, y0, r, ph, ember in motes:
            px = (x0 + t * 105) % w
            py = (y0 - t * h) % h
            tw = math.sin(math.pi * ((t + ph) % 1.0)) ** 1.4
            if tw < 0.22:
                continue
            col = (int(220 * tw), int(98 * tw), int(46 * tw)) if ember else (int(128 * tw), int(122 * tw), int(116 * tw))
            if r < 1.0:
                draw.point((int(px), int(py)), fill=col)
            else:
                draw.ellipse([px - r, py - r * 0.8, px + r, py + r * 0.8], fill=col)
        frames.append(img)

    frames[0].save(
        RUMBLING / "animations" / "ash-steam.gif",
        save_all=True,
        append_images=frames[1:],
        optimize=True,
        loop=0,
        duration=[duration_ms] * len(frames),
        disposal=2,
    )


def project_card_canvas(doc_tex: Image.Image, w: int = 1520, h: int = 720) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    """Create 2x supersampled dark weathered project card canvas."""
    tex = doc_tex.resize((w, h), Image.Resampling.LANCZOS)
    arr = np.asarray(tex, dtype=np.float32) * 0.35 + np.array([9, 9, 9], dtype=np.float32) * 0.65
    img = Image.fromarray(arr.astype(np.uint8), mode="RGB")
    draw = ImageDraw.Draw(img)
    for gx in range(80, w, 80):
        draw.line([(gx, 0), (gx, h)], fill=(20, 18, 18), width=2)
    for gy in range(80, h, 80):
        draw.line([(0, gy), (w, gy)], fill=(20, 18, 18), width=2)
    return img, draw


def finalize_card(img: Image.Image, draw: ImageDraw.ImageDraw, tag: str) -> Image.Image:
    """Apply tactical corner brackets, sector tag, downsample 2x -> 760x360, and add 1px border."""
    w, h = img.size
    b = 34
    for (x, y, sx, sy) in [(28, 28, 1, 1), (w - 29, 28, -1, 1), (28, h - 29, 1, -1), (w - 29, h - 29, -1, -1)]:
        draw.line([(x, y), (x + sx * b, y)], fill=C_BLOOD, width=4)
        draw.line([(x, y), (x, y + sy * b)], fill=C_BLOOD, width=4)
    font = get_font(28, mono=True)
    draw.text((54, h - 66), tag, fill=C_ASH, font=font)
    out = img.resize((760, 360), Image.Resampling.LANCZOS)
    return add_frame_border(out, C_CRIMSON_DARK)


def build_project_cards(doc_tex: Image.Image) -> None:
    """Build Asset 09: Six supersampled (760x360) cohesive dark cinematic project card thumbnails."""
    w, h = 1520, 720

    # 1. PlateFlow
    img, draw = project_card_canvas(doc_tex, w, h)
    for tx, ty in [(220, 210), (450, 210), (220, 430), (450, 430)]:
        draw.rounded_rectangle([tx - 65, ty - 50, tx + 65, ty + 50], radius=12, fill=C_CHARCOAL, outline=C_SLATE, width=4)
        draw.ellipse([tx - 18, ty - 18, tx + 18, ty + 18], outline=C_PARCHMENT, width=4)
    draw.ellipse([450 - 18, 210 - 18, 450 + 18, 210 + 18], fill=C_BLOOD, outline=C_EMBER, width=4)
    qx, qy, cell = 675, 175, 25
    pattern = [
        "1111101011111", "1000100110001", "1010101010101", "1000101110001", "1111100111111",
        "0000011000000", "1011010101101", "0110101100010", "1111101010111", "1000100101001",
        "1010101110110", "1000101001101", "1111101101011",
    ]
    for r, row in enumerate(pattern):
        for c, ch in enumerate(row):
            if ch == "1":
                col = C_BLOOD if (r < 5 and c < 5) or (r > 7 and c < 5) else C_BONE
                draw.rectangle([qx + c * cell, qy + r * cell, qx + (c + 1) * cell - 4, qy + (r + 1) * cell - 4], fill=col)
    pts = [(1080 + i * 35, 480 - int(145 * math.sin(i * 0.55) + 75 * math.cos(i * 0.25))) for i in range(11)]
    draw.line(pts, fill=C_EMBER, width=6)
    for px, py in pts[::2]:
        draw.ellipse([px - 8, py - 8, px + 8, py + 8], fill=C_BONE)
    finalize_card(img, draw, "OP-01 // SAAS ARCHITECTURE • NEXT.JS + PRISMA").save(RUMBLING / "project-cards" / "plateflow.png")

    # 2. KhanaLens
    img, draw = project_card_canvas(doc_tex, w, h)
    cx, cy = 500, 350
    for r, col, wd in [(215, C_SLATE, 4), (175, C_CRIMSON_DARK, 6), (118, C_PARCHMENT, 4)]:
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=col, width=wd)
    draw.arc([cx - 194, cy - 194, cx + 194, cy + 194], start=210, end=350, fill=C_BLOOD, width=12)
    draw.arc([cx - 144, cy - 144, cx + 144, cy + 144], start=20, end=170, fill=C_EMBER, width=10)
    draw.line([(cx - 265, cy), (cx - 198, cy)], fill=C_BONE, width=4)
    draw.line([(cx + 198, cy), (cx + 265, cy)], fill=C_BONE, width=4)
    draw.line([(cx, cy - 265), (cx, cy - 198)], fill=C_BONE, width=4)
    draw.line([(cx, cy + 198), (cx, cy + 265)], fill=C_BONE, width=4)
    for idx, (val, col) in enumerate([(0.82, C_BLOOD), (0.64, C_EMBER), (0.48, C_BONE), (0.35, C_PARCHMENT)]):
        by = 195 + idx * 86
        draw.rectangle([865, by, 1380, by + 32], fill=C_CHARCOAL, outline=C_SLATE, width=2)
        draw.rectangle([865, by, 865 + int(515 * val), by + 32], fill=col)
    finalize_card(img, draw, "OP-02 // VISION NUTRITION • GEMINI + FIREBASE").save(RUMBLING / "project-cards" / "khanalens.png")

    # 3. Urban Flow
    img, draw = project_card_canvas(doc_tex, w, h)
    draw.polygon([(590, 140), (930, 140), (1310, 660), (210, 660)], fill=C_CHARCOAL, outline=C_SLATE, width=4)
    draw.polygon([(75, 330), (1445, 330), (1445, 445), (75, 445)], fill=(16, 15, 15), outline=C_SLATE, width=2)
    for y in range(180, 645, 52):
        draw.line([(760, y), (760, y + 26)], fill=C_ASH, width=4)
    draw.line([(340, 620), (685, 390), (1250, 390)], fill=C_EMBER, width=6)
    draw.line([(1180, 620), (835, 390), (825, 170)], fill=C_BLOOD, width=6)
    for vx, vy, col in [(550, 475, C_BONE), (970, 390, C_EMBER), (825, 245, C_BLOOD), (400, 370, C_PARCHMENT)]:
        draw.rounded_rectangle([vx - 22, vy - 12, vx + 22, vy + 12], radius=6, fill=col)
    draw.polygon([(265, 160), (520, 275), (425, 370)], outline=C_CRIMSON_DARK, width=4)
    draw.ellipse([253, 148, 277, 172], fill=C_BLOOD)
    finalize_card(img, draw, "OP-03 // 3D TRAFFIC SIMULATION • UNITY + C# URP").save(RUMBLING / "project-cards" / "urban-flow.png")

    # 4. GharSetu
    img, draw = project_card_canvas(doc_tex, w, h)
    cx, cy = 760, 350
    for r in (105, 200, 295):
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=C_SLATE, width=4)
    nodes = [(475, 265), (590, 485), (920, 215), (1075, 425), (760, 350), (370, 425), (1160, 255)]
    for nx_p, ny_p in nodes:
        draw.line([(cx, cy), (nx_p, ny_p)], fill=C_CRIMSON_DARK, width=4)
    draw.line([(475, 265), (920, 215), (1075, 425)], fill=C_EMBER, width=4)
    for nx_p, ny_p in nodes:
        is_hub = (nx_p, ny_p) == (cx, cy)
        rad = 22 if is_hub else 14
        draw.ellipse([nx_p - rad, ny_p - rad, nx_p + rad, ny_p + rad], fill=C_BLOOD if is_hub else C_BONE, outline=C_EMBER, width=4)
    finalize_card(img, draw, "OP-04 // HYPERLOCAL EXCHANGE • JS + FIREBASE").save(RUMBLING / "project-cards" / "gharsetu.png")

    # 5. Mind Mess
    img, draw = project_card_canvas(doc_tex, w, h)
    rng = np.random.default_rng(2026)
    cx, cy = 760, 340
    for _ in range(28):
        ang = rng.uniform(0, 2 * math.pi)
        pts = [(cx, cy)]
        px, py = float(cx), float(cy)
        for _ in range(6):
            ang += float(rng.uniform(-0.55, 0.55))
            dist = float(rng.uniform(42, 88))
            px += dist * math.cos(ang)
            py += dist * math.sin(ang) * 0.68
            pts.append((px, py))
        col = C_BLOOD if rng.random() < 0.5 else C_EMBER if rng.random() < 0.6 else C_PARCHMENT
        draw.line(pts, fill=col, width=4)
    for r in (54, 108):
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=C_BONE, width=4)
    draw.ellipse([cx - 20, cy - 20, cx + 20, cy + 20], fill=C_BLOOD)
    finalize_card(img, draw, "OP-05 // EXPERIMENTAL AI • FLASK + GEMINI API").save(RUMBLING / "project-cards" / "mind-mess.png")

    # 6. Fuel Price Analysis
    img, draw = project_card_canvas(doc_tex, w, h)
    draw.line([(160, 130), (160, 580), (1380, 580)], fill=C_ASH, width=4)
    for gy in (225, 340, 455):
        draw.line([(160, gy), (1380, gy)], fill=(35, 30, 30), width=2)
    xs = np.linspace(180, 1350, 48)
    crude = 475 - 180 * np.sin((xs - 180) * 0.0058) - 55 * np.cos((xs - 180) * 0.015)
    nepal = 428 - 165 * np.sin((xs - 215) * 0.0055) - 34 * np.cos((xs - 180) * 0.011) - 45
    draw.line(list(zip(xs.tolist(), crude.tolist())), fill=C_PARCHMENT, width=6)
    draw.line(list(zip(xs.tolist(), nepal.tolist())), fill=C_BLOOD, width=8)
    peak_i = int(np.argmin(nepal))
    px, py = float(xs[peak_i]), float(nepal[peak_i])
    draw.line([(px, py), (px, 580)], fill=C_CRIMSON_DARK, width=2)
    draw.ellipse([px - 12, py - 12, px + 12, py + 12], fill=C_EMBER, outline=C_BONE, width=4)
    finalize_card(img, draw, "OP-06 // MACRO DATA STUDY • PANDAS + MATPLOTLIB").save(RUMBLING / "project-cards" / "fuel-price-analysis.png")


def build_thumbnails(emblem: Image.Image, doc_tex: Image.Image) -> None:
    """Build sleek dossier & expedition plate thumbnails for Section 01 / Section 04."""
    plate = doc_tex.resize((640, 110), Image.Resampling.LANCZOS).copy()
    arr = np.asarray(plate, dtype=np.float32) * 0.45 + np.array([9, 9, 9], dtype=np.float32) * 0.55
    plate = Image.fromarray(arr.astype(np.uint8), mode="RGB")
    crest = emblem.resize((76, 76), Image.Resampling.LANCZOS)
    plate.paste(crest, (18, 17))
    draw = ImageDraw.Draw(plate)
    f_title = get_font(20, mono=True)
    f_sub = get_font(13, mono=True)
    draw.text((112, 24), "PERSONNEL DOSSIER // FILE PR-001", fill=C_BONE, font=f_title)
    draw.text((112, 58), "DIVISION: SOFTWARE & AI SYSTEMS  |  ORIGIN: NEPAL", fill=C_PARCHMENT, font=f_sub)
    draw.line([(112, 86), (618, 86)], fill=C_CRIMSON_DARK, width=2)
    add_frame_border(plate, C_CRIMSON_DARK).save(RUMBLING / "thumbnails" / "dossier-plate.png")

    exp = doc_tex.resize((640, 110), Image.Resampling.LANCZOS).copy()
    arr2 = np.asarray(exp, dtype=np.float32) * 0.40 + np.array([12, 9, 9], dtype=np.float32) * 0.60
    exp = Image.fromarray(arr2.astype(np.uint8), mode="RGB")
    draw2 = ImageDraw.Draw(exp)
    draw2.rectangle([20, 22, 30, 88], fill=C_BLOOD)
    draw2.text((48, 22), "EXPEDITION RECORD // IIC QUEST 4.0 WINNER", fill=C_BONE, font=f_title)
    draw2.text((48, 56), "CIVICCHAIN NEPAL  |  36-HOUR HACKATHON DEPLOYMENT", fill=C_EMBER, font=f_sub)
    add_frame_border(exp, C_CRIMSON_DARK).save(RUMBLING / "thumbnails" / "expedition-plate.png")


def build_github_intelligence_fallback() -> None:
    """Build static fallback intelligence card grounded in verified live profile data."""
    w, h = 900, 240
    img = Image.new("RGB", (w, h), C_VOID)
    draw = ImageDraw.Draw(img)
    draw.rectangle([1, 1, w - 2, h - 2], outline=C_CRIMSON_DARK, width=2)
    f_head = get_font(18, mono=True)
    f_num = get_font(34, mono=False)
    f_lbl = get_font(13, mono=True)

    draw.text((28, 22), "GITHUB INTELLIGENCE // @PiyushRouniyar (SNAPSHOT FALLBACK)", fill=C_BLOOD, font=f_head)
    draw.line([(28, 54), (w - 28, 54)], fill=C_SLATE, width=1)

    metrics = [
        ("117", "CONTRIBUTIONS (12M)"),
        ("99", "COMMITS (2026)"),
        ("13", "PUBLIC REPOSITORIES"),
        ("4 DAYS", "LONGEST STREAK"),
    ]
    col_w = (w - 56) // 4
    for idx, (val, label) in enumerate(metrics):
        x = 28 + idx * col_w
        draw.rounded_rectangle([x, 76, x + col_w - 16, 186], radius=4, fill=C_CHARCOAL, outline=C_SLATE, width=1)
        draw.text((x + 18, 96), val, fill=C_TEXT, font=f_num)
        draw.text((x + 18, 150), label, fill=C_PARCHMENT, font=f_lbl)

    draw.text((28, 204), "PRIMARY LANGUAGES: JUPYTER NOTEBOOK • C# • HTML • JAVASCRIPT • CSS • PYTHON", fill=C_ASH, font=f_lbl)
    img.save(RUMBLING / "static" / "github-intelligence-fallback.png")


def main() -> None:
    ensure_dirs()

    print("1/7 Building Hero 3:1 base & Founding Titan portrait...")
    hero_1800, protect_mask = build_hero_base()
    hero_1800.save(RUMBLING / "hero" / "eren-rumbling-hero.png")

    portrait = build_founding_titan_portrait()
    portrait.save(RUMBLING / "characters" / "founding-titan.png")

    print("2/7 Building Founding Titan emblem & classified document texture...")
    emblem = build_founding_titan_emblem()
    emblem.save(RUMBLING / "emblems" / "founding-titan-emblem.png")

    doc_tex = build_classified_document()
    doc_tex.save(RUMBLING / "backgrounds" / "classified-document.png")

    print("3/7 Building Colossal Army, Apocalyptic Landscape, and Footer static bases...")
    colossal_static = build_colossal_army_base()
    colossal_static.save(RUMBLING / "static" / "colossal-army.png")

    landscape_static = build_apocalyptic_landscape_base()
    landscape_static.save(RUMBLING / "static" / "apocalyptic-landscape.png")

    footer_static = build_footer_base()
    footer_static.save(RUMBLING / "static" / "rumbling-footer.png")

    print("4/7 Building Project Cards & Section Thumbnails...")
    build_project_cards(doc_tex)
    build_thumbnails(emblem, doc_tex)
    build_github_intelligence_fallback()

    print("5/7 Synthesizing animated eren-rumbling-hero.gif (1050x350)...")
    synthesize_rumbling_gif(
        hero_1800,
        RUMBLING / "hero" / "eren-rumbling-hero.gif",
        target_size=(1050, 350),
        n_frames=24,
        fps=12,
        protect_mask=protect_mask,
        march_band=(0.0, 0.44, 0.42, 0.80),
        seed=11,
        steam_strength=0.30,
        ember_count=140,
    )

    print("6/7 Synthesizing colossal-army.gif, apocalyptic-landscape.gif, rumbling-footer.gif...")
    synthesize_rumbling_gif(
        colossal_static,
        RUMBLING / "banners" / "colossal-army.gif",
        target_size=(900, 300),
        n_frames=22,
        fps=12,
        march_band=(0.04, 0.96, 0.25, 0.82),
        seed=22,
        steam_strength=0.30,
        ember_count=105,
    )
    synthesize_rumbling_gif(
        landscape_static,
        RUMBLING / "banners" / "apocalyptic-landscape.gif",
        target_size=(900, 300),
        n_frames=22,
        fps=12,
        march_band=(0.24, 0.88, 0.18, 0.56),
        seed=33,
        steam_strength=0.28,
        ember_count=100,
    )
    synthesize_rumbling_gif(
        footer_static,
        RUMBLING / "hero" / "rumbling-footer.gif",
        target_size=(900, 300),
        n_frames=22,
        fps=12,
        march_band=None,
        seed=44,
        steam_strength=0.28,
        ember_count=90,
    )

    print("7/7 Synthesizing rumbling-divider.gif & ash-steam.gif...")
    build_rumbling_divider_gif()
    build_ash_steam_gif()
    print("Asset generation complete.")


if __name__ == "__main__":
    main()
