"""Wind idle effect for the frost squirrel: wind streams that flow around the animal.

Look
----
Each stream is a soft, painted ribbon (white core, ice-blue shading, brushed flow lines,
a tail that frays into wisps) that is born near the animal, slides along a spiral path
around it while it swells, curls its leading tip into a swirl - the motif of the
animal's own tail and wind ribbons - and thins away.  Frost glints drift up between them.

How it moves
------------
The streams really travel: every vertex slides along the path, so the painted texture
flows with it.  That per-vertex motion is baked into morph targets - `PHASES` snapshots
of one life cycle - and the clip cross-fades from one snapshot to the next.  It plays in
any glTF viewer or engine with blend shape support; no shaders, particles or glow.

All geometry is in glTF space (metres, Y up).
"""
from __future__ import annotations

import os

import numpy as np

CENTRE = np.array([-0.02, 0.0, -0.03])      # vertical axis of the swirl
FACE_ANGLE = 130.0                          # where the animal looks (deg around the axis)
FACE_BAND = (0.26, 0.62)                    # heights a stream leaves free in front of the face
RADIUS_X, RADIUS_Z = 0.60, 0.49            # the animal is longer than wide: streams follow an ellipse
PHASES = 24                                 # snapshots of one life cycle (= morph targets + base)
CYCLES_PER_CLIP = 2                         # life cycles in the 6 s clip
BODY_SEGMENTS = 22                          # along the part of a stream that follows its path
CURL_SEGMENTS = 20                          # along the swirl at its leading tip (equal angles)
SEGMENTS = BODY_SEGMENTS + CURL_SEGMENTS    # one banked ribbon per stream, 2 triangles per segment
CURL_RADIUS = 0.115                         # starting radius of the swirl (m); it winds in to a fifth of that
CURL_SHRINK = 0.80
MORPH_PREFIX = "fx_wind_"

# a0 / sweep: start angle and angular length of the path (deg); r0 -> r1: radius factor; y0 -> y1: height;
# tilt / heading: inclination of the path; length: stream length as a fraction of the path; width: widest point (m);
# curl: turns of the tip swirl (sign = towards the upper / lower edge); bank: lean of the ribbon out of the swirl
# wall (deg) so it shows its face from the side and from above; offset: phase offset in the life cycle
STREAMS = [
    dict(a0=200.0, sweep=330.0, r0=1.04, r1=0.92, y0=0.05, y1=0.17, tilt=0.0, heading=0.0, length=0.46, width=0.200, curl=1.25, bank=38.0, offset=0.00),
    dict(a0=20.0, sweep=340.0, r0=0.98, r1=0.84, y0=0.14, y1=0.46, tilt=8.0, heading=60.0, length=0.44, width=0.185, curl=-1.15, bank=30.0, offset=0.13),
    dict(a0=130.0, sweep=320.0, r0=0.90, r1=0.74, y0=0.34, y1=0.66, tilt=-10.0, heading=200.0, length=0.44, width=0.175, curl=1.30, bank=-34.0, offset=0.26),
    dict(a0=290.0, sweep=300.0, r0=0.80, r1=0.62, y0=0.50, y1=0.78, tilt=7.0, heading=310.0, length=0.46, width=0.150, curl=-1.10, bank=36.0, offset=0.38),
    dict(a0=80.0, sweep=330.0, r0=1.08, r1=0.96, y0=0.30, y1=0.12, tilt=-13.0, heading=140.0, length=0.42, width=0.170, curl=1.20, bank=-32.0, offset=0.51),
    dict(a0=250.0, sweep=310.0, r0=0.86, r1=0.94, y0=0.60, y1=0.36, tilt=12.0, heading=20.0, length=0.42, width=0.160, curl=-1.20, bank=34.0, offset=0.63),
    dict(a0=340.0, sweep=320.0, r0=1.00, r1=0.80, y0=0.08, y1=0.40, tilt=-5.0, heading=260.0, length=0.44, width=0.180, curl=1.15, bank=28.0, offset=0.76),
    dict(a0=160.0, sweep=300.0, r0=0.72, r1=0.58, y0=0.64, y1=0.84, tilt=5.0, heading=100.0, length=0.48, width=0.135, curl=-1.05, bank=-36.0, offset=0.88),
]
GLINTS = 16
TRIANGLES = len(STREAMS) * SEGMENTS * 2 + GLINTS * 4


