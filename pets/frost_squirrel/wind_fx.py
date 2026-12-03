"""Wind idle effect for the frost squirrel: a breeze streaming past a floating pet.

Concept
-------
The pet hovers and faces into the wind, so the wind is shown as air that flows past it:

* breeze strokes - long soft strokes of air that come in ahead of the face, part around
  the body (over the back, along the flanks, under the belly), and leave behind the tail,
  some of them rolling up into a small wake swirl,
* tip trails     - wisps that tear off the downwind tips of the tail and stream away,
  as if the fur itself were dissolving into the wind,
* snow           - flakes, ice glints and soft motes carried along the same airflow,
  tumbling as they go.

Nothing rests on a ground plane and nothing circles the pet.

How it moves
------------
Everything really travels, so the per-vertex motion is baked into morph targets -
`PHASES` snapshots of one life cycle - and the clip cross-fades from one to the next.
No shaders, particles or glow: unlit alpha-blended sprites that play in any glTF viewer.
All geometry is in glTF space (metres, Y up).
"""
from __future__ import annotations

import os

import numpy as np

WIND = np.array([0.94, 0.0, -0.34])
WIND = WIND / np.linalg.norm(WIND)          # blows from the face towards the tail
UP = np.array([0.0, 1.0, 0.0])
SIDE = np.cross(UP, WIND)                   # horizontal, across the wind
AXIS = np.array([0.0, 0.38, 0.0])           # the airflow parts around this point (middle of the body)
PART_SIDE, PART_UP = 0.47, 0.50             # how far the body pushes the air aside / up and down (m)
PHASES = 24                                 # snapshots of one life cycle (= morph targets + base)
CYCLES_PER_CLIP = 2                         # life cycles in the 6 s clip
MORPH_PREFIX = "fx_wind_"

STROKE_SEGMENTS = 22
CURL_SEGMENTS = 9                           # of those, the ones that roll into the wake swirl (strokes with a curl)
CURL_RADIUS = 0.075
CURL_SHRINK = 0.78
# side / up: where the stroke would pass the body axis if the body were not there (m; up is relative to AXIS);
# length: fraction of the path the stroke covers; width: widest point (m); bank: lean out of the flow surface (deg);
# wave: sideways meander (m); curl: turns of the wake swirl (0 = none, sign = direction); offset: phase offset
STROKES = [
    dict(side=0.10, up=0.30, length=0.46, width=0.150, bank=34.0, wave=0.030, curl=0.0, offset=0.00),
    dict(side=-0.36, up=0.22, length=0.42, width=0.125, bank=-24.0, wave=0.025, curl=1.2, offset=0.12),
    dict(side=0.30, up=-0.12, length=0.44, width=0.135, bank=20.0, wave=0.035, curl=0.0, offset=0.26),
    dict(side=-0.08, up=-0.26, length=0.46, width=0.140, bank=-36.0, wave=0.020, curl=-1.1, offset=0.37),
    dict(side=-0.26, up=0.34, length=0.43, width=0.120, bank=30.0, wave=0.030, curl=0.0, offset=0.50),
    dict(side=0.38, up=0.16, length=0.41, width=0.125, bank=-22.0, wave=0.025, curl=1.15, offset=0.62),
    dict(side=0.04, up=0.46, length=0.46, width=0.110, bank=38.0, wave=0.040, curl=0.0, offset=0.75),
    dict(side=-0.40, up=-0.16, length=0.42, width=0.130, bank=-30.0, wave=0.030, curl=0.0, offset=0.88),
]
TRAIL_SEGMENTS = 10
# downwind tips of the tail (measured on the mesh) that shed a wisp
TRAILS = [
    dict(tip=(0.331, 0.135, -0.033), length=0.42, width=0.060, rise=0.05, offset=0.05),
    dict(tip=(0.487, 0.280, 0.035), length=0.50, width=0.075, rise=0.02, offset=0.30),
    dict(tip=(0.480, 0.420, -0.020), length=0.46, width=0.068, rise=-0.03, offset=0.55),
    dict(tip=(0.497, 0.562, -0.085), length=0.52, width=0.075, rise=0.06, offset=0.78),
    dict(tip=(0.456, 0.703, -0.036), length=0.44, width=0.062, rise=0.09, offset=0.42),
]
FLAKES = 130

