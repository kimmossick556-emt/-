"""Wind idle effect for the frost squirrel: a frost whirl at its feet.

Concept
-------
The animal is a small wind spirit, so the wind gathers under it instead of wrapping it:

* ground whirl - layers of drifting snow mist that turn around the feet at different
  speeds, with low tongues of blown snow standing up from the rim,
* wisps        - a few thin breaths of wind that peel off the whirl and spiral upwards,
* snow         - flakes, ice glints and soft motes that rise with the whirl and tumble.

Nothing covers the face or the body; the effect frames the animal from below.

How it moves
------------
* The ground layers are flat sprites on bones that simply turn (their painted patterns
  repeat around the circle, so a part turn per loop is seamless).
* Wisps and snow really travel.  Their per-vertex motion is baked into morph targets -
  `PHASES` snapshots of one life cycle - and the clip cross-fades from one to the next.

No shaders, particles or glow: unlit alpha-blended sprites that play in any glTF viewer.
All geometry is in glTF space (metres, Y up).
"""
from __future__ import annotations

import os

import numpy as np

CENTRE = np.array([-0.02, 0.0, -0.03])      # vertical axis of the whirl
RADIUS_X, RADIUS_Z = 0.60, 0.49            # the animal is longer than wide: wisps and snow follow an ellipse
PHASES = 24                                 # snapshots of one life cycle (= morph targets + base)
CYCLES_PER_CLIP = 2                         # life cycles in the 6 s clip
MORPH_PREFIX = "fx_wind_"

# ---- ground whirl: name, kind, radius, height, texture, pattern repeats, turn per loop (in repeats) -----------
GROUND = [
    dict(name="fx_whirl_outer", radius=0.74, y=0.012, tex="mist", repeats=3, steps=1, phase=0.0),
    dict(name="fx_whirl_mid", radius=0.58, y=0.020, tex="mist", repeats=3, steps=2, phase=47.0),
    dict(name="fx_whirl_dust", radius=0.66, y=0.028, tex="dust", repeats=2, steps=2, phase=0.0),
]
# low cones of blown snow on the rim: radius bottom -> top, height, pattern repeats, turn per loop (in repeats)
RIM = [
    dict(name="fx_rim_outer", r0=0.60, r1=0.70, height=0.13, repeats=5, steps=3, segments=30),
    dict(name="fx_rim_inner", r0=0.45, r1=0.51, height=0.19, repeats=4, steps=3, segments=26),
]

WISP_SEGMENTS = 18
# a0 / sweep: start angle and angular length (deg); r0 -> r1: radius factor; y0 -> y1: height; length: fraction of
# the path the wisp covers; width: widest point (m); bank: lean out of the whirl wall (deg); offset: phase offset
WISPS = [
    dict(a0=10.0, sweep=250.0, r0=1.10, r1=0.98, y0=0.04, y1=0.52, length=0.44, width=0.095, bank=18.0, offset=0.00),
    dict(a0=130.0, sweep=230.0, r0=1.04, r1=0.90, y0=0.05, y1=0.66, length=0.42, width=0.080, bank=-14.0, offset=0.17),
    dict(a0=250.0, sweep=260.0, r0=1.14, r1=1.02, y0=0.03, y1=0.44, length=0.46, width=0.100, bank=22.0, offset=0.34),
    dict(a0=70.0, sweep=240.0, r0=0.98, r1=0.84, y0=0.06, y1=0.74, length=0.40, width=0.075, bank=-18.0, offset=0.52),
    dict(a0=190.0, sweep=250.0, r0=1.08, r1=0.96, y0=0.04, y1=0.58, length=0.44, width=0.090, bank=16.0, offset=0.68),
    dict(a0=310.0, sweep=220.0, r0=1.02, r1=0.92, y0=0.05, y1=0.48, length=0.42, width=0.085, bank=-20.0, offset=0.85),
]
FLAKES = 120
FACE_ANGLE = 130.0                          # where the animal looks (deg around the axis)