def sstep(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def _rot(axis, deg):
    a = np.asarray(axis, float)
    a = a / np.linalg.norm(a)
    t = np.radians(deg)
    k = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + np.sin(t) * k + (1 - np.cos(t)) * k @ k


# ---- path of a stream ----------------------------------------------------------------------
def _path(spec: dict, s: np.ndarray) -> np.ndarray:
    """Point on the spiral path for s in 0..1."""
    s = np.asarray(s, float)
    ang = np.radians(spec["a0"] + spec["sweep"] * s)
    rad = spec["r0"] + (spec["r1"] - spec["r0"]) * s
    y = spec["y0"] + (spec["y1"] - spec["y0"]) * sstep(s) + 0.012 * np.sin(s * 7.0 + spec["a0"])
    # swoop under the chin or over the head instead of crossing the face
    front = np.exp(-(((np.degrees(ang) - FACE_ANGLE + 180.0) % 360.0 - 180.0) / 48.0) ** 2)
    mid = 0.5 * (FACE_BAND[0] + FACE_BAND[1])
    target = np.where(y < mid, FACE_BAND[0] - 0.05, FACE_BAND[1] + 0.05)
    inside = sstep((y - FACE_BAND[0] + 0.08) / 0.08) * sstep((FACE_BAND[1] + 0.08 - y) / 0.08)
    y = y + front * inside * (target - y)
    p = np.stack([RADIUS_X * rad * np.cos(ang), y, RADIUS_Z * rad * np.sin(ang)], -1)
    pivot = np.array([0.0, 0.5 * (spec["y0"] + spec["y1"]), 0.0])
    h = np.radians(spec["heading"])
    p = (p - pivot) @ _rot([np.cos(h), 0.0, np.sin(h)], spec["tilt"]).T + pivot
    p[..., 1] = np.maximum(p[..., 1], 0.02)                     # never below the ground
    return p + CENTRE


def _frame(spec: dict, s: np.ndarray):
    """Position, tangent, 'wall' direction (up along the swirl wall) and outward normal at s."""
    e = 1e-3
    p = _path(spec, s)
    t = _path(spec, s + e) - _path(spec, s - e)
    t /= np.linalg.norm(t, axis=-1, keepdims=True)
    out = p - CENTRE
    out[..., 1] = 0.0
    out[..., 0] /= RADIUS_X ** 2                                # gradient of the ellipse = its normal
    out[..., 2] /= RADIUS_Z ** 2
    out -= t * np.sum(out * t, -1, keepdims=True)
    out /= np.linalg.norm(out, axis=-1, keepdims=True)
    wall = np.cross(out, t)
    wall *= np.sign(wall[..., 1:2] + 1e-9)                      # always the upward one
    return p, t, wall, out


def _path_length(spec: dict) -> float:
    p = _path(spec, np.linspace(0.0, 1.0, 400))
    return float(np.linalg.norm(np.diff(p, axis=0), axis=1).sum())


# ---- one snapshot of one stream ------------------------------------------------------------
def _curl_length(turns: float) -> float:
    """Arc length of a swirl that winds `turns` times while its radius shrinks by CURL_SHRINK."""
    return abs(turns) * 2.0 * np.pi * CURL_RADIUS * CURL_SHRINK / np.log(1.0 / (1.0 - CURL_SHRINK))


def _stream_u(spec: dict) -> np.ndarray:
    """Texture coordinate along a stream (0 = tail tip, 1 = head tip), by arc length at full size."""
    body = spec["length"] * _path_length(spec)
    curl = _curl_length(spec["curl"])
    # the curl vertices sit at equal angles: arc length up to angle f * phi_end is 1 - (1 - CURL_SHRINK) ** f, scaled
    f = np.linspace(0.0, 1.0, CURL_SEGMENTS + 1)[1:]
    along = (1.0 - (1.0 - CURL_SHRINK) ** f) / CURL_SHRINK
    d = np.concatenate([np.linspace(0.0, body, BODY_SEGMENTS + 1), body + along * curl])
    return d / d[-1]


def _stream_snapshot(spec: dict, life: float):
    """Vertices of a stream at life 0..1 (dead outside the duty window)."""
    duty = 0.90
    alive = life < duty
    a = min(life / duty, 1.0)                                   # 0..1 over the visible part of the cycle
    grow = float(sstep(a / 0.18))                               # the stream pays out of its birth point
    wipe = float(sstep((a - 0.70) / 0.30))                      # at the end the tail dissolves first, the swirl last
    travel = 0.03 + 0.97 * (0.30 * a + 0.70 * sstep(a) ** 0.85) # head position along the path
    if not alive:
        grow, wipe, travel = 0.0, 1.0, 0.03

    length = _path_length(spec)
    body_len = spec["length"] * length * grow
    turns = spec["curl"] * (0.45 + 0.55 * sstep((a - 0.15) / 0.6)) * grow       # the tip winds up as it travels
    curl_len = _curl_length(turns)
    bank = np.radians(spec["bank"])

    # body: follows the path behind the head
    qb = np.linspace(0.0, 1.0, BODY_SEGMENTS + 1)
    s_raw = travel - (1.0 - qb) * body_len / length
    s = np.clip(s_raw, 0.0, 1.0)
    p, t, wall, out = _frame(spec, s)
    across = np.cos(bank) * wall + np.sin(bank) * out

    # head: leaves the path and winds into a flat swirl in the plane of the ribbon
    hp, ht, hx = p[-1], t[-1], across[-1] * np.sign(spec["curl"])
    fine = np.linspace(0.0, 1.0, 320)
    radius = CURL_RADIUS * (1.0 - CURL_SHRINK * fine)
    phi = np.concatenate([[0.0], np.cumsum(np.diff(fine) * curl_len / (0.5 * (radius[1:] + radius[:-1])))])
    direction = np.cos(phi)[:, None] * ht + np.sin(phi)[:, None] * hx
    step = 0.5 * (direction[1:] + direction[:-1]) * (curl_len / (len(fine) - 1))
    pts = hp + np.concatenate([[np.zeros(3)], np.cumsum(step, axis=0)])
    # equal angles, not equal lengths: the tight inner turns stay round
    qc = np.interp(np.linspace(0.0, phi[-1], CURL_SEGMENTS + 1)[1:], phi, fine) if phi[-1] > 1e-9 else np.linspace(0.0, 1.0, CURL_SEGMENTS + 1)[1:]
    cp = np.stack([np.interp(qc, fine, pts[:, k]) for k in range(3)], 1)
    cphi = np.interp(qc, fine, phi)
    cacross = (-np.sin(cphi)[:, None] * ht + np.cos(cphi)[:, None] * hx) * np.sign(spec["curl"])
    p = np.concatenate([p, cp])
    across = np.concatenate([across, cacross])

    # width: long fine tail, full shoulder, then a taper that always fits inside the swirl
    u = _stream_u(spec)
    split = u[BODY_SEGMENTS]
    shape = sstep(u / 0.55) ** 0.8 * (0.35 + 0.65 * sstep(u / 0.9))
    pulse = 0.86 + 0.14 * np.sin(u * 6.0 - a * 10.0)             # the stream breathes along its length
    width = spec["width"] * shape * pulse
    in_curl = np.arange(len(u)) > BODY_SEGMENTS
    local_radius = np.concatenate([np.full(BODY_SEGMENTS + 1, 1.0), CURL_RADIUS * (1.0 - CURL_SHRINK * qc)])
    lead = np.clip((u - split) / max(1.0 - split, 1e-6), 0.0, 1.0)
    # the stream narrows smoothly into its swirl, and inside it stays thinner than the gap between two turns
    cap_start = 0.62 * CURL_RADIUS
    approach = sstep((u - (split - 0.24)) / 0.24)
    width = np.where(in_curl, np.minimum(width * (1.0 - 0.55 * lead), 0.62 * local_radius),
                     np.minimum(width, cap_start + (spec["width"] - cap_start) * (1.0 - approach)))
    width[-1] = 0.0
    # still inside the birth point: no width yet, so a new stream starts as a fine point
    width[:BODY_SEGMENTS + 1] *= sstep(s_raw / 0.035)
    width = width * grow ** 0.6 * (1.0 - sstep((wipe * 1.30 - u) / 0.30)) * (1.0 - wipe ** 3)
    half = 0.5 * width[:, None] * across
    verts = np.concatenate([p - half, p + half])
    verts[:, 1] = np.maximum(verts[:, 1], 0.008)                # a swirl never dips through the ground
    return verts


def _stream_topology(base: int, spec: dict):
    n = SEGMENTS
    u = _stream_u(spec)
    uvs = np.concatenate([np.stack([u, np.zeros(n + 1)], 1), np.stack([u, np.ones(n + 1)], 1)])
    faces = []
    for i in range(n):
        a, b, c, d = base + i, base + i + 1, base + n + 1 + i, base + n + 2 + i
        faces += [(a, b, d), (a, d, c)]
    return uvs, faces


# ---- frost glints --------------------------------------------------------------------------
def _glint_setup(rng):
    out = []
    for j in range(GLINTS):
        out.append(dict(a0=rng.uniform(0, 360), r=rng.uniform(0.62, 1.02), y0=rng.uniform(0.04, 0.55),
                        rise=rng.uniform(0.18, 0.40), size=rng.uniform(0.036, 0.068), offset=(j + rng.uniform(0, 0.6)) / GLINTS,
                        spin=rng.uniform(0, 180), twinkle=rng.uniform(0, 6.28), turn=rng.uniform(40, 90)))
    return out


def _glint_snapshot(g: dict, life: float):
    duty = 0.80
    a = min(life / duty, 1.0)
    alive = life < duty
    ang = np.radians(g["a0"] + g["turn"] * a)
    centre = CENTRE + np.array([RADIUS_X * g["r"] * np.cos(ang), g["y0"] + g["rise"] * a, RADIUS_Z * g["r"] * np.sin(ang)])
    size = g["size"] * float(sstep(a / 0.2) * (1.0 - sstep((a - 0.6) / 0.4))) * (0.72 + 0.28 * np.sin(a * 21.0 + g["twinkle"]) ** 2)
    if not alive:
        size = 0.0
    spin = _rot([0.3, 1.0, 0.2], g["spin"] + 140.0 * a)
    verts = []
    for plane in range(2):
        ax = spin @ np.array([1.0, 0.0, 0.0])
        ay = spin @ (np.array([0.0, 1.0, 0.0]) if plane == 0 else np.array([0.0, 0.0, 1.0]))
        verts += [centre - ax * size - ay * size, centre + ax * size - ay * size,
                  centre + ax * size + ay * size, centre - ax * size + ay * size]
    return np.array(verts)


def build(rig: dict | None = None) -> dict:
    """Topology plus PHASES position snapshots (snapshot 0 is the base mesh)."""
    rng = np.random.default_rng(11)
    glints = _glint_setup(rng)
    uvs, faces, material = [], [], []
    count = 0
    for spec in STREAMS:
        uv, fc = _stream_topology(count, spec)
        uvs.append(uv)
        faces += fc
        material += [0] * len(fc)
        count += len(uv)
    for _ in glints:
        for plane in range(2):
            uvs.append(np.array([[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]]))
            faces += [(count, count + 1, count + 2), (count, count + 2, count + 3)]
            material += [1, 1]
            count += 4
    snapshots = []
    for k in range(PHASES):
        life = k / PHASES
        parts = [_stream_snapshot(spec, (life + spec["offset"]) % 1.0) for spec in STREAMS]
        parts += [_glint_snapshot(g, (life + g["offset"]) % 1.0) for g in glints]
        snapshots.append(np.concatenate(parts))
    return {"bones": [], "uvs": np.concatenate(uvs), "faces": np.array(faces), "material": np.array(material),
            "snapshots": np.array(snapshots)}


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
def _flow_noise(rng, h, w, rows, cols):
    """Smooth noise stretched along u: the brush hairs of a stroke."""
    from PIL import Image

    small = rng.random((rows, cols)).astype(np.float32)
    img = Image.fromarray((small * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
    return np.asarray(img, np.float32) / 255.0


def _texture(path: str, kind: str) -> str:
    from PIL import Image, ImageFilter

    rng = np.random.default_rng(5)
    if kind == "stream":
        w, h = 1024, 256
        u = ((np.arange(w) + 0.5) / w)[None, :]                 # 0 = tail tip, 1 = head tip
        v = ((np.arange(h) + 0.5) / h)[:, None]                 # 0 = lower edge, 1 = upper edge
        d = np.abs(v - 0.5) * 2.0                               # 0 centre .. 1 edge

        hairs = 0.55 * _flow_noise(rng, h, w, 48, 7) + 0.30 * _flow_noise(rng, h, w, 96, 12) + 0.15 * _flow_noise(rng, h, w, 20, 4)
        hairs = (hairs - hairs.min()) / (hairs.max() - hairs.min())

        body = 1.0 - sstep((d - 0.62) / 0.38)                   # soft feathered edges
        core = 1.0 - sstep((d - 0.22) / 0.40)                   # dense middle
        # the tail frays: towards u = 0 only the strongest hairs survive
        fray = sstep((u - 0.01) / 0.55)
        strands = sstep((hairs - (1.0 - fray) * 0.82) / 0.20)
        head = 1.0 - sstep((u - 0.975) / 0.025)                 # rounded leading tip
        alpha = body * (0.55 + 0.45 * core) * (0.72 + 0.28 * hairs) * strands * head
        alpha = np.clip(alpha * 1.75, 0.0, 1.0) ** 0.8
        # bright flow lines riding in the stroke
        lines = np.zeros((h, w), np.float32)
        # each line swells and fades along the stroke like a loaded brush hair; none of them runs into the
        # swirl at the tip (u > 0.7), where the ribbon bends too tightly for fine lines to stay smooth
        for centre, half, start, end, wav, beat in ((0.53, 0.036, 0.06, 0.74, 0.012, 3.1), (0.33, 0.017, 0.22, 0.66, 0.020, 4.7),
                                                    (0.70, 0.015, 0.12, 0.58, 0.016, 5.3), (0.44, 0.010, 0.40, 0.72, 0.010, 7.9)):
            line = centre + wav * np.sin(u * 9.0 + centre * 31.0)
            along = sstep((u - start) / 0.18) * (1.0 - sstep((u - end) / 0.12)) * (0.60 + 0.40 * np.sin(u * beat * 2.2 + centre * 17.0) ** 2)
            lines = np.maximum(lines, (1.0 - sstep(np.abs(v - line) / half)) * along)
        alpha = np.clip(np.maximum(alpha, lines * 0.97 * body ** 0.3), 0.0, 1.0)

        # colour: white where the stroke is dense, ice blue in the feathered parts, a deeper blue at the rim and
        # under the lower edge - the shading of the animal's own sculpted ribbons, and what separates the
        # stream from white fur behind it
        white = np.array([255.0, 255.0, 255.0])
        ice = np.array([168.0, 208.0, 255.0])
        deep = np.array([72.0, 132.0, 232.0])
        dense = np.clip(core * (0.62 + 0.38 * hairs) + lines, 0.0, 1.0)
        rgb = ice + (white - ice) * dense[..., None]
        under = sstep((0.5 - v) / 0.40) * (1.0 - dense) * 0.80
        rgb = rgb + (deep - rgb) * under[..., None]
        rim = sstep((d - 0.52) / 0.36) * (1.0 - lines)
        rgb = rgb + (deep - rgb) * (0.80 * rim)[..., None]
    else:
        w = h = 256
        x = (np.arange(w) + 0.5) / w * 2 - 1
        xx, yy = np.meshgrid(x, x)
        r = np.sqrt(xx ** 2 + yy ** 2)
        ray = np.maximum(np.exp(-np.abs(xx) / 0.020) * np.clip(1.0 - np.abs(yy) / 0.95, 0, 1) ** 1.6,
                         np.exp(-np.abs(yy) / 0.020) * np.clip(1.0 - np.abs(xx) / 0.95, 0, 1) ** 1.6)
        diag = np.maximum(np.exp(-np.abs(xx - yy) / 0.018), np.exp(-np.abs(xx + yy) / 0.018)) * np.clip(1.0 - r / 0.42, 0, 1) ** 1.5
        core = np.exp(-(r / 0.11) ** 2)
        halo = np.exp(-(r / 0.30) ** 2) * 0.42
        dense = np.clip(core + ray + 0.7 * diag, 0.0, 1.0)
        alpha = np.clip(dense + halo, 0.0, 1.0) * np.clip(1.08 - r, 0.0, 1.0)
        white = np.array([255.0, 255.0, 255.0])
        ice = np.array([150.0, 200.0, 255.0])
        rgb = ice + (white - ice) * dense[..., None]
    rgba = np.dstack([rgb, alpha * 255.0])
    img = Image.fromarray(np.clip(rgba, 0, 255).astype(np.uint8), "RGBA")
    img.save(path)
    return os.path.abspath(path)


FX_MATERIALS = ("frost_wind_stream", "frost_wind_glint")


def _material(name: str, image_path: str):
    """Alpha blended flat colour.  `mark_unlit` turns it into KHR_materials_unlit after the export:
    no lighting, no emission, no glow - the sprite colours are shown as painted."""
    import bpy

    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(image_path)
    tex.extension = "EXTEND"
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
    count = 0
    fx_index = set()
    for i, mat in enumerate(glb.json.get("materials", [])):
        if mat.get("name") in FX_MATERIALS:
            fx_index.add(i)
            mat.setdefault("extensions", {})["KHR_materials_unlit"] = {}
            mat.pop("emissiveFactor", None)
            mat.pop("emissiveTexture", None)
            mat["alphaMode"] = "BLEND"
            mat["doubleSided"] = True
            count += 1
    # unlit sprites need no normals / tangents (and collapsed streams would give zero-length ones)
    for mesh in glb.json.get("meshes", []):
        for prim in mesh.get("primitives", []):
            if prim.get("material") in fx_index:
                prim["attributes"].pop("NORMAL", None)
                prim["attributes"].pop("TANGENT", None)
    if count:
        used = glb.json.setdefault("extensionsUsed", [])
        if "KHR_materials_unlit" not in used:
            used.append("KHR_materials_unlit")
        write_glb(glb_path, glb)
    return count


def add_objects(fx: dict, arm_obj, bones: list, tex_dir: str):
    """Create the effect mesh with one shape key per snapshot."""
    import bpy
    from .assemble import to_bl

    mats = [_material(FX_MATERIALS[0], _texture(os.path.join(tex_dir, "frost_wind_stream.png"), "stream")),
            _material(FX_MATERIALS[1], _texture(os.path.join(tex_dir, "frost_wind_glint.png"), "glint"))]
    snaps = to_bl(fx["snapshots"])
    mesh = bpy.data.meshes.new("FrostSquirrel_wind_fx")
    mesh.from_pydata(snaps[0].tolist(), [], [tuple(int(i) for i in f) for f in fx["faces"]])
    mesh.update()
    uv = fx["uvs"]
    loop_vert = np.empty(len(mesh.loops), np.int64)
    mesh.loops.foreach_get("vertex_index", loop_vert)
    mesh.uv_layers.new(name="UVMap").data.foreach_set("uv", uv[loop_vert].astype(np.float32).ravel())
    for m in mats:
        mesh.materials.append(m)
    mesh.polygons.foreach_set("material_index", fx["material"].astype(np.int32))
    mesh.polygons.foreach_set("use_smooth", np.ones(len(mesh.polygons), bool))
    mesh.update()
    obj = bpy.data.objects.new("FrostSquirrel_wind_fx", mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.shape_key_add(name="Basis", from_mix=False)
    for k in range(1, PHASES):
        kb = obj.shape_key_add(name=f"{MORPH_PREFIX}{k:02d}", from_mix=False)
        kb.data.foreach_set("co", snaps[k].astype(np.float32).ravel())
    obj.parent = arm_obj
    return obj