TRIANGLES = len(STROKES) * STROKE_SEGMENTS * 2 + len(TRAILS) * TRAIL_SEGMENTS * 2 + FLAKES * 2


def sstep(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def _rot(axis, deg):
    a = np.asarray(axis, float)
    a = a / np.linalg.norm(a)
    t = np.radians(deg)
    k = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + np.sin(t) * k + (1 - np.cos(t)) * k @ k


# ---- the airflow ---------------------------------------------------------------------------
def _flow(along, side, up):
    """World position of air that far along the wind would sit at (side, up) off the axis: the body parts it."""
    along = np.asarray(along, float)
    part = np.exp(-((along + 0.04) / 0.52) ** 2)
    rho0 = np.maximum(np.hypot(side / PART_SIDE, up / PART_UP), 0.2)
    scale = np.sqrt(rho0 ** 2 + part) / rho0
    return AXIS + WIND * along[..., None] + SIDE * (side * scale)[..., None] + UP * (up * scale)[..., None]


def _stroke_path(spec: dict, s):
    s = np.asarray(s, float)
    along = -0.82 + 1.80 * s
    side = spec["side"] + spec["wave"] * np.sin(s * 8.0 + spec["offset"] * 20.0)
    up = spec["up"] + 0.6 * spec["wave"] * np.sin(s * 6.0 + spec["offset"] * 33.0) + 0.06 * np.sign(spec["up"]) * sstep((s - 0.72) / 0.28)
    return _flow(along, side, up)


def _path_frame(path, spec, s):
    e = 1e-3
    p = path(spec, s)
    t = path(spec, s + e) - path(spec, s - e)
    t /= np.linalg.norm(t, axis=-1, keepdims=True)
    out = p - AXIS
    out -= t * np.sum(out * t, -1, keepdims=True)                # away from the body, across the flow
    out /= np.maximum(np.linalg.norm(out, axis=-1, keepdims=True), 1e-9)
    return p, t, np.cross(out, t), out


def _curl_length(turns: float) -> float:
    return abs(turns) * 2.0 * np.pi * CURL_RADIUS * CURL_SHRINK / np.log(1.0 / (1.0 - CURL_SHRINK))


def _stroke_u(spec: dict) -> np.ndarray:
    """Texture coordinate along a stroke (0 = tail tip, 1 = head tip)."""
    if not spec["curl"]:
        return np.linspace(0.0, 1.0, STROKE_SEGMENTS + 1)
    nb = STROKE_SEGMENTS - CURL_SEGMENTS
    body = spec["length"] * 1.85
    f = np.linspace(0.0, 1.0, CURL_SEGMENTS + 1)[1:]
    d = np.concatenate([np.linspace(0.0, body, nb + 1), body + (1.0 - (1.0 - CURL_SHRINK) ** f) / CURL_SHRINK * _curl_length(spec["curl"])])
    return d / d[-1]


def _stroke_snapshot(spec: dict, life: float):
    duty = 0.78
    a = min(life / duty, 1.0)
    alive = life < duty
    grow = float(sstep(a / 0.20)) if alive else 0.0
    wipe = float(sstep((a - 0.70) / 0.30)) if alive else 1.0
    travel = 0.03 + 0.97 * (0.55 * a + 0.45 * sstep(a)) if alive else 0.03
    nb = STROKE_SEGMENTS - (CURL_SEGMENTS if spec["curl"] else 0)
    qb = np.linspace(0.0, 1.0, nb + 1)
    s_raw = travel - (1.0 - qb) * spec["length"] * grow
    p, t, flat, out = _path_frame(_stroke_path, spec, np.clip(s_raw, 0.0, 1.0))
    bank = np.radians(spec["bank"])
    across = np.cos(bank) * flat + np.sin(bank) * out
    u = _stroke_u(spec)
    birth = sstep(s_raw / 0.03)
    if spec["curl"]:
        # behind the tail the head of the stroke rolls up into a wake swirl, in the plane of the ribbon
        turns = spec["curl"] * float(sstep((travel - 0.62) / 0.30)) * grow
        length = _curl_length(turns)
        hp, ht, hx = p[-1], t[-1], across[-1] * np.sign(spec["curl"])
        fine = np.linspace(0.0, 1.0, 240)
        radius = CURL_RADIUS * (1.0 - CURL_SHRINK * fine)
        phi = np.concatenate([[0.0], np.cumsum(np.diff(fine) * length / (0.5 * (radius[1:] + radius[:-1])))])
        direction = np.cos(phi)[:, None] * ht + np.sin(phi)[:, None] * hx
        pts = hp + np.concatenate([[np.zeros(3)], np.cumsum(0.5 * (direction[1:] + direction[:-1]) * (length / 239.0), axis=0)])
        qc = np.interp(np.linspace(0.0, phi[-1], CURL_SEGMENTS + 1)[1:], phi, fine) if phi[-1] > 1e-9 else np.linspace(0.0, 1.0, CURL_SEGMENTS + 1)[1:]
        cp = np.stack([np.interp(qc, fine, pts[:, k]) for k in range(3)], 1)
        cphi = np.interp(qc, fine, phi)
        p = np.concatenate([p, cp])
        across = np.concatenate([across, (-np.sin(cphi)[:, None] * ht + np.cos(cphi)[:, None] * hx) * np.sign(spec["curl"])])
        birth = np.concatenate([birth, np.ones(CURL_SEGMENTS)])
        room = np.concatenate([np.full(nb + 1, 1.0), 0.62 * CURL_RADIUS * (1.0 - CURL_SHRINK * qc)])
    else:
        room = np.full(nb + 1, 1.0)
    shape = np.sin(np.pi * u ** 0.72) ** 0.9                    # fine tail, fuller towards the head, pointed tip
    width = np.minimum(spec["width"] * shape * (0.85 + 0.15 * np.sin(u * 7.0 - a * 11.0)), room)
    width = width * birth * grow ** 0.6 * (1.0 - sstep((wipe * 1.3 - u) / 0.3)) * (1.0 - wipe ** 3)
    half = 0.5 * width[:, None] * across
    return np.concatenate([p - half, p + half])


def _trail_path(spec: dict, s):
    s = np.asarray(s, float)
    d = spec["length"] * s
    tip = np.array(spec["tip"])
    wave = 0.022 * np.sin(s * 7.0 + spec["offset"] * 40.0) * s
    return tip + WIND * d[..., None] + UP * (spec["rise"] * np.abs(s) ** 1.4 + wave)[..., None] + SIDE * (0.5 * wave + 0.03 * s * np.sin(spec["offset"] * 17.0))[..., None]


def _trail_snapshot(spec: dict, life: float):
    """A wisp that grows out of a tail tip, lets go, and thins away downwind."""
    duty = 0.70
    a = min(life / duty, 1.0)
    alive = life < duty
    n = TRAIL_SEGMENTS
    q = np.linspace(0.0, 1.0, n + 1)                            # 0 = at the tip (root), 1 = free end
    reach = float(sstep(a / 0.45)) if alive else 0.0            # the free end runs out
    letgo = float(sstep((a - 0.45) / 0.55)) if alive else 1.0   # then the root follows it and it thins
    s = np.clip(letgo * 0.75 + q * (reach - letgo * 0.75), 0.0, 1.0)
    e = 1e-3
    p = _trail_path(spec, s)
    t = _trail_path(spec, s + e) - _trail_path(spec, s - e)
    t /= np.maximum(np.linalg.norm(t, axis=-1, keepdims=True), 1e-9)
    across = np.cross(t, SIDE)
    across /= np.maximum(np.linalg.norm(across, axis=-1, keepdims=True), 1e-9)
    across = np.cos(0.5) * across + np.sin(0.5) * SIDE
    width = spec["width"] * np.sin(np.pi * (0.12 + 0.88 * q) ** 0.8) * reach ** 0.5 * (1.0 - letgo) ** 0.8
    half = 0.5 * width[:, None] * across
    return np.concatenate([p - half, p + half])


def _strip_topology(base: int, u: np.ndarray):
    n = len(u) - 1
    uvs = np.concatenate([np.stack([u, np.zeros(n + 1)], 1), np.stack([u, np.ones(n + 1)], 1)])
    faces = []
    for i in range(n):
        a, b, c, d = base + i, base + i + 1, base + n + 1 + i, base + n + 2 + i
        faces += [(a, b, d), (a, d, c)]
    return uvs, faces


# ---- snow ------------------------------------------------------------------------------------
# atlas cells (2 x 2): 0 soft mote, 1 snowflake, 2 four-point glint, 3 ice chip
def _flake_setup(rng):
    out = []
    while len(out) < FLAKES:
        ang, rho = rng.uniform(0, 2 * np.pi), rng.uniform(0.12, 0.80) ** 0.8
        side, up = rho * 0.80 * np.cos(ang), rho * 0.62 * np.sin(ang)
        if AXIS[1] + up * 1.6 < -0.10:
            continue                                            # nothing far below the pet
        kind = int(rng.choice(4, p=[0.42, 0.36, 0.16, 0.06]))
        size = {0: rng.uniform(0.007, 0.015), 1: rng.uniform(0.016, 0.032), 2: rng.uniform(0.018, 0.036),
                3: rng.uniform(0.010, 0.018)}[kind]
        out.append(dict(kind=kind, size=size, side=side, up=up, start=rng.uniform(-0.80, -0.15), run=rng.uniform(0.9, 1.5),
                        swirl=rng.uniform(0.015, 0.06), swirl_f=rng.uniform(1.0, 3.0), phase=rng.uniform(0, 6.28),
                        offset=rng.uniform(0, 1), axis=rng.normal(size=3), spin0=rng.uniform(0, 360),
                        spin=rng.uniform(-420, 420), duty=rng.uniform(0.6, 0.92), sink=rng.uniform(-0.05, 0.10)))
    return out


def _flake_snapshot(f: dict, life: float):
    a = min(life / f["duty"], 1.0)
    alive = life < f["duty"]
    along = f["start"] + f["run"] * a
    w = a * 6.28 * f["swirl_f"] + f["phase"]
    centre = _flow(np.array(along), f["side"] + f["swirl"] * np.cos(w), f["up"] + f["swirl"] * np.sin(w) - f["sink"] * a)
    size = f["size"] * float(sstep(a / 0.18) * (1.0 - sstep((a - 0.68) / 0.32))) if alive else 0.0
    spin = _rot(f["axis"], f["spin0"] + f["spin"] * a)
    ax, ay = spin @ np.array([1.0, 0.0, 0.0]), spin @ np.array([0.0, 1.0, 0.0])
    return np.array([centre - ax * size - ay * size, centre + ax * size - ay * size,
                     centre + ax * size + ay * size, centre - ax * size + ay * size])


def build(rig: dict | None = None) -> dict:
    """Topology plus PHASES position snapshots of everything that drifts (snapshot 0 is the base mesh)."""
    rng = np.random.default_rng(23)
    flakes = _flake_setup(rng)
    uvs, faces, material = [], [], []
    count = 0
    for spec in STROKES:
        uv, fc = _strip_topology(count, _stroke_u(spec))
        uvs.append(uv)
        faces += fc
        material += ["wisp"] * len(fc)
        count += len(uv)
    for spec in TRAILS:
        uv, fc = _strip_topology(count, np.linspace(0.08, 1.0, TRAIL_SEGMENTS + 1))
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
        parts = [_stroke_snapshot(spec, (life + spec["offset"]) % 1.0) for spec in STROKES]
        parts += [_trail_snapshot(spec, (life + spec["offset"]) % 1.0) for spec in TRAILS]
        parts += [_flake_snapshot(f, (life + f["offset"]) % 1.0) for f in flakes]
        snapshots.append(np.concatenate(parts))
    return {"bones": [], "drift": {"uvs": np.concatenate(uvs), "faces": np.array(faces), "material": material,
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


def _tex_wisp(rng, w: int, h: int):
    u = ((np.arange(w) + 0.5) / w)[None, :].repeat(h, 0)                    # 0 = tail tip, 1 = head tip
    v = ((np.arange(h) + 0.5) / h)[:, None].repeat(w, 1)
    d = np.abs(v - 0.5) * 2.0
    hairs = _norm(0.55 * _pnoise(rng, v, u, 18, 4) + 0.30 * _pnoise(rng, v, u, 40, 8) + 0.15 * _pnoise(rng, v, u, 9, 3))
    core = np.exp(-(d / 0.26) ** 2)
    body = 1.0 - sstep((d - 0.45) / 0.55)                                   # soft feathered edges
    fray = sstep(u / 0.62)                                                  # the tail breaks up into strands
    strands = sstep((hairs - (1.0 - fray) * 0.78) / 0.24)
    tip = 1.0 - sstep((u - 0.94) / 0.06)
    lines = np.zeros((h, w))
    for centre, half, start, end, wav in ((0.50, 0.050, 0.10, 0.96, 0.020), (0.33, 0.022, 0.25, 0.80, 0.030), (0.68, 0.020, 0.18, 0.72, 0.025)):
        line = centre + wav * np.sin(u * 8.0 + centre * 29.0)
        lines = np.maximum(lines, (1.0 - sstep(np.abs(v - line) / half)) * sstep((u - start) / 0.2) * (1.0 - sstep((u - end) / 0.1)))
    alpha = body * (0.42 + 0.58 * core) * (0.70 + 0.30 * hairs) * strands
    alpha = np.clip(np.maximum(alpha * 1.5, lines * 0.95 * body ** 0.4) * tip, 0.0, 1.0)
    dense = np.clip(core * (0.6 + 0.4 * hairs) + lines, 0.0, 1.0)
    rgb = SKY + (ICE - SKY) * sstep(alpha / 0.4)[..., None]
    rgb = rgb + (WHITE - rgb) * dense[..., None]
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


FX_MATERIALS = {"wisp": "frost_wind_wisp", "snow": "frost_snow"}


def write_textures(tex_dir: str) -> dict:
    from PIL import Image

    rng = np.random.default_rng(9)
    made = {"wisp": _tex_wisp(rng, 1024, 256), "snow": _tex_snow(512)}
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
    """The drifting parts as one mesh with a shape key per snapshot."""
    from .assemble import to_bl

    paths = write_textures(tex_dir)
    mats = {k: _material(FX_MATERIALS[k], paths[k], repeat=False) for k in FX_MATERIALS}
    d = fx["drift"]
    snaps = to_bl(d["snapshots"])
    drift = _mesh_object("FrostSquirrel_wind_fx", snaps[0], d["uvs"], d["faces"], d["material"], mats)
    drift.shape_key_add(name="Basis", from_mix=False)
    for k in range(1, PHASES):
        kb = drift.shape_key_add(name=f"{MORPH_PREFIX}{k:02d}", from_mix=False)
        kb.data.foreach_set("co", snaps[k].astype(np.float32).ravel())
    drift.parent = arm_obj
    return {"drift": drift}
