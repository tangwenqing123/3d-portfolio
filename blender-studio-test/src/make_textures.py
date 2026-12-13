"""Generate a 1024 wood PBR texture set (BC sRGB / R / N / AO, data maps Non-Color).

Procedural, numpy-only (no external libs). Run:
  blender -b --factory-startup -P make_textures.py -- --out <textures_dir> --res 1024
"""
import argparse
import json
import os
import sys

import bpy
import numpy as np

MARK = "@@JSON@@"


def fft_smooth(a, sig_y, sig_x):
    n = a.shape[0]
    fy = np.fft.fftfreq(n)[:, None]
    fx = np.fft.fftfreq(n)[None, :]
    g = np.exp(-2 * (np.pi ** 2) * ((fy * sig_y) ** 2 + (fx * sig_x) ** 2))
    return np.real(np.fft.ifft2(np.fft.fft2(a) * g))


def norm01(a):
    lo, hi = a.min(), a.max()
    return (a - lo) / max(hi - lo, 1e-9)


def save_png(name, rgb, out_dir, colorspace):
    h, w = rgb.shape[:2]
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[..., :3] = np.clip(rgb, 0, 1)
    img = bpy.data.images.new(name, w, h, alpha=False, float_buffer=False)
    img.colorspace_settings.name = colorspace  # must be set before writing pixels (a change clears the buffer)
    img.pixels.foreach_set(rgba[::-1].ravel())  # Blender rows are bottom-up
    img.filepath_raw = os.path.join(out_dir, name + ".png")
    img.file_format = "PNG"
    path = img.filepath_raw
    img.save()
    bpy.data.images.remove(img)
    return path


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True)
    p.add_argument("--res", type=int, default=1024)
    args = p.parse_args(argv)
    os.makedirs(args.out, exist_ok=True)
    n = args.res
    rng = np.random.default_rng(7)

    # --- grain: fine detail across X, stretched along Y (vertical streaks) ---
    base = rng.standard_normal((n, n))
    fine = fft_smooth(base, sig_y=1.2, sig_x=28)          # horizontal striping
    broad = fft_smooth(rng.standard_normal((n, n)), sig_y=9, sig_x=60)
    knots = fft_smooth(rng.standard_normal((n, n)), sig_y=120, sig_x=120)
    grain = norm01(0.55 * norm01(fine) + 0.30 * norm01(broad) + 0.15 * norm01(knots))

    # --- 4 vertical planks: dark grooves at x = .25/.5/.75 ---
    x = np.linspace(0, 1, n)[None, :].repeat(n, axis=0)
    groove = np.minimum.reduce([np.abs(x - c) for c in (0.25, 0.5, 0.75)])
    groove = np.clip(1.0 - (groove / 0.012), 0, 1) * 0.9 + 0.1  # 1 at groove centre
    h = 1.0 - groove  # height field: grooves low

    # --- base color (sRGB-ish wood) ---
    light = np.array([0.62, 0.44, 0.28])
    dark = np.array([0.40, 0.26, 0.15])
    tint = grain[..., None]
    bc = dark[None, None] + (light - dark)[None, None] * tint
    bc = bc * (1.0 - 0.35 * groove[..., None]) + np.array([0.16, 0.10, 0.05])[None, None] * 0.35 * groove[..., None]
    # a few knots: darker rings
    ky, kx = n // 3, n // 2
    yy = np.linspace(0, 1, n)[:, None]
    r = np.sqrt((yy - 0.33) ** 2 + (x - 0.5) ** 2)
    ring = np.exp(-((r - 0.06) / 0.02) ** 2) * 0.5
    bc *= (1.0 - ring[..., None])
    save_png("T_Crate_01_BC", bc, args.out, "sRGB")

    # --- roughness: wood ~0.55, grooves rougher ---
    rough = 0.52 + 0.10 * (1.0 - grain) + 0.18 * groove
    rough_rgb = np.stack([rough, rough, rough], axis=-1)
    save_png("T_Crate_01_R", rough_rgb, args.out, "Non-Color")

    # --- normal from height (OpenGL +Y) ---
    gy, gx = np.gradient(h)
    strength = 2.2
    nx, ny, nz = -gx * strength, gy * strength, np.ones_like(h)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    nmap = np.stack([nx / ln, ny / ln, nz / ln], axis=-1) * 0.5 + 0.5
    save_png("T_Crate_01_N", nmap, args.out, "Non-Color")

    # --- AO: grooves darker, subtle noise elsewhere ---
    ao = 0.98 - 0.28 * groove - 0.04 * norm01(broad)
    ao_rgb = np.stack([ao, ao, ao], axis=-1)
    save_png("T_Crate_01_AO", ao_rgb, args.out, "Non-Color")

    print(MARK + json.dumps({
        "ok": True, "res": n, "out": args.out,
        "files": ["T_Crate_01_BC.png", "T_Crate_01_R.png", "T_Crate_01_N.png", "T_Crate_01_AO.png"],
    }))


if __name__ == "__main__":
    main()
