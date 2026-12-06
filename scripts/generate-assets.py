"""Generate and animate all Attack on Titan 'The Rumbling' visual assets.

Combines bespoke image-generator plates (`scripts/inputs/`) with a 3D perspective
anime projection engine (`render_3d_anime_army`, 1/Z depth-map camera parallax,
biomechanical stride mesh deformation, 3D particle projection, and toroidal FFT
volumetric steam) plus supersampled tactical project cards and emblems.
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy.ndimage import gaussian_filter, map_coordinates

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
        [r"C:\Windows\Fonts\consola.ttf", r"C:\Windows\Fonts\cour.ttf"]
        if mono
        else [r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arial.ttf"]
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


# ---------------------------------------------------------------------------
# 3D Perspective & Anime Titan Marching Engine
# ---------------------------------------------------------------------------

def extract_anime_colossal_sprites() -> list[np.ndarray]:
    """Extract 4 crisp anime-rendered Colossal Titan RGBA sprites from the hero plate."""
    raw = np.asarray(Image.open(INPUTS / "eren-rumbling-hero-raw.jpg").convert("RGB"), dtype=np.float32)
    boxes = [
        (16, 408, 74, 558),
        (108, 412, 172, 548),
        (268, 412, 336, 566),
        (356, 422, 418, 544),
    ]
    sprites: list[np.ndarray] = []
    for (x0, y0, x1, y1) in boxes:
        patch = raw[y0:y1, x0:x1, :]
        ph, pw = patch.shape[:2]
        rgb = patch / 255.0
        lum = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
        yy, xx = np.mgrid[0:ph, 0:pw].astype(np.float32)
        nx = (xx / max(pw - 1, 1)) * 2.0 - 1.0
        ny = yy / max(ph - 1, 1)
        sil = np.clip((0.28 + 0.07 * ny - lum) / 0.11, 0.0, 1.0)
        x_env = np.clip((1.0 - np.abs(nx) ** 3.6) * 1.12, 0.0, 1.0)
        y_top = np.clip((ny - 0.01) / 0.07, 0.0, 1.0)
        y_bot = np.clip((1.0 - ny) / 0.22, 0.0, 1.0)
        alpha = gaussian_filter(sil * x_env * y_top, sigma=0.65) * y_bot
        alpha = np.clip(alpha * 1.35, 0.0, 1.0)
        sprites.append(np.dstack([patch, alpha * 255.0]).astype(np.float32))
    return sprites


def animate_titan_sprite(sprite: np.ndarray, phase: float) -> np.ndarray:
    """Apply real biomechanical walk-cycle deformation (arm swing, shoulder roll, leg lift, bounce)."""
    h, w = sprite.shape[:2]
    w_ang = 2.0 * math.pi * phase
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    ny = yy / max(h - 1, 1)
    nx = (xx / max(w - 1, 1)) * 2.0 - 1.0

    roll = 0.065 * math.sin(w_ang)
    torso_mask = np.clip((0.72 - ny) / 0.45, 0.0, 1.0)
    dx = -roll * (ny - 0.45) * h * 0.48 * torso_mask

    arm_zone = np.clip((np.abs(nx) - 0.30) / 0.25, 0.0, 1.0) * np.clip((ny - 0.18) / 0.15, 0.0, 1.0)
    arm_dy = 3.8 * math.sin(w_ang) * np.sign(nx) * arm_zone

    leg_zone = np.clip((ny - 0.56) / 0.20, 0.0, 1.0)
    left_lift = max(0.0, math.sin(w_ang)) * (nx < 0.0).astype(np.float32)
    right_lift = max(0.0, -math.sin(w_ang)) * (nx >= 0.0).astype(np.float32)
    leg_dy = (left_lift + right_lift) * 5.0 * leg_zone

    bob = -2.4 * abs(math.sin(w_ang))
    src_y = np.clip(yy + arm_dy + leg_dy - bob, 0, h - 1)
    src_x = np.clip(xx + dx, 0, w - 1)
    out = np.empty_like(sprite)
    for c in range(4):
        out[..., c] = map_coordinates(sprite[..., c], [src_y, src_x], order=1, mode="nearest")
    return out


def render_3d_anime_army(
    canvas: np.ndarray,
    sprites: list[np.ndarray],
    t: float,
    cam_x: float,
    cam_y: float,
    horizon_y: float = 0.58,
    base_z: float = 15.2,
    dZ: float = 2.05,
    rows: int = 6,
    cols: int = 13,
    titan_world_height: float = 2.0,
    focal_scale: float = 0.85,
    fog_start_z: float = 5.2,
    fog_density: float = 0.095,
    near_clip_z: float = 1.9,
) -> tuple[np.ndarray, np.ndarray]:
    """Composite marching ranks of anime Colossal Titans in true 3D perspective (infinite 2*dZ conveyor loop)."""
    h, w = canvas.shape[:2]
    focal = w * focal_scale
    cx = w * 0.5
    cy = h * horizon_y

    out = canvas.astype(np.float32).copy()
    zmap = np.full((h, w), 30.0, dtype=np.float32)

    items = []
    for row_i in range(rows):
        z = base_z - row_i * dZ - t * (2.0 * dZ)
        if z < near_clip_z or z > base_z + 0.5:
            continue
        span = 13.5 * (z / 5.5)
        stagger = 0.52 if (row_i % 2) else -0.52
        for c in range(cols):
            wx = -span / 2 + span * (c / max(cols - 1, 1)) + stagger
            sp_idx = (c + row_i * 2) % len(sprites)
            phase = (t * 2.0 + c * 0.27 + row_i * 0.43) % 1.0
            items.append((z, wx, sp_idx, phase))

    items.sort(key=lambda it: -it[0])

    for z, wx, sp_idx, phase in items:
        sp = animate_titan_sprite(sprites[sp_idx], phase)
        sh, sw = sp.shape[:2]
        bob_world = 0.055 * abs(math.sin(2.0 * math.pi * phase))
        pix_h = max(8, int(round(focal * (titan_world_height / z))))
        pix_w = max(4, int(round(pix_h * (sw / sh))))

        v_bot = cy + focal * ((cam_y - bob_world) / z)
        v_top = int(round(v_bot - pix_h))
        u_ctr = cx + focal * ((wx - cam_x) / z)
        u_left = int(round(u_ctr - pix_w * 0.5))

        if u_left >= w or u_left + pix_w <= 0 or v_top >= h or v_top + pix_h <= 0:
            continue

        resized = np.asarray(
            Image.fromarray(np.clip(sp, 0, 255).astype(np.uint8), mode="RGBA").resize((pix_w, pix_h), Image.Resampling.BILINEAR),
            dtype=np.float32,
        )

        sx0 = max(0, -u_left)
        sy0 = max(0, -v_top)
        sx1 = min(pix_w, w - u_left)
        sy1 = min(pix_h, h - v_top)
        dx0 = max(0, u_left)
        dy0 = max(0, v_top)
        dx1 = dx0 + (sx1 - sx0)
        dy1 = dy0 + (sy1 - sy0)
        if dx1 <= dx0 or dy1 <= dy0:
            continue

        far_fade = np.clip((base_z - z) / (dZ * 1.05), 0.0, 1.0)
        near_fade = np.clip((z - near_clip_z) / 1.05, 0.0, 1.0)
        fog_amt = np.clip(1.0 - math.exp(-max(0.0, z - fog_start_z) * fog_density), 0.0, 0.84)

        patch = resized[sy0:sy1, sx0:sx1, :]
        rgb = patch[..., :3]
        fog_col = np.array([124.0, 32.0, 26.0], dtype=np.float32)
        rgb = rgb * (1.0 - fog_amt) + fog_col * fog_amt
        a = (patch[..., 3:4] / 255.0) * far_fade * near_fade

        out[dy0:dy1, dx0:dx1, :] = out[dy0:dy1, dx0:dx1, :] * (1.0 - a) + rgb * a
        a2d = a[..., 0] > 0.25
        zmap[dy0:dy1, dx0:dx1][a2d] = np.minimum(zmap[dy0:dy1, dx0:dx1][a2d], z)

    return out, zmap


def warp_layer_3d_parallax(
    img_arr: np.ndarray,
    depth_map: np.ndarray,
    cam_dx: float,
    cam_dy: float,
    cam_dz: float,
    focal_px: float = 950.0,
    extra_dx: np.ndarray | None = None,
    extra_dy: np.ndarray | None = None,
) -> np.ndarray:
    """Warp an RGB or RGBA layer via true 1/Z 3D perspective camera parallax."""
    h, w = img_arr.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    cx, cy = w * 0.5, h * 0.5
    inv_z = 1.0 / np.maximum(depth_map - cam_dz, 0.8)
    disp_x = focal_px * cam_dx * inv_z * 0.08 + (xx - cx) * (cam_dz * inv_z * 0.18)
    disp_y = focal_px * cam_dy * inv_z * 0.08 + (yy - cy) * (cam_dz * inv_z * 0.18)
    if extra_dx is not None:
        disp_x = disp_x + extra_dx
    if extra_dy is not None:
        disp_y = disp_y + extra_dy
    src_y = np.clip(yy - disp_y, 0, h - 1)
    src_x = np.clip(xx - disp_x, 0, w - 1)
    out = np.empty_like(img_arr)
    for c in range(img_arr.shape[2]):
        out[..., c] = map_coordinates(img_arr[..., c], [src_y, src_x], order=1, mode="reflect")
    return out


def project_3d_particles(
    img: Image.Image,
    particles: list[dict],
    t: float,
    cam_x: float,
    cam_y: float,
    horizon_y: float = 0.58,
    focal_scale: float = 0.85,
) -> Image.Image:
    """Project looping 3D embers & ash particles in true (X, Y, Z) camera perspective."""
    w, h = img.size
    focal = w * focal_scale
    cx, cy = w * 0.5, h * horizon_y
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    z_min, z_max = 1.4, 15.0
    z_span = z_max - z_min

    for p in particles:
        # Advance continuously toward camera (-Z) wrapping cleanly mod z_span
        wz = z_min + ((p["z0"] - t * p["vz"]) - z_min) % z_span
        wx = p["x0"] + p["vx"] * math.sin(2.0 * math.pi * (t + p["phase"]))
        wy = p["y0"] + p["vy"] * t
        if wy > 3.2:
            wy -= 3.2

        u = cx + focal * ((wx - cam_x) / wz)
        v = cy - focal * ((wy - cam_y) / wz)
        if u < -8 or u > w + 8 or v < -8 or v > h + 8:
            continue

        # Perspective radius & depth fade
        rad = max(0.7, min(3.8, p["size"] * (4.2 / wz)))
        z_fade = math.sin(math.pi * ((wz - z_min) / z_span)) ** 0.7
        twinkle = 0.55 + 0.45 * math.sin(2.0 * math.pi * (t + p["phase"]))
        alpha = int(215 * z_fade * twinkle)
        if alpha < 12:
            continue

        if p["is_ember"]:
            draw.ellipse([u - rad, v - rad, u + rad, v + rad], fill=(235, 118, 56, alpha))
        else:
            draw.ellipse([u - rad * 0.9, v - rad * 0.6, u + rad * 0.9, v + rad * 0.6], fill=(150, 142, 136, int(alpha * 0.6)))

    return Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")


def extract_clean_eren_cutout(hero_arr: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Extract Eren Founding Titan bones/ribs/skull/arms/tail + 3D cylindrical depth map."""
    h, w = hero_arr.shape[:2]
    rgb = hero_arr / 255.0
    lum = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx, ny = xx / w, yy / h

    dome = (((nx - 0.585) / 0.245) ** 2 + ((ny - 0.56) / 0.43) ** 2) <= 1.0
    crest = (((nx - 0.57) / 0.155) ** 2 + ((ny - 0.30) / 0.21) ** 2) <= 1.0
    skull = (((nx - 0.775) / 0.062) ** 2 + ((ny - 0.30) / 0.155) ** 2) <= 1.0
    # Tight tail hull matching spine path without catching stray background Titan shoulders
    tail = (nx >= 0.30) & (nx <= 0.48) & (ny >= 0.62) & (ny <= 0.89) & (
        np.abs((ny - 0.88) + (nx - 0.31) * 1.35) < 0.055
    )
    hull = gaussian_filter((dome | crest | skull | tail).astype(np.float32), sigma=2.2)
    hull = np.clip(hull * 1.4, 0.0, 1.0)

    bone_mask = np.clip((0.22 - lum) / 0.09, 0.0, 1.0)
    eren_alpha = np.clip(hull * bone_mask * 1.25, 0.0, 1.0)
    eren_alpha = gaussian_filter(eren_alpha, sigma=0.4)

    z_eren = 3.2 + 0.9 * (1.0 - np.clip((nx - 0.35) / 0.45, 0.0, 1.0)) + 0.5 * ((ny - 0.45) ** 2)
    z_eren = np.where(skull, 2.55, z_eren)
    return eren_alpha, z_eren


