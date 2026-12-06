"""Generate multi-theme Attack on Titan GitHub profile assets.

Produces cohesive animated & static visuals spanning three iconic Attack on Titan moods:
  1. Peaceful Theme (`aot-peaceful-dawn.gif` / `.png`): Golden dawn over Paradis hills,
     distant sunlit Wall Maria in morning mist, ocean reflection & gliding birds.
  2. Survey Corps Spirit (`aot-wings-crest.png`): 4x supersampled Wings of Freedom crest.
  3. Fight / ODM Action Theme (`aot-fight-action.gif`): Real anime Titan silhouette in
     storm steam, additive golden transformation lightning, green/crimson flares & soaring Scouts.
  4. The Rumbling Theme (`aot-rumbling-finale.gif`): Real image-generator Eren Founding
     Titan with 1/Z 3D parallax + live 3D marching Colossal Titan ranks & 3D embers.
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter, map_coordinates

ROOT = Path(__file__).resolve().parent.parent
INPUTS = ROOT / "scripts" / "inputs"
AOT = ROOT / "assets" / "aot"

C_VOID = (11, 14, 18)        # #0B0E12
C_PINE = (47, 74, 59)        # #2F4A3B
C_SEA = (53, 83, 107)        # #35536B
C_CRIMSON = (157, 41, 37)    # #9D2925
C_GOLD = (212, 161, 86)      # #D4A156
C_TEXT = (237, 232, 222)     # #EDE8DE


def ensure_dirs() -> None:
    """Create all target AoT asset directories."""
    for sub in ("hero", "banners", "dividers", "emblems"):
        (AOT / sub).mkdir(parents=True, exist_ok=True)


def periodic_fbm(height: int, width: int, seed: int, power: float = 2.25, cutoff: float = 0.015) -> np.ndarray:
    """Generate a 100% tileable [0, 1] 2D fractional Brownian noise field via FFT."""
    rng = np.random.default_rng(seed)
    white = rng.standard_normal((height, width))
    fy = np.fft.fftfreq(height)[:, None]
    fx = np.fft.rfftfreq(width)[None, :]
    freq = np.sqrt(fx * fx + fy * fy)
    env = 1.0 / np.power(freq * freq + cutoff * cutoff, power / 2.0)
    env[0, 0] = 0.0
    field = np.fft.irfft2(np.fft.rfft2(white) * env, s=(height, width))
    field -= field.min()
    field /= field.max() + 1e-8
    return field.astype(np.float32)


def roll_periodic(arr: np.ndarray, dy: float, dx: float) -> np.ndarray:
    """Smoothly shift a tileable 2D array with bilinear interpolation modulo size."""
    h, w = arr.shape[:2]
    y0, x0 = int(math.floor(dy)), int(math.floor(dx))
    fy, fx = dy - y0, dx - x0
    a00 = np.roll(np.roll(arr, y0 % h, axis=0), x0 % w, axis=1)
    a01 = np.roll(np.roll(arr, y0 % h, axis=0), (x0 + 1) % w, axis=1)
    a10 = np.roll(np.roll(arr, (y0 + 1) % h, axis=0), x0 % w, axis=1)
    a11 = np.roll(np.roll(arr, (y0 + 1) % h, axis=0), (x0 + 1) % w, axis=1)
    return a00 * (1 - fy) * (1 - fx) + a01 * (1 - fy) * fx + a10 * fy * (1 - fx) + a11 * fy * fx


def fbm_1d(length: int, octaves: int = 5, seed: int = 1, base_freq: float = 2.0) -> np.ndarray:
    """Smooth 1D fractal ridge curve."""
    rng = np.random.default_rng(seed)
    xs = np.linspace(0.0, 1.0, length, endpoint=False, dtype=np.float32)
    out = np.zeros(length, dtype=np.float32)
    amp, freq = 0.5, base_freq
    for _ in range(octaves):
        ph = float(rng.uniform(0, 2 * math.pi))
        out += amp * np.sin(2 * math.pi * freq * xs + ph)
        amp *= 0.5
        freq *= 2.0
    return out


def grade_vignette(img: Image.Image, strength: float = 0.20) -> Image.Image:
    """Apply subtle cinematic edge vignette."""
    arr = np.asarray(img.convert("RGB"), dtype=np.float32) / 255.0
    h, w = arr.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = (xx / max(w - 1, 1)) * 2.0 - 1.0
    ny = (yy / max(h - 1, 1)) * 2.0 - 1.0
    rad = np.sqrt(nx * nx * 0.82 + ny * ny * 1.15)
    vig = 1.0 - strength * np.clip((rad - 0.62) / 0.85, 0.0, 1.0) ** 1.75
    arr = arr * vig[..., None] + (1.0 - vig[..., None]) * (11.0 / 255.0)
    return Image.fromarray((np.clip(arr, 0.0, 1.0) * 255).astype(np.uint8), mode="RGB")


# ---------------------------------------------------------------------------
# THEME 1: PEACEFUL ATTACK ON TITAN DAWN (HERO)
# ---------------------------------------------------------------------------

def build_peaceful_dawn_assets() -> None:
    """Build peaceful AoT Hero GIF (1050x350) & static 1800x600 fallback."""
    w, h = 1050, 350
    n_frames, fps = 24, 12
    duration_ms = int(round(1000 / fps))

    clouds = periodic_fbm(h, w, seed=42)
    mist = periodic_fbm(h, w, seed=84)
    ridge = fbm_1d(w, 5, 19, 2.0)

    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx, ny = xx / w, yy / h
    sun_x, sun_y = 0.72, 0.44

    # Pre-seed grass blades (at 2x supersampled coords)
    rng_g = np.random.default_rng(321)
    W2, H2 = w * 2, h * 2
    grass = []
    for _ in range(820):
        gx = float(rng_g.uniform(-16, W2 + 16))
        xn = gx / W2
        base_y = H2 * (0.72 - 0.08 * math.exp(-((xn - 0.24) / 0.36) ** 2) + 0.05 * xn)
        depth = float(rng_g.uniform(0.0, 1.0))
        gy = base_y + depth * (H2 - base_y) * 0.98 + 8.0
        gh = float(rng_g.uniform(24, 58)) * (0.65 + 0.65 * depth)
        sun_l = 0.45 + 0.55 * math.exp(-((xn - sun_x) / 0.50) ** 2)
        grass.append((gx, gy, gh, depth, sun_l))

    frames: list[Image.Image] = []
    for i in range(n_frames):
        t = i / n_frames
        theta = 2.0 * math.pi * t
        cam_x = 0.012 * math.sin(theta)

        st = np.clip(ny / 0.58, 0.0, 1.0)
        r_sky = 22.0 * (1 - st) ** 1.4 + 72.0 * (2 * st * (1 - st)) + 216.0 * (st ** 1.7)
        g_sky = 40.0 * (1 - st) ** 1.4 + 104.0 * (2 * st * (1 - st)) + 168.0 * (st ** 1.8)
        b_sky = 60.0 * (1 - st) ** 1.4 + 128.0 * (2 * st * (1 - st)) + 108.0 * (st ** 1.9)

        dx_s = (nx - sun_x) * (w / h)
        dy_s = ny - sun_y
        dist_s = np.sqrt(dx_s * dx_s + dy_s * dy_s)
        ang_s = np.arctan2(dy_s, dx_s)
        sun_glow = np.exp(-(dist_s / 0.36) ** 1.6)
        sun_core = np.exp(-(dist_s / 0.06) ** 2.0)
        rays = (0.5 + 0.5 * np.sin(ang_s * 10.0 + 0.5 * math.sin(theta))) * np.exp(-dist_s / 0.65) * np.clip(ny / 0.55, 0.0, 1.0)

        c_scroll = roll_periodic(clouds, dy=-t * h * 0.04, dx=t * w * 0.05)
        c_dens = np.clip((c_scroll - 0.42) / 0.54, 0.0, 1.0) * np.exp(-((ny - 0.22) / 0.24) ** 2)
        c_lit = np.exp(-dist_s / 0.48)
        r_sky += 88.0 * sun_glow + 115.0 * sun_core + 22.0 * rays
        g_sky += 66.0 * sun_glow + 102.0 * sun_core + 18.0 * rays
        b_sky += 34.0 * sun_glow + 74.0 * sun_core + 10.0 * rays

        sky = np.stack([
            r_sky * (1 - 0.52 * c_dens) + (55 + 178 * c_lit) * (0.52 * c_dens),
            g_sky * (1 - 0.52 * c_dens) + (72 + 135 * c_lit) * (0.52 * c_dens),
            b_sky * (1 - 0.52 * c_dens) + (88 + 75 * c_lit) * (0.52 * c_dens),
        ], axis=-1)

        # Mirror ocean horizon on right
        water_m = ny >= 0.53
        wy = np.clip((ny - 0.53) / 0.30, 0.001, 1.0)
        ripple = np.sin(wy * 90.0 - theta * 2.0 + 3.0 * np.sin(nx * 18.0 + theta)) * np.cos(nx * 36.0 - theta)
        ref_y = np.clip(0.53 - (ny - 0.53) * 0.68 + 0.01 * ripple * wy, 0.0, 0.525)
        ref_x = np.clip(nx + 0.007 * ripple * wy, 0.0, 0.999)
        water = sky[np.clip((ref_y * h).astype(np.int32), 0, h - 1), np.clip((ref_x * w).astype(np.int32), 0, w - 1)] * 0.72 + np.array([22.0, 44.0, 58.0]) * 0.28
        track = np.exp(-(((nx - sun_x) + 0.022 * ripple) / (0.04 + 0.06 * wy)) ** 2) * (0.65 + 0.35 * ripple)
        water[..., 0] += 82.0 * track
        water[..., 1] += 60.0 * track
        water[..., 2] += 28.0 * track
        sky = np.where(water_m[..., None], water, sky)

        # Distant coastal mountains & soft morning mist
        m_scroll = roll_periodic(mist, dy=-t * h * 0.04, dx=t * w * 0.07)
        y_mtn = 0.53 - (0.04 + 0.095 * np.clip(0.5 + 0.5 * np.roll(ridge, int(cam_x * w)), 0.0, 1.0)) * (1.0 - 0.85 * np.exp(-((nx - sun_x) / 0.26) ** 2))
        m_mask = (ny >= y_mtn) & (ny <= 0.56)
        m_col = np.array([34.0, 54.0, 46.0])[None, None, :]
        base_mist = np.exp(-((ny - 0.535) / 0.04) ** 2) * (0.4 + 0.6 * m_scroll) * 0.42
        m_col = m_col * (1 - base_mist[..., None]) + np.array([210.0, 192.0, 162.0]) * base_mist[..., None]
        sky = np.where(m_mask[..., None], m_col, sky)

        fg = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
        draw = ImageDraw.Draw(fg)

        # Distant misty Wall Maria silhouette receding along the left valley hills (never floating over water)
        w_pts = [(0, int(H2 * 0.58)), (0, int(H2 * 0.45))]
        for x in range(0, int(W2 * 0.30), 16):
            xn = x / W2
            cy_w = int(H2 * 0.45 + 18 * (xn / 0.30) ** 1.3)
            w_pts.append((x, cy_w if (x // 32) % 2 == 0 else cy_w + 5))
            w_pts.append((x + 14, cy_w if (x // 32) % 2 == 0 else cy_w + 5))
        w_pts.extend([(int(W2 * 0.30), int(H2 * 0.56)), (0, int(H2 * 0.58))])
        draw.polygon(w_pts, fill=(52, 62, 62, 145))

        # Peaceful white birds gliding across golden sky
        for bx_0, by_0, ph_b in [(0.48, 0.28, 0.1), (0.52, 0.31, 0.35), (0.55, 0.26, 0.6), (0.60, 0.33, 0.85)]:
            bx = int(W2 * (bx_0 + 0.03 * math.sin(theta + ph_b)))
            by = int(H2 * (by_0 + 0.015 * math.cos(theta + ph_b)))
            wing = 8.0 * math.sin(theta * 2.0 + ph_b * 6.0)
            draw.line([(bx - 14, by - wing), (bx, by), (bx + 14, by - wing)], fill=(242, 232, 212, 220), width=3)

        # Foreground Paradis green hillside
        hill_pts = [(0, H2)]
        for x in range(0, W2 + 24, 24):
            xn = x / W2
            hy = H2 * (0.72 - 0.08 * math.exp(-((xn - 0.24) / 0.36) ** 2) + 0.05 * xn)
            hill_pts.append((x, hy))
        hill_pts.append((W2, H2))
        draw.polygon(hill_pts, fill=(32, 50, 36, 255))

        # Calm Scout silhouette overlooking ocean horizon with gently billowing emerald cloak
        sx = int(W2 * (0.28 - cam_x * 1.4))
        sy = int(H2 * 0.58)
        breeze = 8.0 * math.sin(theta * 2.0) + 5.0
        draw.polygon([(sx - 9, sy + 52), (sx - 2, sy + 102), (sx - 12, sy + 102)], fill=(20, 26, 22, 255))
        draw.polygon([(sx + 8, sy + 52), (sx + 15, sy + 102), (sx + 4, sy + 102)], fill=(20, 26, 22, 255))
        draw.polygon([(sx - 15, sy + 8), (sx - 6, sy + 2), (sx + 6, sy + 2), (sx + 15, sy + 8), (sx + 13, sy + 56), (sx - 14, sy + 56)], fill=(22, 28, 24, 255))
        draw.polygon([(sx - 14, sy + 7), (sx + 14, sy + 7), (sx + 16 + breeze * 0.3, sy + 46), (sx - 28 - breeze * 1.1, sy + 52), (sx - 34 - breeze * 1.2, sy + 32)], fill=(40, 70, 50, 255))
        draw.line([(sx + 14, sy + 9), (sx + 13, sy + 44)], fill=(225, 186, 114, 180), width=3)
        draw.ellipse([sx - 10, sy - 19, sx + 10, sy + 3], fill=(20, 24, 22, 255))
        draw.polygon([(sx - 10, sy - 12), (sx - 19 - breeze * 0.4, sy - 3), (sx - 7, sy + 1)], fill=(24, 28, 22, 255))

        for gx, gy, gh, depth, sun_l in grass:
            wind = 10.0 * math.sin(theta - gx * 0.008) + 6.5
            tx_g, ty_g = gx + wind * (0.5 + 0.6 * depth), gy - gh
            col = (int(56 + 96 * sun_l), int(84 + 78 * sun_l), int(48 + 30 * sun_l), 225)
            draw.line([(gx, gy), (tx_g, ty_g)], fill=col, width=2 if depth < 0.6 else 3)

        fg_1x = fg.resize((w, h), Image.Resampling.LANCZOS)
        bg_rgba = Image.fromarray(np.clip(sky, 0, 255).astype(np.uint8), mode="RGB").convert("RGBA")
        frames.append(grade_vignette(Image.alpha_composite(bg_rgba, fg_1x).convert("RGB"), strength=0.18))

    frames[0].resize((1800, 600), Image.Resampling.LANCZOS).save(AOT / "hero" / "aot-peaceful-dawn.png")
    frames[0].save(
        AOT / "hero" / "aot-peaceful-dawn.gif",
        save_all=True,
        append_images=frames[1:],
        optimize=True,
        loop=0,
        duration=[duration_ms] * len(frames),
        disposal=2,
    )


# ---------------------------------------------------------------------------
# THEME 2: SURVEY CORPS WINGS CREST & FIGHT / ODM ACTION BANNER
# ---------------------------------------------------------------------------

def build_wings_crest() -> Image.Image:
    """4x supersampled Survey Corps Wings of Freedom inspired emblem."""
    s = 2048
    img = Image.new("RGBA", (s, s), (*C_VOID, 255))
    draw = ImageDraw.Draw(img)
    cx, cy = s // 2, s // 2

    draw.ellipse([cx - 830, cy - 830, cx + 830, cy + 830], outline=(*C_PINE, 255), width=14)
    draw.ellipse([cx - 755, cy - 755, cx + 755, cy + 755], outline=(*C_GOLD, 175), width=5)

    shield = [(cx - 210, cy - 160), (cx + 210, cy - 160), (cx + 190, cy + 160), (cx, cy + 360), (cx - 190, cy + 160)]
    draw.polygon(shield, fill=(19, 25, 32, 255), outline=(*C_GOLD, 220), width=10)

    for sign in (-1, 1):
        for k in range(7):
            y0 = cy - 260 + k * 75
            x0 = cx + sign * (70 + k * 14)
            tip_x = cx + sign * (620 - k * 52)
            tip_y = cy - 510 + k * 96
            poly = [(x0, y0), (cx + sign * (340 - k * 24), tip_y + 10), (tip_x, tip_y), (cx + sign * (320 - k * 28), y0 + 46), (x0, y0 + 54)]
            col = (*C_TEXT, 245) if k % 2 == 0 else (206, 200, 188, 235)
            draw.polygon(poly, fill=col, outline=(*C_VOID, 255), width=6)

        for k in range(5):
            y0 = cy - 110 + k * 64
            x0 = cx + sign * (55 + k * 10)
            tip_x = cx + sign * (420 - k * 38)
            tip_y = cy - 240 + k * 78
            poly = [(x0, y0), (cx + sign * (240 - k * 20), tip_y + 8), (tip_x, tip_y), (cx + sign * (220 - k * 22), y0 + 40), (x0, y0 + 46)]
            draw.polygon(poly, fill=(*C_SEA, 245), outline=(*C_VOID, 255), width=6)

    draw.polygon([(cx, cy - 390), (cx + 22, cy + 40), (cx, cy + 310), (cx - 22, cy + 40)], fill=(*C_GOLD, 245))
    return img.convert("RGB").resize((512, 512), Image.Resampling.LANCZOS)


def extract_anime_colossal_sprites() -> list[np.ndarray]:
    """Extract 4 crisp anime-rendered Colossal Titan RGBA sprites from eren-rumbling-hero-raw.jpg."""
    raw = np.asarray(Image.open(INPUTS / "eren-rumbling-hero-raw.jpg").convert("RGB"), dtype=np.float32)
    boxes = [(16, 404, 74, 558), (108, 408, 172, 548), (266, 402, 338, 566), (356, 420, 418, 544)]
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
        y_top = np.clip((ny - 0.01) / 0.06, 0.0, 1.0)
        y_bot = np.clip((1.0 - ny) / 0.20, 0.0, 1.0)
        alpha = gaussian_filter(sil * x_env * y_top, sigma=0.65) * y_bot
        sprites.append(np.dstack([patch, np.clip(alpha * 1.35, 0.0, 1.0) * 255.0]).astype(np.float32))
    return sprites


def build_fight_action_gif(sprites: list[np.ndarray]) -> None:
    """Build Fight/ODM Scout Action Banner GIF (1050x240, 24 frames @ 12 FPS)."""
    w, h = 1050, 240
    n_frames, fps = 24, 12
    duration_ms = int(round(1000 / fps))

    clouds = periodic_fbm(h, w, seed=55)
    steam = periodic_fbm(h, w, seed=155, power=2.3, cutoff=0.022)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx, ny = xx / w, yy / h

    # Prepare anime Titan bust re-graded for twilight indigo + electric amber lightning rim
    sp = sprites[2].copy()
    sp_rgb = sp[..., :3].copy()
    sp_rgb[..., 0] = np.clip(sp[..., 0] * 1.05 + 12.0, 0, 255)
    sp_rgb[..., 1] = np.clip(sp[..., 1] * 0.85 + 6.0, 0, 255)
    sp_rgb[..., 2] = np.clip(sp[..., 2] * 1.05 + 10.0, 0, 255)
    titan_rgba = Image.fromarray(np.dstack([sp_rgb, sp[..., 3]]).astype(np.uint8), mode="RGBA")
    tw = int(w * 0.185)
    th = int(tw * (titan_rgba.height / titan_rgba.width))
    titan_img = titan_rgba.resize((tw, th), Image.Resampling.LANCZOS).filter(ImageFilter.UnsharpMask(radius=1.2, percent=135, threshold=2))
    # Subtle golden transformation rim glow around Titan alpha edge
    t_arr = np.asarray(titan_img, dtype=np.float32)
    t_a = t_arr[..., 3] / 255.0
    t_edge = np.clip(t_a - gaussian_filter(t_a, sigma=3.5), 0.0, 1.0)
    t_arr[..., 0] = np.clip(t_arr[..., 0] + t_edge * 220.0, 0, 255)
    t_arr[..., 1] = np.clip(t_arr[..., 1] + t_edge * 165.0, 0, 255)
    t_arr[..., 2] = np.clip(t_arr[..., 2] + t_edge * 65.0, 0, 255)
    titan_img = Image.fromarray(t_arr.astype(np.uint8), mode="RGBA")

    frames: list[Image.Image] = []
    W2, H2 = w * 2, h * 2

    for i in range(n_frames):
        t = i / n_frames
        theta = 2.0 * math.pi * t
        c_scroll = roll_periodic(clouds, dy=-t * h * 0.10, dx=-t * w * 0.14)
        s_scroll = roll_periodic(steam, dy=-t * h * 0.65, dx=t * w * 0.10)
        bolt_pulse = max(0.0, math.sin(theta * 2.0 + 0.4)) ** 2

        lx, ly = 0.79, 0.36
        dist_l = np.sqrt(((nx - lx) * (w / h)) ** 2 + (ny - ly) ** 2)
        lightning_glow = np.exp(-(dist_l / 0.38) ** 1.45) * (0.48 + 0.46 * bolt_pulse)

        r_sky = 24.0 + 36.0 * c_scroll + 185.0 * lightning_glow
        g_sky = 34.0 + 46.0 * c_scroll + 128.0 * lightning_glow
        b_sky = 54.0 + 64.0 * c_scroll + 52.0 * lightning_glow
        bg = Image.fromarray(np.clip(np.stack([r_sky, g_sky, b_sky], axis=-1), 0, 255).astype(np.uint8), mode="RGB").convert("RGBA")

        # Electric golden Titan lightning behind the emerging Titan!
        bolt_l = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        bdraw = ImageDraw.Draw(bolt_l)
        rng_b = np.random.default_rng((i // 3) + 17)
        b_al = int(170 + 85 * bolt_pulse)
        for bx_s in (int(w * 0.72), int(w * 0.80), int(w * 0.88)):
            pts = [(bx_s, 0)]
            px, py = float(bx_s), 0.0
            for step in range(7):
                px += float(rng_b.uniform(-14, 14))
                py += float(rng_b.uniform(16, 26))
                pts.append((px, py))
                if step in (2, 4):
                    bdraw.line([(px, py), (px + float(rng_b.uniform(-28, 28)), py + 24)], fill=(242, 188, 78, int(b_al * 0.7)), width=2)
            bdraw.line(pts, fill=(248, 200, 90, b_al), width=4)
            bdraw.line(pts, fill=(255, 245, 215, b_al), width=1)
        bg = Image.alpha_composite(bg, bolt_l.filter(ImageFilter.GaussianBlur(radius=3.5)))
        bg = Image.alpha_composite(bg, bolt_l)

        # Emerging anime Titan silhouette
        tx = int(w * 0.72 + 2.5 * math.sin(theta))
        ty = int(h * 0.09 + 3.0 * math.sin(theta * 2.0))
        bg.alpha_composite(titan_img, (tx, ty))

        # Swirling storm steam around Titan lower chest & rooftops
        bg_arr = np.asarray(bg.convert("RGB"), dtype=np.float32)
        st_band = np.exp(-((ny - 0.72) / 0.18) ** 2) * np.clip((s_scroll - 0.30) / 0.70, 0.0, 1.0)
        bg_arr = bg_arr * (1 - 0.45 * st_band[..., None]) + np.array([150.0, 145.0, 142.0]) * (0.45 * st_band[..., None])
        bg = Image.fromarray(np.clip(bg_arr, 0, 255).astype(np.uint8), mode="RGB").convert("RGBA")

        # 2x supersampled Shiganshina rooftops, flare smoke, anchored ODM cables & Scouts
        fg = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
        fdraw = ImageDraw.Draw(fg)
        roofs = [
            [(0, H2), (0, 355), (95, 295), (190, 355), (190, H2)],
            [(175, H2), (175, 380), (270, 320), (365, 380), (365, H2)],
            [(390, H2), (390, 310), (430, 212), (470, 310), (470, H2)],  # clock spire (anchor)
            [(490, H2), (490, 368), (600, 305), (710, 368), (710, H2)],
            [(740, H2), (740, 392), (845, 338), (950, 392), (950, H2)],
            [(980, H2), (980, 360), (1075, 298), (1170, 360), (1170, H2)],  # east gable (anchor)
            [(1760, H2), (1760, 348), (1860, 285), (1960, 348), (1960, H2)],
            [(1940, H2), (1940, 376), (W2, 325), (W2, H2)],
        ]
        for poly in roofs:
            fdraw.polygon(poly, fill=(10, 13, 18, 255))
        # Faint warm Shiganshina gable window lights for architectural scale
        for wx, wy in [(88, 398), (104, 398), (262, 412), (594, 405), (838, 424), (1068, 396)]:
            fdraw.rectangle([wx, wy, wx + 8, wy + 12], fill=(214, 152, 74, 165))

        smoke_l = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
        sdraw = ImageDraw.Draw(smoke_l)
        for fx0, fy0, vx, vy, col in [
            (0.14, 0.80, 0.16, 0.54, (112, 208, 138)),
            (0.28, 0.83, 0.13, 0.58, (195, 78, 68)),
        ]:
            for s in range(18):
                st = ((t + s * 0.016) % 1.0)
                px = W2 * (fx0 + vx * st)
                py = H2 * (fy0 - vy * st + 0.18 * st * st)
                rad = 4 + (1.0 - s / 18.0) * 14
                sdraw.ellipse([px - rad, py - rad, px + rad, py + rad], fill=(*col, int(135 * (s / 18.0))))
        fg = Image.alpha_composite(fg, smoke_l.filter(ImageFilter.GaussianBlur(radius=6)))
        fdraw = ImageDraw.Draw(fg)

        # Anchored Scouts (cables terminate cleanly at Titan upper torso/nape & rooftop gables)
        sc1_x = int(W2 * (0.28 + 0.26 * t))
        sc1_y = int(H2 * (0.54 - 0.18 * math.sin(math.pi * t)))
        sc2_x = int(W2 * (0.14 + 0.26 * ((t + 0.45) % 1.0)))
        sc2_y = int(H2 * (0.66 - 0.15 * math.sin(math.pi * ((t + 0.45) % 1.0))))

        titan_shoulder_anchor = ((tx + int(tw * 0.34)) * 2, (ty + int(h * 0.52)) * 2)
        titan_nape_anchor = ((tx + int(tw * 0.48)) * 2, (ty + int(h * 0.26)) * 2)
        roof_spire_anchor = (430, 218)
        east_gable_anchor = (1075, 302)

        for (sx, sy, a1, a2, sc) in [
            (sc1_x, sc1_y, titan_nape_anchor, east_gable_anchor, 1.0),
            (sc2_x, sc2_y, titan_shoulder_anchor, roof_spire_anchor, 0.82),
        ]:
            fdraw.line([(sx, sy + 6), a1], fill=(224, 232, 240, 200), width=2)
            fdraw.line([(sx, sy + 10), a2], fill=(185, 200, 218, 155), width=2)
            fdraw.polygon([
                (sx - int(10 * sc), sy + int(6 * sc)),
                (sx - int(125 * sc), sy + int(42 * sc)),
                (sx - int(116 * sc), sy + int(20 * sc)),
            ], fill=(215, 232, 242, 130))
            fdraw.polygon([
                (sx - int(42 * sc), sy + int(8 * sc)),
                (sx + int(8 * sc), sy - int(10 * sc)),
                (sx + int(18 * sc), sy + int(8 * sc)),
                (sx - int(26 * sc), sy + int(22 * sc)),
            ], fill=(38, 70, 52, 255))
            fdraw.ellipse([sx + int(4 * sc), sy - int(20 * sc), sx + int(20 * sc), sy - int(4 * sc)], fill=(16, 20, 24, 255))
            fdraw.line([(sx + int(12 * sc), sy), (sx + int(46 * sc), sy - int(16 * sc))], fill=(238, 244, 250, 240), width=3)
            fdraw.line([(sx + int(8 * sc), sy + int(7 * sc)), (sx + int(40 * sc), sy - int(3 * sc))], fill=(220, 230, 242, 215), width=2)

        fg_1x = fg.resize((w, h), Image.Resampling.LANCZOS)
        frames.append(grade_vignette(Image.alpha_composite(bg, fg_1x).convert("RGB"), strength=0.22))

    frames[0].save(
        AOT / "banners" / "aot-fight-action.gif",
        save_all=True,
        append_images=frames[1:],
        optimize=True,
        loop=0,
        duration=[duration_ms] * len(frames),
        disposal=2,
    )


# ---------------------------------------------------------------------------
# THEME 3: THE RUMBLING FINALE (3D FOUNDING TITAN & MARCHING COLOSSAL RANKS)
# ---------------------------------------------------------------------------

def animate_titan_sprite(sprite: np.ndarray, phase: float) -> np.ndarray:
    h, w = sprite.shape[:2]
    w_ang = 2.0 * math.pi * phase
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    ny = yy / max(h - 1, 1)
    nx = (xx / max(w - 1, 1)) * 2.0 - 1.0
    dx = -0.065 * math.sin(w_ang) * (ny - 0.45) * h * 0.48 * np.clip((0.72 - ny) / 0.45, 0.0, 1.0)
    arm_zone = np.clip((np.abs(nx) - 0.30) / 0.25, 0.0, 1.0) * np.clip((ny - 0.18) / 0.15, 0.0, 1.0)
    arm_dy = 3.8 * math.sin(w_ang) * np.sign(nx) * arm_zone
    leg_zone = np.clip((ny - 0.56) / 0.20, 0.0, 1.0)
    leg_dy = (max(0.0, math.sin(w_ang)) * (nx < 0.0).astype(np.float32) + max(0.0, -math.sin(w_ang)) * (nx >= 0.0).astype(np.float32)) * 5.0 * leg_zone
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
    horizon_y: float = 0.61,
    base_z: float = 13.0,
    dZ: float = 2.15,
    rows: int = 5,
    cols: int = 14,
    titan_world_height: float = 1.42,
    focal_scale: float = 0.85,
) -> tuple[np.ndarray, np.ndarray]:
    h, w = canvas.shape[:2]
    focal = w * focal_scale
    cx, cy = w * 0.5, h * horizon_y
    out = canvas.astype(np.float32).copy()
    zmap = np.full((h, w), 30.0, dtype=np.float32)

    items = []
    for row_i in range(rows):
        z = base_z - row_i * dZ - t * (2.0 * dZ)
        if z < 1.9 or z > base_z + 0.5:
            continue
        span = 13.5 * (z / 5.5)
        stagger = 0.52 if (row_i % 2) else -0.52
        for c in range(cols):
            wx = -span / 2 + span * (c / max(cols - 1, 1)) + stagger
            items.append((z, wx, (c + row_i * 2) % len(sprites), (t * 2.0 + c * 0.27 + row_i * 0.43) % 1.0))

    items.sort(key=lambda it: -it[0])
    for z, wx, sp_idx, phase in items:
        sp = animate_titan_sprite(sprites[sp_idx], phase)
        sh, sw = sp.shape[:2]
        bob_world = 0.055 * abs(math.sin(2.0 * math.pi * phase))
        pix_h = max(8, int(round(focal * (titan_world_height / z))))
        pix_w = max(4, int(round(pix_h * (sw / sh))))
        v_bot = cy + focal * ((cam_y - bob_world) / z)
        v_top = int(round(v_bot - pix_h))
        u_left = int(round(cx + focal * ((wx - cam_x) / z) - pix_w * 0.5))
        if u_left >= w or u_left + pix_w <= 0 or v_top >= h or v_top + pix_h <= 0:
            continue
        resized = np.asarray(Image.fromarray(np.clip(sp, 0, 255).astype(np.uint8), mode="RGBA").resize((pix_w, pix_h), Image.Resampling.BILINEAR), dtype=np.float32)
        sx0, sy0 = max(0, -u_left), max(0, -v_top)
        sx1, sy1 = min(pix_w, w - u_left), min(pix_h, h - v_top)
        dx0, dy0 = max(0, u_left), max(0, v_top)
        dx1, dy1 = dx0 + (sx1 - sx0), dy0 + (sy1 - sy0)
        if dx1 <= dx0 or dy1 <= dy0:
            continue
        far_fade = np.clip((base_z - z) / (dZ * 1.05), 0.0, 1.0)
        near_fade = np.clip((z - 1.9) / 1.05, 0.0, 1.0)
        fog_amt = np.clip(1.0 - math.exp(-max(0.0, z - 5.6) * 0.08), 0.0, 0.84)
        patch = resized[sy0:sy1, sx0:sx1, :]
        rgb = patch[..., :3] * (1.0 - fog_amt) + np.array([124.0, 32.0, 26.0], dtype=np.float32) * fog_amt
        a = (patch[..., 3:4] / 255.0) * far_fade * near_fade
        out[dy0:dy1, dx0:dx1, :] = out[dy0:dy1, dx0:dx1, :] * (1.0 - a) + rgb * a
        zmap[dy0:dy1, dx0:dx1][a[..., 0] > 0.25] = np.minimum(zmap[dy0:dy1, dx0:dx1][a[..., 0] > 0.25], z)
    return out, zmap


def warp_layer_3d_parallax(
    img_arr: np.ndarray,
    depth_map: np.ndarray,
    cam_dx: float,
    cam_dy: float,
    cam_dz: float,
    extra_dx: np.ndarray | None = None,
    extra_dy: np.ndarray | None = None,
) -> np.ndarray:
    h, w = img_arr.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    cx, cy = w * 0.5, h * 0.5
    inv_z = 1.0 / np.maximum(depth_map - cam_dz, 0.8)
    disp_x = 950.0 * cam_dx * inv_z * 0.08 + (xx - cx) * (cam_dz * inv_z * 0.18) + (extra_dx if extra_dx is not None else 0.0)
    disp_y = 950.0 * cam_dy * inv_z * 0.08 + (yy - cy) * (cam_dz * inv_z * 0.18) + (extra_dy if extra_dy is not None else 0.0)
    src_y = np.clip(yy - disp_y, 0, h - 1)
    src_x = np.clip(xx - disp_x, 0, w - 1)
    out = np.empty_like(img_arr)
    for c in range(img_arr.shape[2]):
        out[..., c] = map_coordinates(img_arr[..., c], [src_y, src_x], order=1, mode="reflect")
    return out


def build_rumbling_finale_gif(sprites: list[np.ndarray]) -> None:
    """Build Rumbling Closing Vista GIF (1050x350) with 3D Founding Titan + marching Colossal ranks."""
    raw = Image.open(INPUTS / "eren-rumbling-hero-raw.jpg").convert("RGB")
    rw, rh = raw.size
    band = raw.crop((0, int(rh * 0.095), rw, int(rh * 0.845)))
    bh = band.height
    target_w = bh * 3
    left_ext = 224
    arr = np.asarray(band, dtype=np.float32)
    canvas = np.zeros((bh, target_w, 3), dtype=np.float32)
    canvas[:, left_ext : left_ext + rw, :] = arr
    blend_w = 80
    left_shifted = np.roll(arr[:, 15 : 15 + left_ext + blend_w, :], 5, axis=0)
    alpha_l = 0.5 - 0.5 * np.cos(np.linspace(0.0, math.pi, blend_w, dtype=np.float32))[None, :, None]
    canvas[:, :left_ext, :] = left_shifted[:, :left_ext, :]
    canvas[:, left_ext : left_ext + blend_w, :] = left_shifted[:, left_ext : left_ext + blend_w, :] * (1 - alpha_l) + arr[:, :blend_w, :] * alpha_l
    right_ext = target_w - rw - left_ext
    right_shifted = np.roll(arr[:, rw - (right_ext + blend_w) : rw, :], 4, axis=0)
    alpha_r = 1.0 - alpha_l
    seam_x = left_ext + rw - blend_w
    canvas[:, left_ext + rw :, :] = right_shifted[:, blend_w:, :]
    canvas[:, seam_x : seam_x + blend_w, :] = arr[:, rw - blend_w :, :] * alpha_r + right_shifted[:, :blend_w, :] * (1 - alpha_r)

    w, h = 1050, 350
    hero_arr = np.asarray(Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8)).resize((w, h), Image.Resampling.LANCZOS), dtype=np.float32)

    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx, ny = xx / w, yy / h
    lum = (0.299 * hero_arr[..., 0] + 0.587 * hero_arr[..., 1] + 0.114 * hero_arr[..., 2]) / 255.0

    dome = (((nx - 0.585) / 0.245) ** 2 + ((ny - 0.56) / 0.43) ** 2) <= 1.0
    crest = (((nx - 0.57) / 0.155) ** 2 + ((ny - 0.30) / 0.21) ** 2) <= 1.0
    skull = (((nx - 0.775) / 0.062) ** 2 + ((ny - 0.30) / 0.155) ** 2) <= 1.0
    tail = (nx >= 0.30) & (nx <= 0.48) & (ny >= 0.62) & (ny <= 0.89) & (np.abs((ny - 0.88) + (nx - 0.31) * 1.35) < 0.055)
    hull = np.clip(gaussian_filter((dome | crest | skull | tail).astype(np.float32), sigma=2.2) * 1.4, 0.0, 1.0)
    eren_alpha = gaussian_filter(np.clip(hull * np.clip((0.22 - lum) / 0.09, 0.0, 1.0) * 1.25, 0.0, 1.0), sigma=0.4)
    eren_rgba = np.dstack([hero_arr, eren_alpha * 255.0])
    z_eren = np.where(skull, 2.55, 3.2 + 0.9 * (1.0 - np.clip((nx - 0.35) / 0.45, 0.0, 1.0)) + 0.5 * ((ny - 0.45) ** 2))

    # Inpaint clean sky behind Eren
    clouds = periodic_fbm(h, w, seed=101, power=2.2, cutoff=0.016)
    h_glow = np.exp(-((ny - 0.56) / 0.24) ** 2)
    skull_box = np.exp(-((nx - 0.775) / 0.055) ** 4) * np.exp(-((ny - 0.30) / 0.145) ** 4)
    clean_mask = np.clip(np.maximum(np.clip(gaussian_filter((eren_alpha > 0.06).astype(np.float32), sigma=5.5) * 2.8, 0.0, 1.0), skull_box), 0.0, 1.0)
    sky_blur = gaussian_filter(hero_arr, sigma=(4.0, 28.0, 0.0))
    left_s = np.mean(hero_arr[:, int(w * 0.21) : int(w * 0.26), :], axis=1, keepdims=True)
    right_s = np.mean(hero_arr[:, int(w * 0.87) : int(w * 0.93), :], axis=1, keepdims=True)
    bx = np.clip((nx - 0.26) / 0.61, 0.0, 1.0)[..., None]
    sky_fill = np.clip((0.55 * sky_blur + 0.45 * (left_s * (1 - bx) + right_s * bx)) * (0.85 + 0.30 * clouds[..., None]), 0, 255)
    sky_h = hero_arr * (1 - clean_mask[..., None]) + sky_fill * clean_mask[..., None]
    mist_band = np.clip((ny - 0.47) / 0.14, 0.0, 1.0) * np.clip((0.90 - ny) / 0.10, 0.0, 1.0)
    mist_col = np.stack([112.0 * h_glow + 32.0 * clouds + 12.0, 28.0 * h_glow + 12.0 * clouds + 8.0, 22.0 * h_glow + 10.0 * clouds + 8.0], axis=-1)
    sky_h = sky_h * (1 - 0.96 * mist_band[..., None]) + mist_col * (0.96 * mist_band[..., None])

    steam = periodic_fbm(h, w, seed=303, power=2.3, cutoff=0.019)
    arm_mask = np.exp(-((nx - 0.71) / 0.10) ** 4) * np.clip((ny - 0.32) / 0.20, 0.0, 1.0)
    rng_p = np.random.default_rng(111)
    particles = [
        (float(rng_p.uniform(-5.5, 5.5)), float(rng_p.uniform(0.1, 3.0)), float(rng_p.uniform(1.4, 15.0)),
         float(rng_p.uniform(0.15, 0.55)), float(rng_p.uniform(0.6, 1.8)), float(rng_p.uniform(1.1, 2.2)),
         float(rng_p.uniform(0.0, 1.0)), bool(rng_p.random() < 0.55))
        for _ in range(110)
    ]

    n_frames, fps = 24, 12
    duration_ms = int(round(1000 / fps))
    frames: list[Image.Image] = []
    for i in range(n_frames):
        t = i / n_frames
        theta = 2.0 * math.pi * t
        cam_x = 0.28 * math.sin(theta)
        cam_y = 1.44 + 0.045 * math.cos(theta)
        cam_dz = 0.20 * math.sin(theta)

        sky_w = warp_layer_3d_parallax(sky_h, np.full((h, w), 24.0, dtype=np.float32), cam_x * 3.0, cam_y - 1.44, cam_dz)
        bg_army, zmap = render_3d_anime_army(sky_w, sprites, t=t, cam_x=cam_x, cam_y=cam_y)
        depth_fac = np.clip((zmap - 3.0) / 10.0, 0.0, 1.0)
        s_band = np.exp(-((ny - 0.82) / 0.095) ** 2) * (0.40 + 0.60 * roll_periodic(steam, dy=-t * h, dx=t * w * 0.15))
        s_alpha = np.clip(s_band * (0.44 + 0.32 * depth_fac), 0.0, 0.76)
        bg_army = bg_army * (1 - s_alpha[..., None]) + np.array([154.0, 122.0, 114.0]) * s_alpha[..., None]

        eren_sway_x = 3.4 * math.sin(theta) * np.clip(1.0 - ny / 0.85, 0.0, 1.0) + 4.4 * math.sin(theta * 2.0) * arm_mask
        eren_bob_y = 2.8 * abs(math.sin(theta * 2.0))
        eren_w = warp_layer_3d_parallax(eren_rgba, z_eren, cam_x * 4.5, (cam_y - 1.44) * 3.0, cam_dz * 1.6, extra_dx=eren_sway_x, extra_dy=np.full((h, w), eren_bob_y, dtype=np.float32))
        ea = eren_w[..., 3:4] / 255.0
        comp = bg_army * (1 - ea) + eren_w[..., :3] * ea

        fg_m = np.clip((ny - 0.84) / 0.05, 0.0, 1.0)
        fg_z = np.clip(2.4 - (ny - 0.84) * 8.0, 1.1, 2.4)
        pin_bot = 1.0 - np.clip((ny - 0.92) / 0.08, 0.0, 1.0)
        fg_w = warp_layer_3d_parallax(hero_arr, fg_z, cam_x * 5.8, (cam_y - 1.44) * 3.0 * pin_bot, cam_dz * 1.4 * pin_bot)
        comp = comp * (1 - fg_m[..., None]) + fg_w * fg_m[..., None]

        img = Image.fromarray(np.clip(comp, 0, 255).astype(np.uint8), mode="RGB").convert("RGBA")
        ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        focal = w * 0.85
        for x0, y0, z0, vx, vy, sz, ph, emb in particles:
            wz = 1.4 + ((z0 - t * 13.6) - 1.4) % 13.6
            wx = x0 + vx * math.sin(2.0 * math.pi * (t + ph))
            wy = (y0 + vy * t) % 3.2
            u = w * 0.5 + focal * ((wx - cam_x) / wz)
            v = h * 0.61 - focal * ((wy - cam_y) / wz)
            if 0 <= u < w and 0 <= v < h:
                rad = max(0.7, min(3.4, sz * (4.2 / wz)))
                al = int(205 * (math.sin(math.pi * ((wz - 1.4) / 13.6)) ** 0.7) * (0.55 + 0.45 * math.sin(2 * math.pi * (t + ph))))
                if al > 12:
                    od.ellipse([u - rad, v - rad, u + rad, v + rad], fill=(235, 118, 56, al) if emb else (150, 142, 136, int(al * 0.6)))
        frames.append(grade_vignette(Image.alpha_composite(img, ov).convert("RGB"), strength=0.22))

    frames[0].save(
        AOT / "hero" / "aot-rumbling-finale.gif",
        save_all=True,
        append_images=frames[1:],
        optimize=True,
        loop=0,
        duration=[duration_ms] * len(frames),
        disposal=2,
    )


def build_divider_gif() -> None:
    """Build quiet multi-tone AoT horizon divider (1050x28)."""
    w, h = 1050, 28
    n_frames, fps = 24, 12
    duration_ms = int(round(1000 / fps))
    mist = periodic_fbm(h, w, seed=511, power=2.2, cutoff=0.04)
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    glow = np.exp(-((yy - 0.55) / 0.25) ** 2)

    frames: list[Image.Image] = []
    for i in range(n_frames):
        t = i / n_frames
        m = roll_periodic(mist, dy=0.0, dx=t * w * 0.20)
        arr = np.zeros((h, w, 3), dtype=np.float32)
        arr[..., 0] = 11 + glow * (30 + 38 * m)
        arr[..., 1] = 14 + glow * (38 + 34 * m)
        arr[..., 2] = 18 + glow * (48 + 38 * m)
        img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB")
        draw = ImageDraw.Draw(img)
        draw.line([(0, h // 2), (w, h // 2)], fill=C_SEA, width=1)
        gx = int(w * (0.5 + 0.30 * math.sin(2 * math.pi * t)))
        draw.line([(gx - 65, h // 2), (gx + 65, h // 2)], fill=C_GOLD, width=1)
        frames.append(img)

    frames[0].save(
        AOT / "dividers" / "aot-divider.gif",
        save_all=True,
        append_images=frames[1:],
        optimize=True,
        loop=0,
        duration=[duration_ms] * len(frames),
        disposal=2,
    )


def main() -> None:
    ensure_dirs()
    sprites = extract_anime_colossal_sprites()

    print("1/5 Building Peaceful AoT Dawn Hero (GIF + static fallback)...")
    build_peaceful_dawn_assets()

    print("2/5 Building Survey Corps Wings Crest...")
    build_wings_crest().save(AOT / "emblems" / "aot-wings-crest.png")

    print("3/5 Building Fight / ODM Scout Action Banner...")
    build_fight_action_gif(sprites)

    print("4/5 Building 3D Rumbling Finale GIF...")
    build_rumbling_finale_gif(sprites)

    print("5/5 Building Minimal Horizon Divider GIF...")
    build_divider_gif()
    print("Multi-theme AoT asset generation complete.")


if __name__ == "__main__":
    main()
