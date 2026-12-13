# -*- coding: utf-8 -*-
"""Fit a pinhole camera + ring geometry to measured image points of reference image_1.

World: ring centre at origin, +Y = back (away from camera), +Z = up, floor z=0.
Scale anchor: back door frame outer height = 2.0 m.
All image coordinates are original 768x512 pixels.
"""
import json
import math
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

W, H = 768.0, 512.0
X0, Y0 = W / 2, H / 2
DOOR_H = 2.0

# name: (image v, world (x, y-fn, z))  -- y-fn gets (Ro, Ri, Rip)
OBS = [
    ("rim_back_outer", 45, (0, "Ro", "Hw")),
    ("rim_back_inner", 65, (0, "Ri", "Hw")),
    ("door_top", 82, (0, "Ri", DOOR_H)),
    ("floor_back", 193, (0, "Ri", 0)),
    ("par_front_outer", 465, (0, "-Ro", "Hp")),
    ("par_front_inner", 443, (0, "-Rip", "Hp")),
    ("track_back", 210, (0, "cty+rt", 0)),
    ("track_front", 388, (0, "cty-rt", 0)),
]
CONIC = [("rim", 170, 8), ("parapet", 300, 6)]
SIL_HALF = 375.0


def unpack(x):
    q, Hc, th, f, Ro, Ri, Hp, tp, Hw, rt, cty = x
    d = Ro / q
    Rip = Ro - tp
    return dict(q=q, d=d, Hc=Hc, th=th, f=f, Ro=Ro, Ri=Ri, Hp=Hp, tp=tp, Hw=Hw, rt=rt, cty=cty, Rip=Rip)


def project(P, g):
    Xc = 0.0
    d, Hc, th, f = g["d"], g["Hc"], g["th"], g["f"]
    x, y, z = P
    xr, yf, zu = x - Xc, y + d, z - Hc
    Z = yf * math.cos(th) - zu * math.sin(th)      # camera pitched DOWN by th
    V = yf * math.sin(th) + zu * math.cos(th)
    return X0 + f * xr / Z, Y0 - f * V / Z


def world(fn, g):
    x, y, z = fn
    yv = {"Ro": g["Ro"], "Ri": g["Ri"], "-Ro": -g["Ro"], "-Rip": -g["Rip"],
          "cty+rt": g["cty"] + g["rt"], "cty-rt": g["cty"] - g["rt"]}[y] if isinstance(y, str) else y
    zv = {"Hw": g["Hw"], "Hp": g["Hp"]}[z] if isinstance(z, str) else z
    return (x, yv, zv)


def nadir_v(g):
    """image v of the nadir (vanishing point of vertical lines)."""
    return Y0 + g["f"] / math.tan(g["th"])


def model(x):
    g = unpack(x)
    res = []
    for name, v, fn in OBS:
        res.append((project(world(fn, g), g)[1] - v) / 2.0)
    v_rf = project((0, -g["Ro"], g["Hw"]), g)[1]
    v_pb = project((0, g["Ro"], g["Hp"]), g)[1]
    res.append(((45 + v_rf) / 2 - CONIC[0][1]) / CONIC[0][2])
    res.append(((465 + v_pb) / 2 - CONIC[1][1]) / CONIC[1][2])
    # outer silhouette of the tower cylinder at mid height (side-most points)
    zm = (g["Hp"] + g["Hw"]) / 2
    u_out = project((-g["Ro"], 0, zm), g)[0]
    u_in = project((-g["Ri"], 0, zm), g)[0]
    u_r = project((g["Ro"], 0, zm), g)[0]
    res.append(((u_r - u_out) / 2 - SIL_HALF) / 2.0)
    # left end cap of the tall wall: radial cut face at azimuth -90 deg
    res.append((u_in - u_out - 50.0) / 10.0)
    # vertical convergence: cabin door frame edges (bottom -> 147 px up)
    vn = nadir_v(g)
    for u_b, v_b, du in ((541.0, 294.0, 6.0), (622.0, 294.0, -5.0)):
        pred = (u_b - X0) * 147.0 / (vn - v_b)
        res.append((pred - du) / 6.0)
    return np.array(res)


def fit(x0=None):
    if x0 is None:
        x0 = [0.2, 6.8, math.radians(22), 1170, 4.5, 4.1, 0.4, 0.5, 2.2, 3.4, 0.2]
    lb = [0.04, 2.0, math.radians(3), 200, 2.0, 1.0, 0.1, 0.15, 1.6, 0.5, -2.0]
    ub = [0.92, 80, math.radians(75), 12000, 12.0, 11.0, 2.4, 2.0, 4.0, 8.0, 3.0]
    return least_squares(model, x0, bounds=(lb, ub), x_scale="jac")