def inpaint_eren_from_sky(hero_arr: np.ndarray, eren_alpha: np.ndarray) -> np.ndarray:
    """Cleanly replace baked Eren silhouette in background sky so 3D parallax leaves zero double skull."""
    h, w = hero_arr.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    ny = yy / h
    nx = xx / w

    # Inpaint tightly around Eren pixels (dilated bone silhouette + tight skull block)
    skull_box = np.exp(-((nx - 0.775) / 0.055) ** 4) * np.exp(-((ny - 0.30) / 0.145) ** 4)
    bone_dil = np.clip(gaussian_filter((eren_alpha > 0.06).astype(np.float32), sigma=5.5) * 2.8, 0.0, 1.0)
    clean_mask = np.clip(np.maximum(bone_dil, skull_box), 0.0, 1.0)

    clouds = periodic_fbm(h, w, seed=101, power=2.2, cutoff=0.016)
    h_glow = np.exp(-((ny - 0.56) / 0.24) ** 2)

    # Smooth blurred sky backdrop interpolated cleanly across Eren's silhouette
    sky_blur = gaussian_filter(hero_arr, sigma=(4.0, 28.0, 0.0))
    left_strip = np.mean(hero_arr[:, int(w * 0.21) : int(w * 0.26), :], axis=1, keepdims=True)
    right_strip = np.mean(hero_arr[:, int(w * 0.87) : int(w * 0.93), :], axis=1, keepdims=True)
    blend_x = np.clip((nx - 0.26) / (0.87 - 0.26), 0.0, 1.0)[..., None]
    sky_interp = left_strip * (1.0 - blend_x) + right_strip * blend_x
    sky_fill = np.clip((0.55 * sky_blur + 0.45 * sky_interp) * (0.85 + 0.30 * clouds[..., None]), 0, 255)

    bg = hero_arr * (1.0 - clean_mask[..., None]) + sky_fill * clean_mask[..., None]

    # Dissolve static background Titans completely in the horizon march zone (y: 0.48..0.88)
    mist_band = np.clip((ny - 0.47) / 0.14, 0.0, 1.0) * np.clip((0.90 - ny) / 0.10, 0.0, 1.0)
    mist_col = np.stack([
        112.0 * h_glow + 32.0 * clouds + 12.0,
        28.0 * h_glow + 12.0 * clouds + 8.0,
        22.0 * h_glow + 10.0 * clouds + 8.0,
    ], axis=-1)
    bg = bg * (1.0 - 0.96 * mist_band[..., None]) + mist_col * (0.96 * mist_band[..., None])
    return bg


