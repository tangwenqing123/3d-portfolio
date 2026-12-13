# -*- coding: utf-8 -*-
"""Storm-sky textures for the hero camera's gnomonic frame (pure numpy, no Blender needed).

make_sky() returns two arrays laid out like the reference image (768 x 512 aspect):
  sky    (h, w, 3) sRGB colours of the storm clouds / cloud sea
  streak (h, w)    distant lightning + cloud flashes (0..1); the world shader adds it as HDR
The texture is sampled in the world through a gnomonic mapping around the hero camera axis,
so it is directionally stable and the painted bolts land inside the three portholes.
"""
import numpy as np

REF_W, REF_H = 768.0, 512.0

# lightning polylines in reference pixel coords: (points, half width px, brightness)
STREAKS = [
    # far right: cloud-to-ground bolt striking the third horn
    ([(752, 46), (746, 60), (748, 70), (741, 80), (742, 90), (735, 97)], 1.1, 1.0),
    ([(747, 62), (755, 68), (760, 75)], 0.7, 0.6),
    ([(742, 82), (733, 87), (728, 93)], 0.7, 0.6),
    # thin bolt running in from the frame top down to the second horn
    ([(634, 2), (640, 22), (636, 40), (644, 58), (641, 70)], 0.8, 0.75),
    # far left, barely in frame
    ([(2, 76), (7, 86), (4, 94), (10, 104)], 0.7, 0.5),
    # through porthole A, B, C
    ([(197, 84), (192, 100), (195, 110), (187, 124), (183, 140), (179, 150)], 1.15, 0.95),
    ([(192, 101), (201, 112), (204, 122)], 0.7, 0.6),
    ([(187, 125), (177, 132), (173, 139)], 0.7, 0.55),
    ([(277, 86), (280, 99), (277, 110), (282, 121), (280, 134), (283, 144)], 0.75, 0.6),
    ([(279, 101), (286, 112), (288, 120)], 0.55, 0.45),
    ([(534, 84), (538, 99), (534, 110), (540, 123), (536, 137), (539, 146)], 1.15, 0.95),
    ([(537, 101), (546, 112), (549, 121)], 0.7, 0.6),
]
# soft cloud flashes: (x, y, radius px, strength)
FLASHES = [(746, 54, 12, 0.7), (192, 92, 10, 0.32), (281, 92, 8, 0.2), (536, 92, 10, 0.32), (6, 88, 8, 0.3)]
PORTHOLES = ((191, 129), (287, 125), (535, 130))


