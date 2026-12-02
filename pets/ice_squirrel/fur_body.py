"""Body fur: chest ruff, fur skirt, haunch fluff and swirls, toes and ankle cuffs.

Almost everything here is *sculpted into the fused body* (``sculpt(bp, base)``,
see ``body.SCULPT_MODULES``) as soft SDF masses:

* ``ruff_c`` / ``ruff_s`` - the big fluffy bib under the chin: three tiers of fat, soft
  cone tufts of clearly different sizes standing off the ``ruff_pad`` volume
  (``RUFF_TUFTS``; centre tufts on X = 0, the rest mirrored).
* ``skirt``        - a few big soft tufts on the shoulder, flank and haunch that break
  the silhouette of the body ball and hang over its lower edge (``BODY_TUFTS``).
* ``elbow_fluff``  - a soft mass that buries the top of each foreleg in fur (``ELBOW_FLUFF``).
* ``haunch_swirl`` - a fat spiral tube half sunk into the outer face of each
  haunch (``HAUNCH_SWIRL``); a tube lock on the same path (``swirl_specs``, group
  ``haunch_swirl``) makes it crisp at LOD0.
* ``foretoes`` / ``hindtoes`` - three toe bumps per paw (``FORE_TOES``, ``HIND_TOES``).
* ``ankle_cuff``   - a fluffy fur cuff over each hind foot (``ANKLE_CUFF``).

Only a few free accent locks may remain at the lower edge of the ruff
(``RUFF_ACCENTS``, group ``ruff``; empty at the moment).

``sculpt(bp, base)`` returns the fused SDF parts, ``specs(bp, lod=0)`` the
``LockSpec`` list and ``build(bp, lod=0)`` the lock parts.
"""
from __future__ import annotations

import math

import numpy as np

from petforge import locks, sdf

from . import body, common
from .common import Part

# ---------------------------------------------------------------------------
# fused sculpt: parameters
# ---------------------------------------------------------------------------

#: Ruff tufts: fat soft cones standing off the ``ruff_pad`` volume, laid out in the
#: FRONT VIEW (creature's left half; ``x == 0`` at the root = centre tuft, not mirrored).
#: ``root`` / ``tip``: (x, z) of the two ends; the depth (y) is taken from the front
#: face of the ruff pad.  ``r``: fattest radius, ``tip_r``: tip radius (>= 3 mm),
#: ``out``: how far the tip centre stands in front of the pad, ``side``: extra outward
#: (x) swing of the tip.  Three tiers, sizes and directions deliberately uneven.
RUFF_TUFTS: list[dict] = [
    # --- tier 1: peeking out from under the chin and cheeks ----------------
    dict(name="t1_c", root=(0.000, 0.096), tip=(0.000, 0.078), r=0.0115, out=0.0064, tip_r=0.0046),
    dict(name="t1_a", root=(0.023, 0.095), tip=(0.029, 0.072), r=0.0140, out=0.0072, tip_r=0.0050),
    dict(name="t1_b", root=(0.042, 0.089), tip=(0.052, 0.072), r=0.0112, out=0.0050, tip_r=0.0044),
    # --- tier 2: the widest row ---------------------------------------------
    dict(name="t2_a", root=(0.014, 0.076), tip=(0.016, 0.053), r=0.0150, out=0.0082, tip_r=0.0050),
    dict(name="t2_b", root=(0.036, 0.072), tip=(0.043, 0.053), r=0.0120, out=0.0068, tip_r=0.0044),
    dict(name="t2_c", root=(0.047, 0.071), tip=(0.054, 0.060), r=0.0090, out=0.0028, tip_r=0.0040),
    # --- tier 3: lower edge, one big central tuft pointing down --------------
    dict(name="t3_c", root=(0.000, 0.061), tip=(0.000, 0.042), r=0.0172, out=0.0056, tip_r=0.0052),
    dict(name="t3_a", root=(0.026, 0.058), tip=(0.030, 0.045), r=0.0105, out=-0.0015, tip_r=0.0042),
]
RUFF_WIDE = 1.45            # tufts are this much wider than thick (soft flames, not sausages)
RUFF_BLEND = 0.005          # ruff <-> body
RUFF_INNER_BLEND = 0.004    # tuft <-> tuft (small: keeps the valleys between tufts)