def make_3d_particles(count: int, seed: int) -> list[dict]:
    """Create deterministic looping 3D particles."""
    rng = np.random.default_rng(seed)
    items = []
    for _ in range(count):
        items.append({
            "x0": float(rng.uniform(-5.5, 5.5)),
            "y0": float(rng.uniform(0.1, 3.0)),
            "z0": float(rng.uniform(1.4, 15.0)),
            "vx": float(rng.uniform(0.15, 0.55)),
            "vy": float(rng.uniform(0.6, 1.8)),
            "vz": 13.6,  # equals z_span so Z wraps 100% seamlessly
            "size": float(rng.uniform(1.1, 2.2)),
            "phase": float(rng.uniform(0.0, 1.0)),
            "is_ember": bool(rng.random() < 0.55),
        })
    return items


# ---------------------------------------------------------------------------
# Static Bases & Animated Generators
# ---------------------------------------------------------------------------

def build_hero_base() -> Image.Image:
    """Produce exact 3:1 (1800x600) Eren Founding Titan Hero static fallback."""
    raw = Image.open(INPUTS / "eren-rumbling-hero-raw.jpg").convert("RGB")
    rw, rh = raw.size
    y_top = int(rh * 0.095)
    y_bot = int(rh * 0.845)
    band = raw.crop((0, y_top, rw, y_bot))
    bh = band.height
    target_w = bh * 3
    left_ext = 224

    arr = np.asarray(band, dtype=np.float32)
    canvas = np.zeros((bh, target_w, 3), dtype=np.float32)
    canvas[:, left_ext : left_ext + rw, :] = arr

    blend_w = 80
    left_src = arr[:, 15 : 15 + left_ext + blend_w, :]
    left_shifted = np.roll(left_src, 5, axis=0)
    alpha_l = 0.5 - 0.5 * np.cos(np.linspace(0.0, math.pi, blend_w, dtype=np.float32))[None, :, None]
    canvas[:, :left_ext, :] = left_shifted[:, :left_ext, :]
    canvas[:, left_ext : left_ext + blend_w, :] = (
        left_shifted[:, left_ext : left_ext + blend_w, :] * (1.0 - alpha_l) + arr[:, :blend_w, :] * alpha_l
    )

    right_ext = target_w - rw - left_ext
    right_src = arr[:, rw - (right_ext + blend_w) : rw, :]
    right_shifted = np.roll(right_src, 4, axis=0)
    alpha_r = 0.5 - 0.5 * np.cos(np.linspace(0.0, math.pi, blend_w, dtype=np.float32))[None, :, None]
    alpha_r = 1.0 - alpha_r
    seam_x = left_ext + rw - blend_w
    canvas[:, left_ext + rw :, :] = right_shifted[:, blend_w:, :]
    canvas[:, seam_x : seam_x + blend_w, :] = (
        arr[:, rw - blend_w :, :] * alpha_r + right_shifted[:, :blend_w, :] * (1.0 - alpha_r)
    )

    cloud = periodic_fbm(bh, target_w, seed=55, power=2.2, cutoff=0.016)
    xx_norm = np.linspace(0.0, 1.0, target_w, dtype=np.float32)[None, :]
    yy_norm = np.linspace(0.0, 1.0, bh, dtype=np.float32)[:, None]
    seam1 = np.exp(-((xx_norm - (left_ext / target_w)) / 0.05) ** 2) * (1.0 - 0.6 * yy_norm)
    seam2 = np.exp(-((xx_norm - (seam_x / target_w)) / 0.04) ** 2) * (1.0 - 0.6 * yy_norm)
    edge_fog = np.clip((0.06 - xx_norm) / 0.06, 0.0, 1.0) * 0.25 + np.clip((xx_norm - 0.94) / 0.06, 0.0, 1.0) * 0.25
    veil = np.clip((seam1 + seam2) * 0.28 * cloud + edge_fog, 0.0, 0.45)[..., None]
    canvas = canvas * (1.0 - veil) + np.array([48.0, 18.0, 16.0], dtype=np.float32) * veil

    hero_1800 = Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8)).resize((1800, 600), Image.Resampling.LANCZOS)
    return grade_rumbling(hero_1800, vignette_strength=0.28, crimson_tint=0.05)


