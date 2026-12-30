"""Generate copyright-free assets for the Orbitals Arabic WPF GUI installer.

Outputs into installer/assets/:
  - Changa-SemiBold.ttf   (static weight 600, SIL OFL 1.1)
  - Changa-ExtraBold.ttf  (static weight 800, SIL OFL 1.1)
  - bg_starfield.jpg      (1400x1260 procedural starry nebula matching the start screen)
"""
import math
import os
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fansub_font as FF
from paths import FONTS_DIR, INSTALLER_DIR

OUT_DIR = INSTALLER_DIR / 'assets'


def make_starfield(width=1400, height=1260, seed=1994):
    rng = random.Random(seed)
    np_rng = np.random.default_rng(seed)

    # Normalized coordinates (0..1)
    y = np.linspace(0.0, 1.0, height, dtype=np.float32)[:, None]
    x = np.linspace(0.0, 1.0, width, dtype=np.float32)[None, :]

    # Deep space base gradient (dark teal-navy -> midnight indigo)
    r = 6.0 + 10.0 * (1.0 - y) * 0.5 + 8.0 * x * 0.4
    g = 15.0 + 14.0 * (1.0 - y) * 0.4 + 4.0 * (1.0 - x) * 0.5
    b = 27.0 + 18.0 * y * 0.4 + 6.0 * (1.0 - x) * 0.3

    # Helper for soft diagonal nebula band with gentle organic wave
    def band(x0, y0, angle_deg, sigma, wave_amp, wave_freq, phase):
        ang = math.radians(angle_deg)
        ca, sa = math.cos(ang), math.sin(ang)
        u = (x - x0) * ca + (y - y0) * sa
        v = -(x - x0) * sa + (y - y0) * ca
        w = v + wave_amp * np.sin(u * wave_freq + phase) + (wave_amp * 0.45) * np.cos(u * wave_freq * 2.1 - phase)
        return np.exp(-0.5 * (w / sigma) ** 2)

    # 1. Broad diagonal teal nebula sweeping across left-to-bottom-center
    b_teal_l = band(0.22, 0.55, 58, 0.17, 0.035, 5.0, 0.7) * (0.65 + 0.35 * np.sin(x * 6.0 + y * 4.0))
    r += b_teal_l * 10.0
    g += b_teal_l * 64.0
    b += b_teal_l * 76.0

    # 2. Secondary cyan-teal ribbon on far right sweeping diagonally down
    b_teal_r = band(0.86, 0.42, 62, 0.11, 0.028, 6.2, 1.9)
    r += b_teal_r * 18.0
    g += b_teal_r * 68.0
    b += b_teal_r * 80.0

    # 3. Milky dusty-silver/slate band right-of-center (matching Orbitals start screen)
    b_milky = band(0.68, 0.34, 65, 0.125, 0.030, 4.5, 2.3)
    # Taper softly toward bottom-left so top-right stays brighter like the start screen
    milky_falloff = np.clip(1.05 - 0.55 * y + 0.20 * x, 0.25, 1.0)
    b_milky *= milky_falloff
    r += b_milky * 86.0
    g += b_milky * 94.0
    b += b_milky * 96.0

    # 4. Bright core wisp inside the teal left band
    b_core = band(0.18, 0.62, 57, 0.065, 0.025, 7.0, 0.3)
    r += b_core * 12.0
    g += b_core * 38.0
    b += b_core * 44.0

    # 5. Subtle radial dark vignette around edges for menu readability
    vx = (x - 0.52) / 0.68
    vy = (y - 0.46) / 0.70
    vig = np.clip(1.0 - 0.48 * (vx * vx + vy * vy), 0.38, 1.0)
    r *= vig
    g *= vig
    b *= vig

    # Combine base nebula
    img_arr = np.stack([np.clip(r, 0, 255), np.clip(g, 0, 255), np.clip(b, 0, 255)], axis=-1).astype(np.float32)
    base = Image.fromarray(img_arr.astype(np.uint8), mode='RGB')

    # Soft bokeh star layer (drawn on overlay and gently blurred)
    bokeh = Image.new('RGB', (width, height), (0, 0, 0))
    bd = ImageDraw.Draw(bokeh)
    for _ in range(130):
        sx = rng.randint(0, width - 1)
        sy = rng.randint(0, height - 1)
        rad = rng.choice([2, 2, 3, 3, 4, 5, 6, 8])
        col = rng.choice([
            (255, 240, 210),
            (220, 240, 255),
            (255, 224, 178),
            (180, 228, 245),
        ])
        scale = rng.uniform(0.28, 0.75)
        c = tuple(int(v * scale) for v in col)
        bd.ellipse((sx - rad, sy - rad, sx + rad, sy + rad), fill=c)
    bokeh = bokeh.filter(ImageFilter.GaussianBlur(radius=2.2))

    # Crisp pinpoint star layer
    stars = Image.new('RGB', (width, height), (0, 0, 0))
    sd = ImageDraw.Draw(stars)
    for _ in range(360):
        sx = rng.randint(0, width - 1)
        sy = rng.randint(0, height - 1)
        rad = rng.choices([1, 2, 3], weights=[72, 22, 6])[0]
        col = rng.choice([
            (255, 248, 232),
            (215, 238, 255),
            (255, 230, 190),
            (242, 245, 255),
        ])
        scale = rng.uniform(0.45, 1.0)
        c = tuple(int(v * scale) for v in col)
        sd.ellipse((sx - rad, sy - rad, sx + rad, sy + rad), fill=c)

    # Subtle 4-point warm gold/cream sparkles (echoing the anime start screen)
    sparkle = Image.new('RGB', (width, height), (0, 0, 0))
    sp = ImageDraw.Draw(sparkle)
    sparkle_pts = [
        (int(width * 0.14), int(height * 0.31), 16, (255, 232, 198)),
        (int(width * 0.87), int(height * 0.24), 19, (255, 238, 210)),
        (int(width * 0.91), int(height * 0.72), 14, (215, 240, 255)),
        (int(width * 0.10), int(height * 0.76), 13, (255, 228, 185)),
        (int(width * 0.56), int(height * 0.28), 11, (255, 242, 220)),
    ]
    for cx, cy, arm, col in sparkle_pts:
        w_core = max(2, arm // 5)
        pts = [
            (cx, cy - arm), (cx + w_core, cy - w_core),
            (cx + arm, cy), (cx + w_core, cy + w_core),
            (cx, cy + arm), (cx - w_core, cy + w_core),
            (cx - arm, cy), (cx - w_core, cy - w_core),
        ]
        sp.polygon(pts, fill=col)
    sparkle_glow = sparkle.filter(ImageFilter.GaussianBlur(radius=3.5))

    # Additive composite all star layers
    final = (
        np.array(base, dtype=np.float32)
        + np.array(bokeh, dtype=np.float32) * 0.85
        + np.array(stars, dtype=np.float32) * 0.92
        + np.array(sparkle_glow, dtype=np.float32) * 0.75
        + np.array(sparkle, dtype=np.float32) * 0.90
    )

    # Gentle retro anime film grain
    grain = np_rng.normal(0.0, 2.8, size=(height, width, 1)).astype(np.float32)
    final = np.clip(final + grain, 0, 255).astype(np.uint8)
    return Image.fromarray(final, mode='RGB')


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    changa_vf = FONTS_DIR / 'Changa-VF.ttf'
    for weight, fname in ((600, 'Changa-SemiBold.ttf'), (800, 'Changa-ExtraBold.ttf')):
        data = FF.static(changa_vf, weight)
        (OUT_DIR / fname).write_bytes(data)
        print(f'Wrote {OUT_DIR / fname} ({len(data):,} B)')

    bg = make_starfield()
    bg_path = OUT_DIR / 'bg_starfield.jpg'
    bg.save(bg_path, 'JPEG', quality=92, optimize=True)
    print(f'Wrote {bg_path} ({bg.size}, {bg_path.stat().st_size:,} B)')


if __name__ == '__main__':
    main()