#: Body tufts (creature's left, mirrored): big soft cones on the shoulder, flank and
#: haunch.  ``root``: guide point (projected onto the base surface), ``dir``: world
#: direction of the tuft (-Y = forward, +Z = up), ``len``: root-to-tip length,
#: ``r`` / ``tip_r``: fattest and tip radius.  Few, big and uneven on purpose.
BODY_TUFTS: list[dict] = [
    # shoulder -> flank -> elbow: a shaggy cascade down the side, in front of the haunch swirl
    dict(name="f_shoulder", root=(0.046, -0.012, 0.089), dir=(0.55, 0.60, -0.58), len=0.030, r=0.0160, tip_r=0.0040),
    dict(name="f_flank", root=(0.052, -0.018, 0.072), dir=(0.42, 0.15, -0.90), len=0.026, r=0.0140, tip_r=0.0038),
    dict(name="s_elbow", root=(0.050, -0.027, 0.053), dir=(0.34, 0.22, -0.91), len=0.019, r=0.0125, tip_r=0.0044),
    # soft flick behind the hind foot, under the swirl
    dict(name="s_rear", root=(0.059, 0.036, 0.034), dir=(0.10, 0.80, -0.59), len=0.017, r=0.0120, tip_r=0.0042),
]
BODY_WIDE = 1.40
SKIRT_BLEND = 0.005

#: Elbow fluff (left side): a soft mass behind / outside the top of the foreleg that closes
#: the dark pocket between foreleg, belly and hind foot (the legs are buried in fur).
ELBOW_FLUFF = dict(a=(0.045, -0.030, 0.049), b=(0.047, -0.031, 0.037), r0=0.0125, r1=0.0098, blend=0.006)

#: Haunch swirl: fat spiral tube, half sunk.  Seen from the creature's left it winds
#: counter-clockwise inward; ``start_deg`` is the angle of the outer end (0 = toward
#: the tail, 90 = up).
HAUNCH_SWIRL = dict(turns=1.35, start_deg=-100.0, rho_out=0.0205, rho_in=0.0055,
                    radius=0.0056, radius_in=0.0046, sink=0.12, knob=0.0046,
                    fused_scale=0.62, segments=34, ring=8)
SWIRL_BLEND = 0.0022        # small: keeps the groove between the turns open

#: toe bumps: (dx, dy, z, radius) relative to the paw centre (left paw; -Y = forward)
FORE_TOES = [(-0.0122, -0.0118, 0.0064, 0.0060), (0.0, -0.0172, 0.0068, 0.0064), (0.0122, -0.0118, 0.0064, 0.0060)]
HIND_TOES = [(-0.0124, -0.0150, 0.0066, 0.0062), (0.0, -0.0205, 0.0070, 0.0066), (0.0124, -0.0150, 0.0066, 0.0062)]
#: clefts between the toes (subtracted): capsule radius and how far they run back over the paw
TOE_CLEFT = dict(radius=0.0028, back=0.0015, z=(0.0120, 0.0140))
TOE_BLEND = 0.0030

#: ankle cuff: small fur tufts over the hind foot: (root, tip, root radius, tip radius), left side
ANKLE_CUFF = [
    ((0.045, 0.006, 0.029), (0.0425, -0.0085, 0.0168), 0.0092, 0.0054),
    ((0.055, 0.003, 0.031), (0.055, -0.019, 0.0200), 0.0108, 0.0050),
    ((0.066, 0.007, 0.029), (0.071, -0.010, 0.0165), 0.0090, 0.0044),
]
CUFF_BLEND = 0.004


class _Local(sdf.SDF):
    """Evaluate ``child`` only near its bounding box (keeps the body field fast).

    Farther than ``pad`` from the box the distance to the box is returned: a
    lower bound of the true distance that is never below ``pad``, so it cannot
    change the surface or any blend as long as ``pad`` exceeds the blend radius.
    """

    def __init__(self, child: sdf.SDF, pad: float = 0.012):
        self.child = child
        lo, hi = child.bounds()
        self.lo, self.hi, self.pad = np.asarray(lo, dtype=np.float64), np.asarray(hi, dtype=np.float64), float(pad)

    def distance(self, p):
        gap = np.maximum(np.maximum(self.lo - p, p - self.hi), 0.0)
        out = np.linalg.norm(gap, axis=1)
        near = np.max(gap, axis=1) <= self.pad
        if near.any():
            out[near] = self.child.distance(p[near])
        return out

    def bounds(self):
        return self.lo, self.hi