def build_hero_3d_gif(hero_1800: Image.Image, sprites: list[np.ndarray]) -> None:
    """Build Asset 01: 3D depth-parallax Eren Founding Titan + live 3D marching Colossal army."""
    w, h = 1050, 350
    n_frames = 24
    fps = 12
    duration_ms = int(round(1000 / fps))

    hero_arr = np.asarray(hero_1800.resize((w, h), Image.Resampling.LANCZOS), dtype=np.float32)
    eren_alpha, z_eren = extract_clean_eren_cutout(hero_arr)
    eren_rgba = np.dstack([hero_arr, eren_alpha * 255.0])
    sky_h = inpaint_eren_from_sky(hero_arr, eren_alpha)

    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    ny = yy / h
    nx_g = xx / w
    steam = periodic_fbm(h, w, seed=303, power=2.3, cutoff=0.019)
    particles = make_3d_particles(130, seed=111)
    arm_mask = np.exp(-((nx_g - 0.71) / 0.10) ** 4) * np.clip((ny - 0.32) / 0.20, 0.0, 1.0)

    frames: list[Image.Image] = []
    for i in range(n_frames):
        t = i / n_frames
        theta = 2.0 * math.pi * t
        cam_x = 0.28 * math.sin(theta)
        cam_y = 1.44 + 0.045 * math.cos(theta)
        cam_dz = 0.20 * math.sin(theta)

        sky_w = warp_layer_3d_parallax(sky_h, np.full((h, w), 24.0, dtype=np.float32), cam_x * 3.0, cam_y - 1.44, cam_dz)

        # Marching 3D anime Colossal Titan ranks behind & through Eren's ribcage
        bg_army, zmap = render_3d_anime_army(
            sky_w, sprites, t=t, cam_x=cam_x, cam_y=cam_y,
            horizon_y=0.61, base_z=13.0, dZ=2.15, rows=5, cols=14,
            titan_world_height=1.42, focal_scale=0.85, fog_start_z=5.6, fog_density=0.078,
        )

        # Volumetric steam wrapped cleanly around Colossal legs/waists (behind Eren)
        depth_fac = np.clip((zmap - 3.0) / 10.0, 0.0, 1.0)
        s_band = np.exp(-((ny - 0.82) / 0.095) ** 2) * (0.40 + 0.60 * roll_periodic(steam, dy=-t * h, dx=t * w * 0.15))
        s_alpha = np.clip(s_band * (0.44 + 0.32 * depth_fac), 0.0, 0.76)
        bg_army = bg_army * (1 - s_alpha[..., None]) + np.array([154.0, 122.0, 114.0]) * s_alpha[..., None]

        # 3D depth-warped Eren Founding Titan with colossal stride heave & swinging arms
        eren_sway_x = 3.4 * math.sin(theta) * np.clip(1.0 - ny / 0.85, 0.0, 1.0) + 4.4 * math.sin(theta * 2.0) * arm_mask
        eren_bob_y = 2.8 * abs(math.sin(theta * 2.0))
        eren_w = warp_layer_3d_parallax(
            eren_rgba, z_eren, cam_x * 4.5, (cam_y - 1.44) * 3.0, cam_dz * 1.6,
            extra_dx=eren_sway_x, extra_dy=np.full((h, w), eren_bob_y, dtype=np.float32),
        )
        ea = eren_w[..., 3:4] / 255.0
        comp = bg_army * (1 - ea) + eren_w[..., :3] * ea

        # Foreground 3D ground debris layer with close-range 3D horizontal/depth parallax (pinned softly at bottom row)
        fg_m = np.clip((ny - 0.84) / 0.05, 0.0, 1.0)
        fg_z = np.clip(2.4 - (ny - 0.84) * 8.0, 1.1, 2.4)
        pin_bot = 1.0 - np.clip((ny - 0.92) / 0.08, 0.0, 1.0)
        fg_w = warp_layer_3d_parallax(
            hero_arr, fg_z, cam_x * 5.8, (cam_y - 1.44) * 3.0 * pin_bot, cam_dz * 1.4 * pin_bot,
        )
        comp = comp * (1 - fg_m[..., None]) + fg_w * fg_m[..., None]

        img = Image.fromarray(np.clip(comp, 0, 255).astype(np.uint8), mode="RGB")
        img = project_3d_particles(img, particles, t=t, cam_x=cam_x, cam_y=cam_y, horizon_y=0.61)
        frames.append(img)

    frames[0].save(
        RUMBLING / "hero" / "eren-rumbling-hero.gif",
        save_all=True,
        append_images=frames[1:],
        optimize=True,
        loop=0,
        duration=[duration_ms] * len(frames),
        disposal=2,
    )