TRIANGLES = (len(GROUND) * 12 + sum(r["segments"] * 2 for r in RIM) + len(WISPS) * WISP_SEGMENTS * 2 + FLAKES * 2)


def sstep(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def _rot(axis, deg):
    a = np.asarray(axis, float)
    a = a / np.linalg.norm(a)
    t = np.radians(deg)
    k = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + np.sin(t) * k + (1 - np.cos(t)) * k @ k


# ---- ground whirl geometry (rigid, on bones) ------------------------------------------------
def _ground_parts():
    parts = []
    for g in GROUND:
        # a 12-gon around the painted disc (less empty overdraw than a square, tighter bounds)
        n = 12
        ang = np.radians(g["phase"]) + np.arange(n) * 2.0 * np.pi / n
        reach = 1.0 / np.cos(np.pi / n)
        ring = np.stack([np.cos(ang), np.sin(ang)], 1) * reach
        verts = CENTRE + np.concatenate([[[0.0, g["y"], 0.0]],
                                         np.stack([g["radius"] * ring[:, 0], np.full(n, g["y"]), g["radius"] * ring[:, 1]], 1)])
        c, s_ = np.cos(np.radians(-g["phase"])), np.sin(np.radians(-g["phase"]))
        flat = ring @ np.array([[c, -s_], [s_, c]]).T
        uvs = np.concatenate([[[0.5, 0.5]], 0.5 + 0.5 * flat])
        faces = [(0, 1 + (i + 1) % n, 1 + i) for i in range(n)]
        parts.append(dict(bone=g["name"], material=g["tex"], verts=verts, uvs=uvs, faces=faces))
    for rim in RIM:
        n = rim["segments"]
        ang = np.linspace(0.0, 2.0 * np.pi, n + 1)
        lo = CENTRE + np.stack([rim["r0"] * np.cos(ang), np.full(n + 1, 0.004), rim["r0"] * np.sin(ang)], 1)
        hi = CENTRE + np.stack([rim["r1"] * np.cos(ang), np.full(n + 1, rim["height"]), rim["r1"] * np.sin(ang)], 1)
        u = np.linspace(0.0, rim["repeats"], n + 1)
        uvs = np.concatenate([np.stack([u, np.zeros(n + 1)], 1), np.stack([u, np.ones(n + 1)], 1)])
        faces = []
        for i in range(n):
            a, b, c, d = i, i + 1, n + 1 + i, n + 2 + i
            faces += [(a, b, d), (a, d, c)]
        parts.append(dict(bone=rim["name"], material="rim", verts=np.concatenate([lo, hi]), uvs=uvs, faces=faces))
    return parts


def turn_fraction(name: str) -> float:
    """Turns per clip of a ground bone (a whole number of pattern repeats, so the loop is seamless)."""
    for item in GROUND + RIM:
        if item["name"] == name:
            return item["steps"] / item["repeats"]
    raise KeyError(name)


# ---- wisps -----------------------------------------------------------------------------------
def _wisp_path(spec: dict, s: np.ndarray) -> np.ndarray:
    s = np.asarray(s, float)
    ang = np.radians(spec["a0"] + spec["sweep"] * s)
    rad = spec["r0"] + (spec["r1"] - spec["r0"]) * s + 0.03 * np.sin(s * 9.0 + spec["a0"])
    y = spec["y0"] + (spec["y1"] - spec["y0"]) * np.sign(s) * np.abs(s) ** 1.25 + 0.015 * np.sin(s * 11.0 + spec["a0"])
    # keep clear of the face: pass it low
    front = np.exp(-(((np.degrees(ang) - FACE_ANGLE + 180.0) % 360.0 - 180.0) / 45.0) ** 2)
    y = y - front * np.clip(y - 0.20, 0.0, None) * 0.85
    rad = rad + 0.10 * front
    return CENTRE + np.stack([RADIUS_X * rad * np.cos(ang), y, RADIUS_Z * rad * np.sin(ang)], -1)


def _wisp_frame(spec: dict, s: np.ndarray):
    e = 1e-3
    p = _wisp_path(spec, s)
    t = _wisp_path(spec, s + e) - _wisp_path(spec, s - e)
    t /= np.linalg.norm(t, axis=-1, keepdims=True)
    out = p - CENTRE
    out[..., 1] = 0.0
    out[..., 0] /= RADIUS_X ** 2
    out[..., 2] /= RADIUS_Z ** 2
    out -= t * np.sum(out * t, -1, keepdims=True)
    out /= np.linalg.norm(out, axis=-1, keepdims=True)
    wall = np.cross(out, t)
    wall *= np.sign(wall[..., 1:2] + 1e-9)
    return p, t, wall, out


def _wisp_snapshot(spec: dict, life: float):
    n = WISP_SEGMENTS
    q = np.linspace(0.0, 1.0, n + 1)                            # 0 = tail tip, 1 = head tip
    duty = 0.84
    a = min(life / duty, 1.0)
    alive = life < duty
    grow = float(sstep(a / 0.22)) if alive else 0.0
    wipe = float(sstep((a - 0.62) / 0.38)) if alive else 1.0
    travel = 0.02 + 0.98 * (0.35 * a + 0.65 * sstep(a)) if alive else 0.02
    s_raw = travel - (1.0 - q) * spec["length"] * grow
    p, t, wall, out = _wisp_frame(spec, np.clip(s_raw, 0.0, 1.0))
    bank = np.radians(spec["bank"])
    across = np.cos(bank) * wall + np.sin(bank) * out
    shape = np.sin(np.pi * q ** 0.7) ** 0.9                     # fine tail, fuller towards the head, pointed tip
    width = spec["width"] * shape * (0.85 + 0.15 * np.sin(q * 7.0 - a * 11.0))
    width *= sstep(s_raw / 0.03) * grow ** 0.6 * (1.0 - sstep((wipe * 1.3 - q) / 0.3)) * (1.0 - wipe ** 3)
    half = 0.5 * width[:, None] * across
    verts = np.concatenate([p - half, p + half])
    verts[:, 1] = np.maximum(verts[:, 1], 0.006)
    return verts


def _wisp_topology(base: int):
    n = WISP_SEGMENTS
    q = np.linspace(0.0, 1.0, n + 1)
    uvs = np.concatenate([np.stack([q, np.zeros(n + 1)], 1), np.stack([q, np.ones(n + 1)], 1)])
    faces = []
    for i in range(n):
        a, b, c, d = base + i, base + i + 1, base + n + 1 + i, base + n + 2 + i
        faces += [(a, b, d), (a, d, c)]
    return uvs, faces


# ---- snow ------------------------------------------------------------------------------------
# atlas cells (2 x 2): 0 soft mote, 1 snowflake, 2 four-point glint, 3 ice chip
def _flake_setup(rng):
    out = []
    for j in range(FLAKES):
        kind = int(rng.choice(4, p=[0.42, 0.36, 0.16, 0.06]))
        size = {0: rng.uniform(0.007, 0.015), 1: rng.uniform(0.016, 0.032), 2: rng.uniform(0.018, 0.036),
                3: rng.uniform(0.010, 0.018)}[kind]
        out.append(dict(kind=kind, size=size, a0=rng.uniform(0, 360), turn=rng.uniform(70, 170),
                        r=rng.uniform(0.84, 1.22), dr=rng.uniform(-0.10, 0.12), y0=rng.uniform(0.01, 0.34) ** 1.0,
                        rise=rng.uniform(0.16, 0.52), sway=rng.uniform(0.01, 0.04), sway_f=rng.uniform(1.5, 4.0),
                        phase=rng.uniform(0, 6.28), offset=rng.uniform(0, 1), axis=rng.normal(size=3),
                        spin0=rng.uniform(0, 360), spin=rng.uniform(-420, 420), duty=rng.uniform(0.62, 0.92)))
    return out


def _flake_snapshot(f: dict, life: float):
    a = min(life / f["duty"], 1.0)
    alive = life < f["duty"]
    ang = np.radians(f["a0"] + f["turn"] * a)
    rad = f["r"] + f["dr"] * a + f["sway"] * np.sin(a * 6.28 * f["sway_f"] + f["phase"])
    y = f["y0"] + f["rise"] * a ** 0.9 + 0.5 * f["sway"] * np.cos(a * 6.28 * f["sway_f"] * 0.7 + f["phase"])
    centre = CENTRE + np.array([RADIUS_X * rad * np.cos(ang), max(y, 0.012), RADIUS_Z * rad * np.sin(ang)])
    size = f["size"] * float(sstep(a / 0.18) * (1.0 - sstep((a - 0.68) / 0.32))) if alive else 0.0
    spin = _rot(f["axis"], f["spin0"] + f["spin"] * a)
    ax, ay = spin @ np.array([1.0, 0.0, 0.0]), spin @ np.array([0.0, 1.0, 0.0])
    return np.array([centre - ax * size - ay * size, centre + ax * size - ay * size,
                     centre + ax * size + ay * size, centre - ax * size + ay * size])


def build(rig: dict | None = None) -> dict:
    """Ground parts (rigid, on bones) and the drifting parts with PHASES position snapshots."""
    rng = np.random.default_rng(23)
    flakes = _flake_setup(rng)
    bones = [dict(name=item["name"], parent="root", head=(CENTRE + np.array([0.0, 0.0, 0.0])).tolist(),
                  tail=(CENTRE + np.array([0.0, 0.10, 0.0])).tolist(), kind="fx") for item in GROUND + RIM]
    uvs, faces, material = [], [], []
    count = 0
    for _ in WISPS:
        uv, fc = _wisp_topology(count)
        uvs.append(uv)
        faces += fc
        material += ["wisp"] * len(fc)
        count += len(uv)
    for f in flakes:
        cx, cy = f["kind"] % 2, f["kind"] // 2
        pad = 0.004
        uvs.append(np.array([[cx * 0.5 + pad, cy * 0.5 + pad], [cx * 0.5 + 0.5 - pad, cy * 0.5 + pad],
                             [cx * 0.5 + 0.5 - pad, cy * 0.5 + 0.5 - pad], [cx * 0.5 + pad, cy * 0.5 + 0.5 - pad]]))
        faces += [(count, count + 1, count + 2), (count, count + 2, count + 3)]
        material += ["snow", "snow"]
        count += 4
    snapshots = []
    for k in range(PHASES):
        life = k / PHASES
        parts = [_wisp_snapshot(spec, (life + spec["offset"]) % 1.0) for spec in WISPS]
        parts += [_flake_snapshot(f, (life + f["offset"]) % 1.0) for f in flakes]
        snapshots.append(np.concatenate(parts))
    return {"bones": bones, "ground": _ground_parts(),
            "drift": {"uvs": np.concatenate(uvs), "faces": np.array(faces), "material": material,
                      "snapshots": np.array(snapshots)}}


def phase_weights(time_fraction: float) -> np.ndarray:
    """Cross-fade weights of the PHASES snapshots at a point of the clip (0..1)."""
    c = (time_fraction * CYCLES_PER_CLIP * PHASES) % PHASES
    i = int(np.floor(c)) % PHASES
    f = c - np.floor(c)
    w = np.zeros(PHASES)
    w[i] += 1.0 - f
    w[(i + 1) % PHASES] += f
    return w


# ---- painted sprites -----------------------------------------------------------------------
def _pnoise(rng, u, v, nu: int, nv: int):
    """Smooth value noise, periodic in u (0..1), v in 0..1."""
    grid = rng.random((nv + 1, nu))
    x = (u % 1.0) * nu
    y = np.clip(v, 0.0, 1.0) * nv
    x0 = np.floor(x).astype(int) % nu
    x1 = (x0 + 1) % nu
    y0 = np.clip(np.floor(y).astype(int), 0, nv - 1)
    fx = sstep(x - np.floor(x))
    fy = sstep(y - y0)
    return (grid[y0, x0] * (1 - fx) + grid[y0, x1] * fx) * (1 - fy) + (grid[y0 + 1, x0] * (1 - fx) + grid[y0 + 1, x1] * fx) * fy


def _norm(a):
    return (a - a.min()) / max(float(a.max() - a.min()), 1e-9)


WHITE = np.array([255.0, 255.0, 255.0])
ICE = np.array([196.0, 226.0, 255.0])
SKY = np.array([150.0, 196.0, 250.0])


def _tex_ground(rng, size: int, repeats: int, dust: bool):
    x = (np.arange(size) + 0.5) / size * 2 - 1
    xx, yy = np.meshgrid(x, x)
    r = np.sqrt(xx ** 2 + yy ** 2)
    theta = np.arctan2(yy, xx)
    twist = 2.6 if not dust else 3.6
    u = ((theta + twist * np.log(r + 0.10)) / (2 * np.pi) * repeats) % 1.0      # along a spiral arm, periodic
    if not dust:
        n = _norm(0.50 * _pnoise(rng, u, r, 3, 13) + 0.30 * _pnoise(rng, u, r, 5, 27) + 0.20 * _pnoise(rng, u, r, 8, 55))
        soft = _norm(_pnoise(rng, u, r, 2, 6))
        edge = r + 0.07 * (n - 0.5) + 0.05 * (soft - 0.5)                   # feathered, uneven rim
        env = sstep((edge - 0.26) / 0.24) * (1.0 - sstep((edge - 0.74) / 0.24))
        arcs = sstep((n - 0.46) / 0.24)
        ridge = 1.0 - np.abs(2.0 * _norm(_pnoise(rng, u, r, 4, 34)) - 1.0)
        lines = sstep((ridge - 0.90) / 0.08) * sstep((soft - 0.30) / 0.3)
        alpha = env * np.clip(0.16 + 0.70 * arcs * (0.55 + 0.45 * soft) + 0.75 * lines, 0.0, 1.0)
        dense = np.clip(arcs * 0.75 + lines, 0.0, 1.0)
        rgb = SKY + (ICE - SKY) * sstep(alpha / 0.35)[..., None]
        rgb = rgb + (WHITE - rgb) * dense[..., None]
    else:
        n = _norm(0.5 * _pnoise(rng, u, r, 4, 40) + 0.5 * _pnoise(rng, u, r, 9, 90))
        env = sstep((r - 0.34) / 0.22) * (1.0 - sstep((r - 0.80) / 0.18))
        streak = sstep((n - 0.62) / 0.14)
        alpha = env * streak * 0.85
        # snow grains riding the whirl
        grains = np.zeros_like(r)
        for _ in range(420):
            a, rr = rng.uniform(0, 2 * np.pi), rng.uniform(0.36, 0.92)
            gx, gy, gs = rr * np.cos(a), rr * np.sin(a), rng.uniform(0.004, 0.011)
            grains = np.maximum(grains, np.exp(-((xx - gx) ** 2 + (yy - gy) ** 2) / gs ** 2) * rng.uniform(0.5, 1.0))
        # the grains must repeat with the pattern too: fold them by rotating copies
        if repeats > 1:
            from PIL import Image
            img = Image.fromarray((grains * 255).astype(np.uint8))
            acc = grains.copy()
            for k in range(1, repeats):
                acc = np.maximum(acc, np.asarray(img.rotate(360.0 * k / repeats, resample=Image.BICUBIC), np.float64) / 255.0)
            grains = acc
        alpha = np.clip(np.maximum(alpha, grains * (1.0 - sstep((r - 0.90) / 0.08))), 0.0, 1.0)
        rgb = ICE + (WHITE - ICE) * np.clip(streak + grains, 0, 1)[..., None]
    return rgb, alpha


def _tex_rim(rng, w: int, h: int):
    u = ((np.arange(w) + 0.5) / w)[None, :].repeat(h, 0)
    v = (1.0 - (np.arange(h) + 0.5) / h)[:, None].repeat(w, 1)             # 0 = ground, 1 = top (image rows run down)
    lean = u - 0.30 * v                                                    # tongues lean back as they rise
    height = 0.30 + 0.70 * _norm(0.6 * _pnoise(rng, lean, np.zeros_like(v), 3, 1) + 0.4 * _pnoise(rng, lean, np.zeros_like(v), 7, 1))
    hairs = _norm(0.6 * _pnoise(rng, lean, v, 14, 3) + 0.4 * _pnoise(rng, lean, v, 30, 5))
    body = sstep((height - v) / 0.42)
    alpha = body * (0.30 + 0.70 * sstep((hairs - 0.35) / 0.35)) * (1.0 - 0.35 * v) * sstep(v / 0.05) ** 0.5
    alpha = np.clip(alpha * 0.92, 0.0, 1.0)
    dense = sstep((hairs - 0.55) / 0.3) * body
    rgb = SKY + (ICE - SKY) * sstep(alpha / 0.3)[..., None]
    rgb = rgb + (WHITE - rgb) * dense[..., None]
    return rgb, alpha


def _tex_wisp(rng, w: int, h: int):
    u = ((np.arange(w) + 0.5) / w)[None, :].repeat(h, 0)                    # 0 = tail tip, 1 = head tip
    v = ((np.arange(h) + 0.5) / h)[:, None].repeat(w, 1)
    d = np.abs(v - 0.5) * 2.0
    hairs = _norm(0.6 * _pnoise(rng, v, u, 22, 5) + 0.4 * _pnoise(rng, v, u, 46, 9))
    core = np.exp(-(d / 0.22) ** 2)
    halo = np.exp(-(d / 0.55) ** 2) * (1.0 - sstep((d - 0.75) / 0.25))
    fray = sstep(u / 0.6)
    strands = sstep((hairs - (1.0 - fray) * 0.75) / 0.25)
    tip = 1.0 - sstep((u - 0.93) / 0.07)
    alpha = np.clip((1.0 * core + 0.62 * halo * (0.55 + 0.45 * hairs)) * strands * tip * 1.15, 0.0, 1.0)
    rgb = ICE + (WHITE - ICE) * np.clip(core * 1.3, 0, 1)[..., None]
    return rgb, alpha


def _tex_snow(size: int):
    half = size // 2
    x = (np.arange(half) + 0.5) / half * 2 - 1
    xx, yy = np.meshgrid(x, x)
    r = np.sqrt(xx ** 2 + yy ** 2)
    th = np.arctan2(yy, xx)
    cells = []
    # 0: soft mote
    cells.append((np.clip(np.exp(-(r / 0.30) ** 2) + 0.35 * np.exp(-(r / 0.62) ** 2), 0, 1) * np.clip(1.05 - r, 0, 1),
                  np.exp(-(r / 0.28) ** 2)))
    # 1: six-armed snowflake
    a = (th + np.pi / 6) % (np.pi / 3) - np.pi / 6                          # fold into one arm
    px, py = r * np.cos(a), np.abs(r * np.sin(a))

    def seg(x0, y0, x1, y1, wd):
        dx, dy = x1 - x0, y1 - y0
        t = np.clip(((px - x0) * dx + (py - y0) * dy) / (dx * dx + dy * dy), 0, 1)
        return 1.0 - sstep((np.sqrt((px - x0 - t * dx) ** 2 + (py - y0 - t * dy) ** 2) - wd * 0.5) / (wd * 0.6))

    c60, s60 = np.cos(np.pi / 3), np.sin(np.pi / 3)
    flake = seg(0.0, 0.0, 0.88, 0.0, 0.070)
    flake = np.maximum(flake, seg(0.34, 0.0, 0.34 + 0.24 * c60, 0.24 * s60, 0.055))
    flake = np.maximum(flake, seg(0.58, 0.0, 0.58 + 0.17 * c60, 0.17 * s60, 0.050))
    flake = np.maximum(flake, seg(0.16, 0.0, 0.16 + 0.10 * c60, 0.10 * s60, 0.045))
    flake = np.maximum(flake, 1.0 - sstep((r - 0.10) / 0.05))
    cells.append((np.clip(flake + 0.22 * np.exp(-(r / 0.55) ** 2), 0, 1), flake))
    # 2: four-point glint
    ray = np.maximum(np.exp(-np.abs(xx) / 0.022) * np.clip(1 - np.abs(yy) / 0.95, 0, 1) ** 1.7,
                     np.exp(-np.abs(yy) / 0.022) * np.clip(1 - np.abs(xx) / 0.95, 0, 1) ** 1.7)
    diag = np.maximum(np.exp(-np.abs(xx - yy) / 0.020), np.exp(-np.abs(xx + yy) / 0.020)) * np.clip(1 - r / 0.40, 0, 1) ** 1.6
    dense = np.clip(np.exp(-(r / 0.12) ** 2) + ray + 0.7 * diag, 0, 1)
    cells.append((np.clip(dense + 0.35 * np.exp(-(r / 0.30) ** 2), 0, 1) * np.clip(1.08 - r, 0, 1), dense))
    # 3: ice chip
    chip = 1.0 - sstep((np.abs(xx) * 1.9 + np.abs(yy) * 1.05 - 0.78) / 0.10)
    cells.append((chip * 0.95, chip * (0.5 + 0.5 * sstep((yy + 0.3) / 0.8))))
    alpha = np.zeros((size, size))
    dense_all = np.zeros((size, size))
    for i, (al, de) in enumerate(cells):
        cx, cy = i % 2, i // 2
        # v runs up in UV space, rows run down in the image: cell row 0 is the bottom half
        rows = slice(size - (cy + 1) * half, size - cy * half)
        alpha[rows, cx * half:(cx + 1) * half] = al
        dense_all[rows, cx * half:(cx + 1) * half] = de
    rgb = ICE + (WHITE - ICE) * np.clip(dense_all, 0, 1)[..., None]
    return rgb, alpha


FX_MATERIALS = {"mist": "frost_whirl_mist", "dust": "frost_whirl_dust", "rim": "frost_whirl_rim",
                "wisp": "frost_wind_wisp", "snow": "frost_snow"}


def write_textures(tex_dir: str) -> dict:
    from PIL import Image

    rng = np.random.default_rng(9)
    made = {"mist": _tex_ground(rng, 1024, 3, False), "dust": _tex_ground(rng, 1024, 2, True),
            "rim": _tex_rim(rng, 1024, 256), "wisp": _tex_wisp(rng, 512, 128), "snow": _tex_snow(512)}
    paths = {}
    for key, (rgb, alpha) in made.items():
        rgba = np.dstack([np.broadcast_to(rgb, alpha.shape + (3,)), alpha * 255.0])
        path = os.path.join(tex_dir, FX_MATERIALS[key] + ".png")
        Image.fromarray(np.clip(rgba, 0, 255).astype(np.uint8), "RGBA").save(path)
        paths[key] = os.path.abspath(path)
    return paths


def _material(name: str, image_path: str, repeat: bool):
    """Alpha blended flat colour.  `mark_unlit` turns it into KHR_materials_unlit after the export:
    no lighting, no emission, no glow - the sprite colours are shown as painted."""
    import bpy

    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(image_path)
    tex.extension = "REPEAT" if repeat else "EXTEND"
    tex.location = (-500, 100)
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    bsdf.inputs["Roughness"].default_value = 1.0
    bsdf.inputs["Metallic"].default_value = 0.0
    mat.blend_method = "BLEND"
    mat.use_backface_culling = False
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    return mat


def mark_unlit(glb_path: str) -> int:
    """Flag the effect materials as unlit in an exported GLB (the Blender exporter cannot be told to)."""
    from .glbio import read_glb, write_glb

    glb = read_glb(glb_path)
    names = set(FX_MATERIALS.values())
    fx_index = set()
    for i, mat in enumerate(glb.json.get("materials", [])):
        if mat.get("name") in names:
            fx_index.add(i)
            mat.setdefault("extensions", {})["KHR_materials_unlit"] = {}
            mat.pop("emissiveFactor", None)
            mat.pop("emissiveTexture", None)
            mat["alphaMode"] = "BLEND"
            mat["doubleSided"] = True
    # unlit sprites need no normals / tangents (and collapsed sprites would give zero-length ones)
    for mesh in glb.json.get("meshes", []):
        for prim in mesh.get("primitives", []):
            if prim.get("material") in fx_index:
                prim["attributes"].pop("NORMAL", None)
                prim["attributes"].pop("TANGENT", None)
    if fx_index:
        used = glb.json.setdefault("extensionsUsed", [])
        if "KHR_materials_unlit" not in used:
            used.append("KHR_materials_unlit")
        write_glb(glb_path, glb)
    return len(fx_index)


def _mesh_object(name, verts, uvs, faces, material_keys, mats):
    import bpy

    order = [k for k in FX_MATERIALS if k in set(material_keys)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(np.asarray(verts).tolist(), [], [tuple(int(i) for i in f) for f in faces])
    mesh.update()
    loop_vert = np.empty(len(mesh.loops), np.int64)
    mesh.loops.foreach_get("vertex_index", loop_vert)
    mesh.uv_layers.new(name="UVMap").data.foreach_set("uv", np.asarray(uvs)[loop_vert].astype(np.float32).ravel())
    for k in order:
        mesh.materials.append(mats[k])
    mesh.polygons.foreach_set("material_index", np.array([order.index(k) for k in material_keys], np.int32))
    mesh.polygons.foreach_set("use_smooth", np.ones(len(mesh.polygons), bool))
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def add_objects(fx: dict, arm_obj, bones: list, tex_dir: str) -> dict:
    """Ground whirl (skinned rigidly to its bones) and the drifting parts (one shape key per snapshot)."""
    from .assemble import to_bl

    paths = write_textures(tex_dir)
    mats = {k: _material(FX_MATERIALS[k], paths[k], repeat=(k == "rim")) for k in FX_MATERIALS}

    verts, uvs, faces, keys, groups = [], [], [], [], []
    for part in fx["ground"]:
        base = len(verts)
        verts += list(part["verts"])
        uvs += list(part["uvs"])
        faces += [tuple(i + base for i in f) for f in part["faces"]]
        keys += [part["material"]] * len(part["faces"])
        groups.append((part["bone"], list(range(base, base + len(part["verts"])))))
    ground = _mesh_object("FrostSquirrel_whirl_fx", to_bl(np.array(verts)), uvs, faces, keys, mats)
    for name, idx in groups:
        ground.vertex_groups.new(name=name).add(idx, 1.0, "REPLACE")
    mod = ground.modifiers.new("Armature", "ARMATURE")
    mod.object = arm_obj
    ground.parent = arm_obj

    d = fx["drift"]
    snaps = to_bl(d["snapshots"])
    drift = _mesh_object("FrostSquirrel_wind_fx", snaps[0], d["uvs"], d["faces"], d["material"], mats)
    drift.shape_key_add(name="Basis", from_mix=False)
    for k in range(1, PHASES):
        kb = drift.shape_key_add(name=f"{MORPH_PREFIX}{k:02d}", from_mix=False)
        kb.data.foreach_set("co", snaps[k].astype(np.float32).ravel())
    drift.parent = arm_obj
    return {"ground": ground, "drift": drift}