class _Wide(sdf.SDF):
    """``child`` stretched by ``k`` along the unit axis ``a`` through ``origin``.

    The child is evaluated in the compressed space, which never overestimates the
    distance (the map is a contraction), so blends stay well behaved.
    """

    def __init__(self, child: sdf.SDF, origin, axis, k: float):
        self.child, self.k = child, float(k)
        self.o = np.asarray(origin, dtype=np.float64)
        self.a = np.asarray(axis, dtype=np.float64) / np.linalg.norm(axis)

    def squash(self, p):
        p = np.asarray(p, dtype=np.float64)
        return p - ((1.0 - 1.0 / self.k) * ((p - self.o) @ self.a))[..., None] * self.a

    def distance(self, p):
        return self.child.distance(self.squash(p))

    def bounds(self):
        lo, hi = (np.asarray(b, dtype=np.float64) for b in self.child.bounds())
        corners = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
        real = corners + ((self.k - 1.0) * ((corners - self.o) @ self.a))[:, None] * self.a
        return real.min(axis=0), real.max(axis=0)


def _cone_tuft(root, tip, r: float, tip_r: float, *, bow=(0.0, 0.0, 0.0), flick=(0.0, 0.0, 0.0),
               wide: float = 1.0, normal=None) -> sdf.SDF:
    """Fat soft flame from ``root`` to ``tip`` (tube centres): fullest at a third of its
    length, bowed by ``bow`` in the middle, the last third swung by ``flick``.

    ``r`` is the half width, ``tip_r`` the tip radius; with ``wide`` > 1 the tuft is
    ``wide`` times wider than thick (it lies flat on the surface with ``normal``).
    """
    root, tip = np.asarray(root, dtype=np.float64), np.asarray(tip, dtype=np.float64)
    u = np.linspace(0.0, 1.0, 6)[:, None]
    ctrl = 0.5 * (root + tip) + np.asarray(bow, dtype=np.float64)
    pts = (1.0 - u) ** 2 * root + 2.0 * u * (1.0 - u) * ctrl + u ** 2 * tip
    pts = pts + common.smoothstep(u, 0.55, 1.0) ** 1.5 * np.asarray(flick, dtype=np.float64)
    tip_r = max(tip_r, 0.003)
    rad = np.interp(u[:, 0], [0.0, 0.34, 0.70, 1.0], [0.84 * r, r, 0.70 * r, tip_r * wide]) / wide
    if wide <= 1.001 or normal is None:
        return sdf.spline_tube(pts, rad, samples=10)
    side = np.cross(np.asarray(normal, dtype=np.float64), tip - root)
    shell = _Wide(sdf.sphere(1.0), root, side, wide)       # only used for its squash map
    return _Wide(sdf.spline_tube(shell.squash(pts), rad, samples=10), root, side, wide)


def _pad_front(pad, x: float, z: float, max_s: float = 0.75) -> tuple[np.ndarray, np.ndarray]:
    """Point in front of the ruff pad ellipsoid at front-view (x, z) and the pad normal there.

    Near and outside the outline of the pad the depth and normal are taken from the
    point pulled back inside the outline, so tufts can overhang the pad on all sides.
    """
    c, rad = np.asarray(pad.center, dtype=np.float64), np.asarray(pad.radii, dtype=np.float64)
    dx, dz = x - c[0], z - c[2]
    s = (dx / rad[0]) ** 2 + (dz / rad[2]) ** 2
    f = math.sqrt(max_s / s) if s > max_s else 1.0
    inner = np.array([c[0] + dx * f, 0.0, c[2] + dz * f])
    inner[1] = c[1] - rad[1] * math.sqrt(max(1.0 - min(s, max_s), 0.0))
    n = (inner - c) / rad ** 2
    return np.array([x, inner[1], z]), n / np.linalg.norm(n)


def _ruff_tuft(t: dict, pad) -> sdf.SDF:
    (x0, z0), (x1, z1) = t["root"], t["tip"]
    p0, n0 = _pad_front(pad, x0, z0)
    p1, n1 = _pad_front(pad, x1, z1)
    r = t["r"]
    root = p0 - 0.40 * (r / RUFF_WIDE) * n0
    tip = p1 + t["out"] * n1
    length = float(np.linalg.norm(tip - root))
    return _cone_tuft(root, tip, r, t.get("tip_r", 0.0035), bow=0.14 * length * n0,
                      flick=0.05 * length * (n1 + np.array([0.0, 0.0, -0.5])), wide=RUFF_WIDE, normal=n0 + n1)