def build_colossal_army_3d_assets(sprites: list[np.ndarray]) -> None:
    """Build Asset 03 static fallback & 3D marching Colossal Army GIF (900x300)."""
    w, h = 900, 300
    n_frames = 24
    fps = 12
    duration_ms = int(round(1000 / fps))

    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    ny = yy / h
    clouds = periodic_fbm(h, w, seed=101, power=2.2, cutoff=0.015)
    steam = periodic_fbm(h, w, seed=303, power=2.3, cutoff=0.019)
    h_glow = np.exp(-((ny - 0.56) / 0.25) ** 2)
    particles = make_3d_particles(110, seed=222)

    frames: list[Image.Image] = []
    for i in range(n_frames):
        t = i / n_frames
        theta = 2.0 * math.pi * t
        c_scroll = roll_periodic(clouds, dy=-t * h * 0.2, dx=t * w * 0.08)
        sky = np.zeros((h, w, 3), dtype=np.float32)
        sky[..., 0] = 14 + 148 * h_glow + 84 * c_scroll * (0.35 + 0.65 * h_glow)
        sky[..., 1] = 9 + 46 * (h_glow ** 1.4) + 24 * c_scroll * h_glow
        sky[..., 2] = 9 + 20 * (h_glow ** 1.6) + 14 * c_scroll * 0.35

        cam_x = 0.24 * math.sin(theta)
        cam_y = 1.42 + 0.05 * math.sin(2.0 * theta)
        army, zmap = render_3d_anime_army(
            sky, sprites, t=t, cam_x=cam_x, cam_y=cam_y,
            horizon_y=0.58, base_z=14.8, dZ=2.0, rows=6, cols=13,
            titan_world_height=2.0, focal_scale=0.85, fog_start_z=4.8, fog_density=0.095,
        )

        depth_fac = np.clip((zmap - 2.5) / 10.0, 0.0, 1.0)
        s_band = np.exp(-((ny - 0.78) / 0.15) ** 2) * (0.42 + 0.58 * roll_periodic(steam, dy=-t * h, dx=t * w * 0.14))
        s_alpha = np.clip(s_band * (0.48 + 0.36 * depth_fac), 0.0, 0.82)
        army = army * (1 - s_alpha[..., None]) + np.array([154.0, 122.0, 114.0]) * s_alpha[..., None]

        # Subtle jagged foreground rubble ridge
        ridge = 0.015 * np.sin(xx * 0.03 + theta * 2.0) + 0.01 * np.cos(xx * 0.07)
        g_m = np.clip((ny - (0.90 + ridge)) / 0.025, 0.0, 1.0)[..., None]
        army = army * (1 - g_m) + np.array([9.0, 9.0, 9.0]) * g_m

        img = grade_rumbling(Image.fromarray(np.clip(army, 0, 255).astype(np.uint8)), vignette_strength=0.32, crimson_tint=0.04)
        img = project_3d_particles(img, particles, t=t, cam_x=cam_x, cam_y=cam_y, horizon_y=0.58)
        frames.append(img)
        if i == 0:
            img.resize((960, 320), Image.Resampling.LANCZOS).save(RUMBLING / "static" / "colossal-army.png")

    frames[0].save(
        RUMBLING / "banners" / "colossal-army.gif",
        save_all=True,
        append_images=frames[1:],
        optimize=True,
        loop=0,
        duration=[duration_ms] * len(frames),
        disposal=2,
    )