def backproject(uv, z, g):
    u, v = uv
    a = (u - X0) / g["f"]
    b = -(v - Y0) / g["f"]
    th = g["th"]
    dirv = np.array([a, math.cos(th) + b * math.sin(th), -math.sin(th) + b * math.cos(th)])
    C = np.array([0.0, -g["d"], g["Hc"]])
    t = (z - C[2]) / dirv[2]
    P = C + t * dirv
    r = math.hypot(P[0], P[1])
    az = math.degrees(math.atan2(P[0], P[1]))  # 0 = back (+Y), +90 = right (+X), -90 = left
    return P, r, az


if __name__ == "__main__":
    best = None
    for q0 in (0.06, 0.1, 0.15, 0.22, 0.3, 0.42, 0.58):
        for f0 in (700, 1500, 3000, 6000):
            for th0 in (12, 18, 24, 30):
                x0 = [q0, 6.8, math.radians(th0), f0, 4.5, 4.1, 0.4, 0.5, 2.2, 3.4, 0.2]
                r = fit(x0)
                if best is None or r.cost < best.cost:
                    best = r
    g = unpack(best.x)
    out = {k: round(float(v), 4) for k, v in g.items()}
    out["pitch_deg"] = round(math.degrees(g["th"]), 3)
    out["lens_mm_36"] = round(g["f"] / W * 36.0, 2)
    out["rms_px"] = round(float(np.sqrt(np.mean(best.fun ** 2))), 2)
    out["residuals"] = dict(zip([o[0] for o in OBS] + ["conic_rim", "conic_par", "silhouette", "endcap_w", "lean_L", "lean_R"],
                                [round(float(v), 2) for v in best.fun]))
    print(json.dumps(out, indent=1))
    print("--- back-projections (name: image uv, plane z) -> x, y, r, az")
    items = [
        ("console_foot_L", (92, 373), 0.0), ("console_foot_R", (225, 360), 0.0),
        ("console_top", (150, 230), None),
        ("accum_base_L", (67, 262), 0.0), ("accum_base_R", (165, 262), 0.0), ("accum_base_C", (116, 262), 0.0),
        ("windsock_base", (477, 270), 0.0),
        ("anemometer_base", (270, 426), 0.0),
        ("insulator_pad", (682, 374), 0.0),
        ("clock_base", (345, 205), 0.0),
        ("cabin_podium_front", (612, 320), 0.0),
        ("cabin_door_L", (541, 295), 0.3), ("cabin_door_R", (622, 295), 0.3),
        ("cabin_body_L", (537, 250), 0.3), ("cabin_body_R", (684, 250), 0.3),
        ("door_L", (386, 196), 0.0), ("door_R", (452, 196), 0.0),
        ("parapet_L_start_in", (60, 300), 0.4), ("parapet_R_start_in", (735, 305), 0.4),
        ("lantern_L", (364, 94), None), ("porthole_B", (287, 125), None), ("porthole_C", (535, 131), None),
        ("thermo", (473, 130), None),
    ]
    res = {}
    for name, uv, z in items:
        if z is None:
            # ray -> intersection with cylinder of radius Ri (inner wall)
            a = (uv[0] - X0) / g["f"]; b = -(uv[1] - Y0) / g["f"]; th = g["th"]
            dirv = np.array([a, math.cos(th) + b * math.sin(th), -math.sin(th) + b * math.cos(th)])
            C = np.array([0.0, -g["d"], g["Hc"]])
            A = dirv[0] ** 2 + dirv[1] ** 2; B = 2 * (C[0] * dirv[0] + C[1] * dirv[1]); Cc = C[0] ** 2 + C[1] ** 2 - g["Ri"] ** 2
            disc = B * B - 4 * A * Cc
            t = (-B + math.sqrt(disc)) / (2 * A)
            P = C + t * dirv
            res[name] = [round(float(P[0]), 3), round(float(P[1]), 3), round(float(P[2]), 3),
                         round(math.degrees(math.atan2(P[0], P[1])), 1)]
            print(f"{name:22s} on wall: x={P[0]:6.2f} y={P[1]:6.2f} z={P[2]:5.2f} az={res[name][3]:7.1f}")
            continue
        P, r, az = backproject(uv, z, g)
        res[name] = [round(float(P[0]), 3), round(float(P[1]), 3), round(float(r), 3), round(float(az), 1)]
        print(f"{name:22s} x={P[0]:6.2f} y={P[1]:6.2f} r={r:5.2f} az={az:7.1f}  (plane z={z})")
    out["backproject"] = res
    Path("work/cam_fit.json").write_text(json.dumps(out, indent=1))