def body_tuft_ends(base, t: dict):
    """Root / tip tube centres and the surface normals there of one ``BODY_TUFTS`` entry."""
    r = t["r"]
    p0 = base.project(np.asarray(t["root"], dtype=np.float64)[None], iterations=10)[0]
    n0 = base.normal(p0[None])[0]
    d = np.asarray(t["dir"], dtype=np.float64)
    tip = p0 + t["len"] * d / np.linalg.norm(d)
    n1 = base.normal(base.project(tip[None], iterations=10))[0]
    return p0 - 0.40 * (r / BODY_WIDE) * n0, tip, n0, n1


def _body_tuft(base, t: dict) -> sdf.SDF:
    root, tip, n0, n1 = body_tuft_ends(base, t)
    return _cone_tuft(root, tip, t["r"], t.get("tip_r", 0.0035), bow=0.14 * t["len"] * n0,
                      flick=0.10 * t["len"] * (n1 + np.array([0.0, 0.0, 0.35])), wide=BODY_WIDE, normal=n0 + n1)


def _group(shapes: list[sdf.SDF], k: float) -> sdf.SDF:
    return _Local(shapes[0] if len(shapes) == 1 else sdf.blend(*shapes, k=k))


def swirl_path(bp, base) -> dict[str, np.ndarray]:
    """Centre line (N, 3), radii (N,) and surface normals (N, 3) of the left haunch swirl
    tube, outer end first."""
    h = HAUNCH_SWIRL
    c = np.asarray(bp.ANCHORS["haunch_swirl_L"], dtype=np.float64)
    n = 44
    t = np.linspace(0.0, 1.0, n)
    ang = math.radians(h["start_deg"]) + 2.0 * math.pi * h["turns"] * t
    rho = h["rho_out"] + (h["rho_in"] - h["rho_out"]) * t ** 0.9
    # view from the left: right = +Y (toward the tail), up = +Z
    guide = c + np.stack([np.full(n, 0.012), rho * np.cos(ang), rho * np.sin(ang)], axis=1)
    surf = base.project(guide, iterations=10)
    nrm = base.normal(surf)
    rad = np.interp(t, [0.0, 0.10, 0.55, 1.0], [0.0036, h["radius"], h["radius"], h["radius_in"]])
    sink = np.interp(t, [0.0, 0.12, 1.0], [0.80, h["sink"], h["sink"] * 0.8])
    pts = surf - (sink * rad)[:, None] * nrm
    return {"points": pts, "radius": rad, "normals": nrm}


def sculpt(bp, base) -> list[dict]:
    """Fused body fur; called by ``body.sculpt_parts``."""
    out: list[dict] = []
    pad = next(v for v in bp.BODY_VOLUMES if v.name == "ruff_pad")

    # --- chest ruff -------------------------------------------------------
    mid = [_ruff_tuft(t, pad) for t in RUFF_TUFTS if t["root"][0] == 0.0]
    side = [_ruff_tuft(t, pad) for t in RUFF_TUFTS if t["root"][0] != 0.0]
    out.append(dict(name="ruff_c", node=_group(mid, RUFF_INNER_BLEND), group="torso", blend=RUFF_BLEND, mirror=False))
    out.append(dict(name="ruff_s", node=_group(side, RUFF_INNER_BLEND), group="torso", blend=RUFF_BLEND, mirror=True,
                    pair_blend=RUFF_INNER_BLEND))

    # --- shoulder / flank / haunch tufts ------------------------------------
    tufts = [_body_tuft(base, t) for t in BODY_TUFTS]
    out.append(dict(name="skirt", node=_group(tufts, RUFF_INNER_BLEND), group="torso", blend=SKIRT_BLEND, mirror=True))

    e = ELBOW_FLUFF
    out.append(dict(name="elbow_fluff", node=_Local(sdf.round_cone(e["a"], e["b"], e["r0"], e["r1"])), group="torso",
                    blend=e["blend"], mirror=True))

    # --- haunch swirl -------------------------------------------------------
    path = swirl_path(bp, base)
    # the fused copy is a little thinner than the tube lock of ``swirl_specs`` that covers it
    fs = HAUNCH_SWIRL["fused_scale"]
    tube = sdf.spline_tube(path["points"], fs * path["radius"], samples=64)
    knob = sdf.sphere(fs * HAUNCH_SWIRL["knob"]).at(tuple(path["points"][-1]))
    out.append(dict(name="haunch_swirl", node=_group([tube, knob], 0.002), group="torso", blend=SWIRL_BLEND,
                    mirror=True))

    # --- toes and ankle cuffs ----------------------------------------------
    for name, anchor, toes in (("foretoes", "forepaw_L", FORE_TOES), ("hindtoes", "hindpaw_L", HIND_TOES)):
        cx, cy, _cz = bp.ANCHORS[anchor]
        balls = [sdf.sphere(r).at((cx + dx, cy + dy, z)) for dx, dy, z, r in toes]
        out.append(dict(name=name, node=_group(balls, 0.0015), group="leg", blend=TOE_BLEND, mirror=True))
        clefts = []
        for (dx0, dy0, _z0, _r0), (dx1, dy1, _z1, _r1) in zip(toes[:-1], toes[1:]):
            mx, my = cx + 0.5 * (dx0 + dx1), cy + 0.5 * (dy0 + dy1)
            clefts.append(sdf.capsule((mx, my - 0.010, TOE_CLEFT["z"][0]), (mx, my + TOE_CLEFT["back"], TOE_CLEFT["z"][1]),
                                      TOE_CLEFT["radius"]))
            clefts.append(sdf.capsule((mx, my - 0.010, TOE_CLEFT["z"][0]), (mx, my - 0.010, -0.002), TOE_CLEFT["radius"]))
        out.append(dict(name=name + "_cleft", node=_group(clefts, 0.0), group="leg", blend=0.0015, mirror=True,
                        op="subtract"))
    cuff = [sdf.round_cone(a, b, r0, r1) for a, b, r0, r1 in ANKLE_CUFF]
    out.append(dict(name="ankle_cuff", node=_group(cuff, 0.003), group="leg", blend=CUFF_BLEND, mirror=True))
    return out