def build_apocalyptic_landscape_3d_assets(sprites: list[np.ndarray]) -> None:
    """Build Asset 04 static fallback & 3D multi-plane parallax landscape with marching Titans (900x300)."""
    w, h = 900, 300
    n_frames = 24
    fps = 12
    duration_ms = int(round(1000 / fps))

    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    ny = yy / h
    nx = xx / w

    sky_noise = periodic_fbm(h, w, seed=404, power=2.15, cutoff=0.014)
    smoke_noise = periodic_fbm(h, w, seed=505, power=2.3, cutoff=0.022)
    particles = make_3d_particles(100, seed=333)

    # Pre-build crisp RGBA parallax terrain layers (slightly oversized width=1020 for clean 3D pan)
    lw = 1020
    # Layer A: Distant mountain ridge (Z = 8.5)
    mtn = Image.new("RGBA", (lw, h), (0, 0, 0, 0))
    mdraw = ImageDraw.Draw(mtn)
    mpts = [(0, h)] + [(x, int(186 + 15 * math.sin(x * 0.011) + 9 * math.cos(x * 0.029))) for x in range(0, lw + 16, 16)] + [(lw, h)]
    mdraw.polygon(mpts, fill=(24, 17, 17, 255))

    # Layer B: Breached Wall Maria masonry (Z = 5.2)
    wall = Image.new("RGBA", (lw, h), (0, 0, 0, 0))
    wdraw = ImageDraw.Draw(wall)
    wdraw.polygon([
        (0, h), (0, 160), (55, 158), (72, 174), (110, 156), (134, 168),
        (154, 198), (190, 208), (224, 228), (310, 240), (lw, 242), (lw, h),
    ], fill=(14, 11, 11, 255))

    # Layer C: Ruined AoT district pitched rooftops + broken clock spire (Z = 3.2)
    city = Image.new("RGBA", (lw, h), (0, 0, 0, 0))
    cdraw = ImageDraw.Draw(city)
    roofs = [
        [(330, h), (330, 224), (365, 200), (400, 224), (400, h)],
        [(394, h), (394, 232), (424, 214), (454, 232), (454, h)],
        [(472, h), (472, 184), (488, 145), (498, 153), (506, 184), (506, h)],
        [(518, h), (518, 228), (556, 204), (594, 228), (594, h)],
        [(606, h), (606, 238), (640, 218), (674, 238), (674, h)],
        [(684, h), (684, 214), (716, 190), (748, 214), (748, h)],
        [(758, h), (758, 230), (796, 208), (834, 230), (834, h)],
        [(844, h), (844, 222), (888, 195), (932, 222), (932, h)],
        [(940, h), (940, 235), (980, 212), (lw, 226), (lw, h)],
    ]
    for poly in roofs:
        cdraw.polygon(poly, fill=(10, 9, 9, 255))
    rng = np.random.default_rng(77)
    for _ in range(18):
        ex = int(rng.integers(340, 960))
        ey = int(rng.integers(228, 260))
        cdraw.ellipse([ex - 1, ey - 1, ex + 2, ey + 2], fill=(*C_EMBER, 255))

    # Layer D: Scorched foreground ridge (Z = 1.6)
    fg = Image.new("RGBA", (lw, h), (0, 0, 0, 0))
    fdraw = ImageDraw.Draw(fg)
    fdraw.polygon([(0, h), (0, 260), (260, 276), (620, 266), (lw, 256), (lw, h)], fill=(*C_VOID, 255))

    mtn_arr = np.asarray(mtn, dtype=np.float32)
    wall_arr = np.asarray(wall, dtype=np.float32)
    city_arr = np.asarray(city, dtype=np.float32)
    fg_arr = np.asarray(fg, dtype=np.float32)

    def shift_layer(l_arr: np.ndarray, dx: float, dy: float, scale: float) -> Image.Image:
        # Center crop (lw -> w) with 1/Z shift & zoom
        sw = int(round(w / scale))
        sh = int(round(h / scale))
        cx0 = (lw - sw) * 0.5 - dx
        cy0 = (h - sh) * 0.5 - dy
        x0 = max(0, min(lw - sw, int(round(cx0))))
        y0 = max(0, min(h - sh, int(round(cy0))))
        crop = Image.fromarray(l_arr[y0 : y0 + sh, x0 : x0 + sw].astype(np.uint8), mode="RGBA")
        return crop.resize((w, h), Image.Resampling.BILINEAR)

    h_glow = np.exp(-((ny - 0.54) / 0.25) ** 2)
    frames: list[Image.Image] = []

    for i in range(n_frames):
        t = i / n_frames
        theta = 2.0 * math.pi * t
        cam_x = 0.35 * math.sin(theta)
        cam_y = 1.40 + 0.04 * math.cos(theta)
        dolly = 0.5 + 0.5 * math.sin(theta)  # smooth periodic 3D push-pull

        c_scroll = roll_periodic(sky_noise, dy=-t * h * 0.15, dx=t * w * 0.12)
        s_scroll = roll_periodic(smoke_noise, dy=-t * h * 0.9, dx=t * w * 0.10)

        sky = np.zeros((h, w, 3), dtype=np.float32)
        sky[..., 0] = 14 + 158 * h_glow + 84 * c_scroll * (0.35 + 0.65 * h_glow)
        sky[..., 1] = 9 + 54 * (h_glow ** 1.45) + 26 * c_scroll * h_glow
        sky[..., 2] = 9 + 20 * (h_glow ** 1.6) + 14 * c_scroll * 0.35

        # Live marching 3D Colossal Titans looming behind the distant ridge
        horizon_bg, _ = render_3d_anime_army(
            sky, sprites, t=t, cam_x=cam_x, cam_y=cam_y,
            horizon_y=0.56, base_z=13.5, dZ=2.0, rows=3, cols=11,
            titan_world_height=1.75, focal_scale=0.85, fog_start_z=5.0, fog_density=0.09,
        )

        # Rising smoke plumes behind Wall & city
        plume = np.exp(-((nx - 0.34) / 0.16) ** 2) * np.clip(1.0 - ny / 0.85, 0, 1) * s_scroll
        plume += np.exp(-((nx - 0.68) / 0.18) ** 2) * np.clip(1.0 - ny / 0.85, 0, 1) * s_scroll * 0.85
        horizon_bg = horizon_bg * (1 - 0.45 * plume[..., None]) + np.array([112, 74, 68], dtype=np.float32) * (0.45 * plume[..., None])

        scene = Image.fromarray(np.clip(horizon_bg, 0, 255).astype(np.uint8), mode="RGB").convert("RGBA")
        # Composite 4 depth layers with 1/Z parallax & dolly scaling
        scene.alpha_composite(shift_layer(mtn_arr, cam_x * 18.0, 2.0 * math.sin(theta), 1.0 + 0.02 * dolly))
        scene.alpha_composite(shift_layer(wall_arr, cam_x * 32.0, 3.0 * math.sin(theta), 1.0 + 0.04 * dolly))
        scene.alpha_composite(shift_layer(city_arr, cam_x * 48.0, 4.0 * math.sin(theta), 1.0 + 0.07 * dolly))
        scene.alpha_composite(shift_layer(fg_arr, cam_x * 74.0, 6.0 * math.sin(theta), 1.0 + 0.11 * dolly))

        img = grade_rumbling(scene.convert("RGB"), vignette_strength=0.35, crimson_tint=0.04)
        img = project_3d_particles(img, particles, t=t, cam_x=cam_x, cam_y=cam_y, horizon_y=0.56)
        frames.append(img)
        if i == 0:
            img.resize((960, 320), Image.Resampling.LANCZOS).save(RUMBLING / "static" / "apocalyptic-landscape.png")

    frames[0].save(
        RUMBLING / "banners" / "apocalyptic-landscape.gif",
        save_all=True,
        append_images=frames[1:],
        optimize=True,
        loop=0,
        duration=[duration_ms] * len(frames),
        disposal=2,
    )