def _ss(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _vnoise(h, w, cells_x, rng):
    """Smoothstep-interpolated value noise with `cells_x` cells across the width."""
    cells_y = max(2, int(round(cells_x * h / w)))
    g = rng.random((cells_y + 1, cells_x + 1)).astype(np.float32)
    yy = (np.arange(h, dtype=np.float32) + 0.5) / h * cells_y
    xx = (np.arange(w, dtype=np.float32) + 0.5) / w * cells_x
    y0 = np.floor(yy).astype(np.int32)
    x0 = np.floor(xx).astype(np.int32)
    fy = _ss(yy - y0)[:, None]
    fx = _ss(xx - x0)[None, :]
    y1 = np.minimum(y0 + 1, cells_y)
    x1 = np.minimum(x0 + 1, cells_x)
    top = g[y0][:, x0] * (1.0 - fx) + g[y0][:, x1] * fx
    bot = g[y1][:, x0] * (1.0 - fx) + g[y1][:, x1] * fx
    return top * (1.0 - fy) + bot * fy


def _fbm(h, w, cells, octaves, rng, gain=0.5):
    out = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        out += amp * _vnoise(h, w, cells * (2 ** o), rng)
        tot += amp
        amp *= gain
    return out / tot


def _sample(a, x, y):
    """Bilinear lookup at float pixel coords (clamped at the border)."""
    h, w = a.shape
    x = np.clip(x, 0.0, w - 1.001)
    y = np.clip(y, 0.0, h - 1.001)
    x0 = x.astype(np.int32)
    y0 = y.astype(np.int32)
    fx = x - x0
    fy = y - y0
    x1 = np.minimum(x0 + 1, w - 1)
    y1 = np.minimum(y0 + 1, h - 1)
    return (a[y0, x0] * (1.0 - fx) + a[y0, x1] * fx) * (1.0 - fy) + (a[y1, x0] * (1.0 - fx) + a[y1, x1] * fx) * fy


def _box(a, r, axis):
    n = a.shape[axis]
    pad = [(0, 0), (0, 0)]
    pad[axis] = (r, r)
    c = np.cumsum(np.pad(a.astype(np.float64), pad, mode="edge"), axis=axis)
    zero_shape = list(c.shape)
    zero_shape[axis] = 1
    c = np.concatenate([np.zeros(zero_shape), c], axis=axis)
    hi = [slice(None), slice(None)]
    lo = [slice(None), slice(None)]
    hi[axis] = slice(2 * r + 1, 2 * r + 1 + n)
    lo[axis] = slice(0, n)
    return ((c[tuple(hi)] - c[tuple(lo)]) / (2 * r + 1)).astype(np.float32)


def _blur(a, r):
    r = int(round(r))
    if r < 1:
        return a
    for _ in range(3):
        a = _box(a, r, 0)
        a = _box(a, r, 1)
    return a


def _jag(pts, rng, iters=2, amp=1.3):
    pts = [tuple(p) for p in pts]
    for _ in range(iters):
        out = [pts[0]]
        for p, q in zip(pts, pts[1:]):
            out.append(((p[0] + q[0]) / 2.0 + rng.normal(0.0, amp), (p[1] + q[1]) / 2.0 + rng.normal(0.0, amp)))
            out.append(q)
        pts = out
    return pts


def _draw(mask, pts, half_w, bright, S):
    h, w = mask.shape
    hw = half_w * S
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        x0, y0, x1, y1 = x0 * S, y0 * S, x1 * S, y1 * S
        xmin = int(max(0.0, min(x0, x1) - hw - 2.0))
        xmax = int(min(w, max(x0, x1) + hw + 3.0))
        ymin = int(max(0.0, min(y0, y1) - hw - 2.0))
        ymax = int(min(h, max(y0, y1) + hw + 3.0))
        if xmax <= xmin or ymax <= ymin:
            continue
        ys, xs = np.mgrid[ymin:ymax, xmin:xmax].astype(np.float32)
        xs += 0.5
        ys += 0.5
        dx, dy = x1 - x0, y1 - y0
        l2 = max(dx * dx + dy * dy, 1e-6)
        t = np.clip(((xs - x0) * dx + (ys - y0) * dy) / l2, 0.0, 1.0)
        d = np.hypot(xs - (x0 + t * dx), ys - (y0 + t * dy))
        val = np.clip(hw - d + 0.5, 0.0, 1.0) * bright
        reg = mask[ymin:ymax, xmin:xmax]
        np.maximum(reg, val, out=reg)


def _turb(h, w, cells, octaves, rng):
    """Billow (turbulence) noise: sum of |signed value noise| -> puffy shapes with soft creases."""
    out = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        out += amp * np.abs(2.0 * _vnoise(h, w, cells * (2 ** o), rng) - 1.0)
        tot += amp
        amp *= 0.55
    return out / tot


def make_sky(w, h, seed=7):
    """Return (sky[h, w, 3], streak[h, w]) as float32 arrays, row 0 = top of the hero frame."""
    rng = np.random.default_rng(seed)
    S = w / REF_W
    Y, X = np.mgrid[0:h, 0:w].astype(np.float32)
    U = X / w
    V = Y / h
    wx = _fbm(h, w, 3, 4, rng) - 0.5
    wy = _fbm(h, w, 3, 4, rng) - 0.5
    # billowing cloud masses, warped; a second, slightly stretched layer breaks them into fibres
    mass = _sample(_turb(h, w, 3, 6, rng), X + wx * 0.14 * w, Y + wy * 0.14 * h)
    fib = _sample(_turb(h, w, 7, 5, rng), X * 0.72 + wx * 0.22 * w, Y + wy * 0.18 * h)
    dens = _ss((0.60 * mass + 0.40 * fib - 0.5) * 1.6 + 0.5)

    # cloud faces turned toward the light (upper left, where the storm break sits) catch it
    step = 10.0 * S
    shade = np.clip((dens - _sample(dens, X + 0.84 * step, Y + 0.54 * step)) * 9.0 + 0.5, 0.0, 1.0)
    relief = (dens - 0.5) * 2.0
    edge = (shade - 0.5) * 2.0

    def gauss(cx, cy, sx, sy):
        return np.exp(-(((U - cx) / sx) ** 2 + ((V - cy) / sy) ** 2))

    # luminance: dark storm deck on top, a blue-grey cloud sea below (seen through the portholes)
    top = 0.20 + 0.06 * _ss(V / 0.11)   # darkest at the frame top
    wv = _ss((V - 0.085) / 0.14)
    lum = top * (1.0 - wv) + 0.14 * wv
    lum += (0.22 - 0.06 * wv) * relief + (0.24 - 0.09 * wv) * edge
    # the storm break: a broad churn of lit cloud masses across the top centre of the frame
    lum += 0.17 * gauss(0.50, 0.035, 0.155, 0.105) * (0.25 + 1.0 * shade)
    lum += 0.14 * _ss((V - 0.78) / 0.22) * (gauss(0.0, 1.0, 0.22, 0.20) + gauss(1.0, 0.95, 0.20, 0.25))

    # flashes: ragged patches shaped by the lit cloud faces, plus the lightning cores
    flash = np.zeros((h, w), np.float32)
    fmask = np.zeros((h, w), np.float32)
    xr = X / S
    yr = Y / S
    for fx, fy, fr, fs in FLASHES:
        d2 = ((xr - fx) / (fr * 1.5)) ** 2 + ((yr - fy) / (fr * 0.7)) ** 2
        g = np.exp(-d2 * 2.0) * (0.5 + 0.8 * shade) * fs
        flash += g
        fmask += g if fs >= 0.8 else 0.22 * g
    core = np.zeros((h, w), np.float32)
    for pts, hw_, br in STREAKS:
        _draw(core, _jag(pts, rng), hw_, br, S)
    # thin bright core with a tight glow (wide blurs read as fat white worms at frame scale)
    streak = np.clip(core + 0.45 * _blur(core, 1.0 * S) + 0.16 * _blur(core, 3.0 * S) + 0.05 * _blur(core, 8.0 * S)
                     + 0.25 * fmask, 0.0, 1.0)

    lum = np.clip(lum + 0.42 * flash, 0.0, 1.0)
    dark = np.array([0.13, 0.13, 0.15], np.float32)
    mid = np.array([0.28, 0.295, 0.35], np.float32)
    light = np.array([0.66, 0.69, 0.78], np.float32)
    t1 = _ss(lum / 0.36)[..., None]
    t2 = _ss((lum - 0.36) / 0.36)[..., None]
    sky = dark * (1.0 - t1) + mid * t1
    sky = sky * (1.0 - t2) + light * t2
    sky = np.clip(sky + flash[..., None] * np.array([0.34, 0.34, 0.37], np.float32), 0.0, 1.0)
    return sky.astype(np.float32), streak.astype(np.float32)