# ---------------------------------------------------------------------------
# locks: a few free accent tufts at the lower edge of the ruff
# ---------------------------------------------------------------------------

#: accent locks (creature's left; mirrored): control points, width, thickness share
RUFF_ACCENTS: list[dict] = []

_TUFT_PROFILE = locks.leaf_profile(root=0.72, peak=0.30, tip_power=0.9)


def ruff_specs(bp, lod: int = 0) -> list[locks.LockSpec]:
    """Free accent tufts at the lower edge of the fused ruff."""
    out: list[locks.LockSpec] = []
    if not RUFF_ACCENTS:
        return out
    sc = body.field(bp)
    for t in RUFF_ACCENTS:
        spec = common.draped_lock(
            t["name"], np.asarray(t["path"]), sc, width=t["width"], thickness=t["width"] * t.get("thick", 0.42),
            offset=0.001, free=True, width_profile=_TUFT_PROFILE, ridge=0.12, belly=0.40, edge=1.12,
            group="ruff", color_role="fur_white", bone="chest", meta={"color_back": "fur_shade"},
        )
        out.extend([spec] if t.get("center") else common.mirror_pair(spec))
    return out


def swirl_specs(bp, lod: int = 0) -> list[locks.LockSpec]:
    """Haunch swirls as fat half-sunk tube locks over the fused spiral (group ``haunch_swirl``).

    The base mesh is too coarse to carry a 45 mm spiral, so the fused copy only gives the
    soft mound (and the normal-map relief); this tube makes the spiral read at LOD0.
    """
    h = HAUNCH_SWIRL
    path = swirl_path(bp, body.base_scene(bp))
    pts, rad = path["points"], path["radius"].copy()
    seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    s = np.concatenate([[0.0], np.cumsum(seg)]) / float(seg.sum())
    rad *= 1.0 - 0.55 * common.smoothstep(s, 0.93, 1.0)      # rounded inner end
    width = 2.0 * float(rad.max())
    prof = rad / float(rad.max())

    def profile(q, _s=s, _p=prof):
        return np.interp(np.asarray(q, dtype=np.float64), _s, _p)

    bones = {b[0] for b in getattr(bp, "BONES", [])}
    spec = locks.LockSpec(
        name="haunch_swirl", group="haunch_swirl", spine=pts, spine_kind="polyline", width=width,
        thickness=0.96 * width, width_profile=profile, ridge=0.0, belly=0.5, edge=1.0,
        up=path["normals"], up_mode="track", root="cap", tip="cap", segments=h["segments"], ring=h["ring"],
        color_role="fur_white", bone="thigh.L" if "thigh.L" in bones else "spine",
        meta={"color_back": "fur_shade"},
    )
    return common.mirror_pair(spec)


def specs(bp, lod: int = 0) -> list[locks.LockSpec]:
    """All body fur lock specs."""
    return ruff_specs(bp, lod) + swirl_specs(bp, lod)


def build(bp, lod: int = 0) -> list[Part]:
    """Free body fur parts (the bulk of the body fur is fused, see :func:`sculpt`)."""
    return common.lock_parts(specs(bp, lod), lod)