def build_footer_3d_assets(hero_1800: Image.Image, sprites: list[np.ndarray]) -> None:
    """Build Asset 10 static fallback & 3D receding Rumbling Footer GIF (900x300)."""
    w, h = 900, 300
    n_frames = 24
    fps = 12
    duration_ms = int(round(1000 / fps))

    # Receding smaller perspective Eren Founding Titan silhouette (flipped left for footer asymmetry)
    distant_hero = hero_1800.transpose(Image.Transpose.FLIP_LEFT_RIGHT).resize((720, 240), Image.Resampling.LANCZOS)
    padded = Image.new("RGB", (w, h), (16, 10, 10))
    padded.paste(distant_hero, ((w - 720) // 2, 22))
    hero_arr = np.asarray(padded, dtype=np.float32)

    eren_alpha_raw, z_eren = extract_clean_eren_cutout(np.asarray(distant_hero.resize((w, h)), dtype=np.float32))
    # Re-extract directly on padded canvas around flipped Eren (left side x ~ 0.22..0.58)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    ny, nx = yy / h, xx / w
    rgb = hero_arr / 255.0
    lum = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
    hull = gaussian_filter((((nx - 0.42) / 0.24) ** 2 + ((ny - 0.50) / 0.36) ** 2 <= 1.0).astype(np.float32), sigma=3.0)
    eren_alpha = np.clip(hull * np.clip((0.20 - lum) / 0.08, 0.0, 1.0) * 1.2, 0.0, 1.0)
    eren_rgba = np.dstack([hero_arr * 0.75 + np.array([60.0, 16.0, 14.0]) * 0.25, eren_alpha * 215.0])
    z_foot = np.full((h, w), 4.6, dtype=np.float32)

    fog = periodic_fbm(h, w, seed=606, power=2.3, cutoff=0.015)
    h_glow = np.exp(-((ny - 0.50) / 0.26) ** 2)
    particles = make_3d_particles(95, seed=444)

    # Pre-render organic foreground footprint embers
    ember_fg = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    edraw = ImageDraw.Draw(ember_fg)
    rng = np.random.default_rng(609)
    for _ in range(30):
        ex = int(rng.integers(90, w - 90))
        ey = int(rng.integers(244, 290))
        col = (*C_EMBER, 150) if rng.random() < 0.6 else (*C_BLOOD, 135)
        edraw.ellipse([ex - 3, ey - 1, ex + 3, ey + 1], fill=col)
    ember_fg = ember_fg.filter(ImageFilter.GaussianBlur(radius=1.1))
    ember_fg_arr = np.asarray(ember_fg, dtype=np.float32)

    frames: list[Image.Image] = []
    for i in range(n_frames):
        t = i / n_frames
        theta = 2.0 * math.pi * t
        cam_x = 0.22 * math.sin(theta)
        cam_y = 1.40 + 0.04 * math.cos(theta)
        cam_dz = 0.16 * math.sin(theta)

        f_scroll = roll_periodic(fog, dy=-t * h * 0.35, dx=t * w * 0.10)
        sky = np.zeros((h, w, 3), dtype=np.float32)
        sky[..., 0] = 12 + 128 * h_glow + 54 * f_scroll * h_glow
        sky[..., 1] = 9 + 34 * (h_glow ** 1.5) + 18 * f_scroll * h_glow
        sky[..., 2] = 9 + 20 * (h_glow ** 1.6) + 12 * f_scroll * 0.4

        # Live 3D marching anime Colossal Titans in deep misty distance
        bg_army, zmap = render_3d_anime_army(
            sky, sprites, t=t, cam_x=cam_x, cam_y=cam_y,
            horizon_y=0.58, base_z=15.0, dZ=2.1, rows=4, cols=12,
            titan_world_height=1.55, focal_scale=0.85, fog_start_z=4.2, fog_density=0.11,
        )

        # Distant 3D-parallax Founding Titan silhouette veiled in crimson storm mist
        eren_w = warp_layer_3d_parallax(
            eren_rgba, z_foot, cam_x * 3.8, (cam_y - 1.40) * 2.5, cam_dz * 1.4,
            extra_dy=np.full((h, w), 1.8 * abs(math.sin(theta * 2.0)), dtype=np.float32),
        )
        ea = eren_w[..., 3:4] / 255.0
        comp = bg_army * (1 - ea) + eren_w[..., :3] * ea

        # Heavy rolling crimson mist & scorched obsidian foreground with 3D parallax embers
        mist = np.exp(-((ny - 0.60) / 0.19) ** 2) * (0.42 + 0.58 * f_scroll)
        comp = comp * (1 - 0.50 * mist[..., None]) + np.array([104.0, 32.0, 28.0]) * (0.50 * mist[..., None])
        fg = np.clip((ny - 0.74) / 0.20, 0.0, 1.0)[..., None]
        comp = comp * (1 - 0.92 * fg) + np.array([9.0, 9.0, 9.0]) * (0.92 * fg)

        emb_w = warp_layer_3d_parallax(ember_fg_arr, np.full((h, w), 1.8, dtype=np.float32), cam_x * 6.0, 0.0, cam_dz * 2.0)
        ea2 = emb_w[..., 3:4] / 255.0
        comp = comp * (1 - ea2) + emb_w[..., :3] * ea2

        img = grade_rumbling(Image.fromarray(np.clip(comp, 0, 255).astype(np.uint8)), vignette_strength=0.42, crimson_tint=0.05)
        img = project_3d_particles(img, particles, t=t, cam_x=cam_x, cam_y=cam_y, horizon_y=0.58)
        frames.append(img)
        if i == 0:
            img.resize((960, 320), Image.Resampling.LANCZOS).save(RUMBLING / "static" / "rumbling-footer.png")

    frames[0].save(
        RUMBLING / "hero" / "rumbling-footer.gif",
        save_all=True,
        append_images=frames[1:],
        optimize=True,
        loop=0,
        duration=[duration_ms] * len(frames),
        disposal=2,
    )


def build_rumbling_divider_3d_gif(sprites: list[np.ndarray]) -> None:
    """Build Asset 06: Thin horizontal 3D marching anime Colossal Titan divider (1050x48)."""
    w, h = 1050, 48
    n_frames = 24
    fps = 12
    duration_ms = int(round(1000 / fps))

    steam_tile = periodic_fbm(h, w, seed=711, power=2.1, cutoff=0.04)
    particles = make_3d_particles(38, seed=712)
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    glow = np.exp(-((yy - 0.62) / 0.28) ** 2)

    frames: list[Image.Image] = []
    for i in range(n_frames):
        t = i / n_frames
        theta = 2.0 * math.pi * t
        s = roll_periodic(steam_tile, dy=-t * h, dx=t * w * 0.25)
        sky = np.zeros((h, w, 3), dtype=np.float32)
        sky[..., 0] = 9 + glow * (46 + 48 * s)
        sky[..., 1] = 9 + glow * (10 + 14 * s)
        sky[..., 2] = 9 + glow * (10 + 10 * s)

        # Render 2 marching ranks of real anime Colossal Titans with full heads & shoulders framed cleanly!
        cam_x = 0.28 * math.sin(theta)
        comp, _ = render_3d_anime_army(
            sky, sprites, t=t, cam_x=cam_x, cam_y=1.18,
            horizon_y=0.82, base_z=19.5, dZ=2.6, rows=4, cols=16,
            titan_world_height=1.25, focal_scale=0.62, fog_start_z=8.0, fog_density=0.08, near_clip_z=7.2,
        )

        # Blend bottom edge softly into dark crimson horizon baseline
        bot_fade = np.clip((yy - 0.84) / 0.14, 0.0, 1.0)[..., None]
        comp = comp * (1.0 - 0.85 * bot_fade) + np.array([9.0, 9.0, 9.0]) * (0.85 * bot_fade)
        img = Image.fromarray(np.clip(comp, 0, 255).astype(np.uint8), mode="RGB")
        draw = ImageDraw.Draw(img)
        draw.line([(0, h - 2), (w, h - 2)], fill=C_CRIMSON_DARK, width=1)
        img = project_3d_particles(img, particles, t=t, cam_x=cam_x, cam_y=1.18, horizon_y=0.82, focal_scale=0.62)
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
    """Build Asset 08: Subtle obsidian ash, smoke wisps & 3D embers strip (1050x68)."""
    w, h = 1050, 68
    n_frames = 24
    fps = 12
    duration_ms = int(round(1000 / fps))
    steam = periodic_fbm(h, w, seed=811, power=2.2, cutoff=0.028)
    particles = make_3d_particles(85, seed=812)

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
        img = project_3d_particles(img, particles, t=t, cam_x=0.15 * math.sin(2 * math.pi * t), cam_y=1.5, horizon_y=0.5)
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

    skull = [(cx, cy - 585), (cx + 68, cy - 510), (cx + 46, cy - 415), (cx, cy - 380), (cx - 46, cy - 415), (cx - 68, cy - 510)]
    draw.polygon(skull, fill=(*C_VOID, 255), outline=(*C_BONE, 255), width=12)
    for sign in (-1, 1):
        draw.polygon([(cx + sign * 12, cy - 490), (cx + sign * 42, cy - 505), (cx + sign * 32, cy - 476)], fill=(*C_BLOOD, 255))

    return img.convert("RGB").resize((512, 512), Image.Resampling.LANCZOS)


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
    sprites = extract_anime_colossal_sprites()

    print("1/7 Building Hero 3:1 static fallback & Founding Titan portrait...")
    hero_1800 = build_hero_base()
    hero_1800.save(RUMBLING / "hero" / "eren-rumbling-hero.png")
    build_founding_titan_portrait().save(RUMBLING / "characters" / "founding-titan.png")

    print("2/7 Building Founding Titan emblem & classified document texture...")
    emblem = build_founding_titan_emblem()
    emblem.save(RUMBLING / "emblems" / "founding-titan-emblem.png")
    doc_tex = build_classified_document()
    doc_tex.save(RUMBLING / "backgrounds" / "classified-document.png")

    print("3/7 Building Project Cards, Thumbnails, and Intelligence fallback...")
    build_project_cards(doc_tex)
    build_thumbnails(emblem, doc_tex)
    build_github_intelligence_fallback()

    print("4/7 Rendering 3D animated eren-rumbling-hero.gif...")
    build_hero_3d_gif(hero_1800, sprites)

    print("5/7 Rendering 3D animated colossal-army.gif...")
    build_colossal_army_3d_assets(sprites)

    print("6/7 Rendering 3D animated apocalyptic-landscape.gif & rumbling-footer.gif...")
    build_apocalyptic_landscape_3d_assets(sprites)
    build_footer_3d_assets(hero_1800, sprites)

    print("7/7 Rendering 3D animated rumbling-divider.gif & ash-steam.gif...")
    build_rumbling_divider_3d_gif(sprites)
    build_ash_steam_gif()
    print("3D Asset generation complete.")


if __name__ == "__main__":
    main()
