"""Body fur: chest ruff, fur skirt, haunch fluff and swirls, toes and ankle cuffs.

Almost everything here is *sculpted into the fused body* (``sculpt(bp, base)``,
see ``body.SCULPT_MODULES``) as soft SDF masses:

* ``ruff``         - the big fluffy bib under the chin: three tiers of fat, soft
  teardrop tufts of clearly different sizes on the ``ruff_pad`` volume
  (``RUFF_TUFTS``; centre tufts on X = 0, the rest mirrored).
* ``skirt``        - shaggy tufts hanging round the lower edge of the body ball
  (``SKIRT_TUFTS``), plus shoulder / haunch fluff (``FLUFF_TUFTS``).
* ``haunch_swirl`` - a fat spiral tube half sunk into the outer face of each
  haunch (``HAUNCH_SWIRL``).
* ``foretoes`` / ``hindtoes`` - three toe bumps per paw (``FORE_TOES``, ``HIND_TOES``).
* ``ankle_cuff``   - a fluffy fur cuff over each hind foot (``ANKLE_CUFF``).

Only a few free accent locks remain at the lower edge of the ruff
(``RUFF_ACCENTS``, group ``ruff``).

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
    dict(name="t1_c", root=(0.000, 0.098), tip=(0.000, 0.079), r=0.0105, out=0.0075, tip_r=0.0042),
    dict(name="t1_a", root=(0.023, 0.097), tip=(0.029, 0.073), r=0.0135, out=0.0095, tip_r=0.0048),
    dict(name="t1_b", root=(0.042, 0.092), tip=(0.055, 0.073), r=0.0105, out=0.0070, tip_r=0.0040),
    dict(name="t1_d", root=(0.049, 0.082), tip=(0.066, 0.064), r=0.0090, out=0.0040, tip_r=0.0036),
    # --- tier 2: the widest row ---------------------------------------------
    dict(name="t2_a", root=(0.016, 0.081), tip=(0.019, 0.056), r=0.0150, out=0.0105, tip_r=0.0052),
    dict(name="t2_b", root=(0.036, 0.076), tip=(0.044, 0.057), r=0.0100, out=0.0075, tip_r=0.0040),
    dict(name="t2_c", root=(0.046, 0.068), tip=(0.060, 0.047), r=0.0120, out=0.0060, tip_r=0.0044),
    # --- tier 3: lower edge, one big central tuft pointing down --------------
    dict(name="t3_c", root=(0.000, 0.065), tip=(0.000, 0.037), r=0.0160, out=0.0100, tip_r=0.0055),
    dict(name="t3_a", root=(0.026, 0.060), tip=(0.031, 0.042), r=0.0100, out=0.0065, tip_r=0.0040),
]
RUFF_BLEND = 0.005          # ruff <-> body
RUFF_INNER_BLEND = 0.003    # tuft <-> tuft (small: keeps the valleys between tufts)

#: Fur skirt: tufts hanging round the lower edge of the body ball.  ``lam`` is the
#: azimuth round the body axis at root / tip (deg, 0 = front, 90 = left, 180 = back),
#: ``z`` the height at root / tip, ``flick`` the extra outward swing of the tip (m).
SKIRT_AXIS = (0.0, 0.010)
SKIRT_RADII = (0.068, 0.062)
SKIRT_TUFTS: list[dict] = [
    dict(name="s_elbow", lam=(36.0, 41.0), z=(0.050, 0.030), r=0.0090, flick=0.004, tip=0.0038),
    dict(name="s_front", lam=(59.0, 66.0), z=(0.040, 0.020), r=0.0112, flick=0.006, tip=0.0046),
    dict(name="s_side", lam=(84.0, 92.0), z=(0.034, 0.015), r=0.0132, flick=0.006, tip=0.0052),
    dict(name="s_mid", lam=(109.0, 118.0), z=(0.036, 0.019), r=0.0098, flick=0.005, tip=0.0040),
    dict(name="s_rear", lam=(132.0, 143.0), z=(0.035, 0.015), r=0.0124, flick=0.006, tip=0.0050),
    dict(name="s_back", lam=(156.0, 162.0), z=(0.040, 0.022), r=0.0094, flick=0.004, tip=0.0038),
]

#: Shoulder / haunch fluff: soft tufts lying on the body (explicit root / tip guide
#: points on the creature's left, projected onto the base surface).
FLUFF_TUFTS: list[dict] = [
    dict(name="f_shoulder", root=(0.047, -0.020, 0.093), tip=(0.066, 0.008, 0.078), r=0.0120, lift=0.005, tip_r=0.0048),
    dict(name="f_haunch_top", root=(0.054, 0.014, 0.078), tip=(0.064, 0.050, 0.072), r=0.0128, lift=0.005, tip_r=0.0050),
    dict(name="f_haunch_rear", root=(0.058, 0.042, 0.060), tip=(0.054, 0.068, 0.044), r=0.0112, lift=0.005, tip_r=0.0045),
]
SKIRT_BLEND = 0.004

#: Haunch swirl: fat spiral tube, half sunk.  Seen from the creature's left it winds
#: counter-clockwise inward; ``start_deg`` is the angle of the outer end (0 = toward
#: the tail, 90 = up).
HAUNCH_SWIRL = dict(turns=1.22, start_deg=-80.0, rho_out=0.0172, rho_in=0.0056,
                    radius=0.0052, radius_in=0.0046, sink=0.30, knob=0.0056)
SWIRL_BLEND = 0.004

#: toe bumps: (dx, dy, z, radius) relative to the paw centre (left paw; -Y = forward)
FORE_TOES = [(-0.0108, -0.0105, 0.0066, 0.0063), (0.0, -0.0150, 0.0070, 0.0068), (0.0108, -0.0105, 0.0066, 0.0063)]
HIND_TOES = [(-0.0110, -0.0150, 0.0068, 0.0065), (0.0, -0.0200, 0.0072, 0.0070), (0.0110, -0.0150, 0.0068, 0.0065)]
#: clefts between the toes (subtracted): capsule radius and how far they run back over the paw
TOE_CLEFT = dict(radius=0.0019, back=0.004, z=(0.012, 0.016))
TOE_BLEND = 0.0030

#: ankle cuff: small fur tufts over the hind foot: (root, tip, root radius, tip radius), left side
ANKLE_CUFF = [
    ((0.045, 0.006, 0.025), (0.042, -0.012, 0.0190), 0.0078, 0.0036),
    ((0.055, 0.004, 0.027), (0.055, -0.017, 0.0225), 0.0090, 0.0042),
    ((0.066, 0.008, 0.025), (0.070, -0.009, 0.0175), 0.0074, 0.0034),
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


_U = np.linspace(0.0, 1.0, 5)


def _tuft_radii(r: float, tip: float) -> np.ndarray:
    """Fat teardrop: fullest at 30 % of the length, soft round tip (>= 3 mm)."""
    return r * np.interp(_U, [0.0, 0.3, 0.65, 1.0], [0.78, 1.0, 0.86, max(tip, 0.003) / r])


def _tuft_offsets(r: float, lift: float) -> np.ndarray:
    """Centre-line offset from the surface: root sunk, belly proud, tip standing off."""
    return (r * np.interp(_U, [0.0, 0.3, 0.65, 1.0], [-0.50, -0.05, 0.20, 0.30])
            + lift * common.smoothstep(_U, 0.3, 1.0) ** 1.3)


def _cone_tuft(root, tip, r: float, tip_r: float, *, bow=(0.0, 0.0, 0.0), flick=(0.0, 0.0, 0.0)) -> sdf.SDF:
    """Fat soft cone from ``root`` to ``tip`` (tube centres): fullest at 30 % of its
    length, bowed by ``bow`` in the middle, the last third swung by ``flick``."""
    root, tip = np.asarray(root, dtype=np.float64), np.asarray(tip, dtype=np.float64)
    u = np.linspace(0.0, 1.0, 6)[:, None]
    ctrl = 0.5 * (root + tip) + np.asarray(bow, dtype=np.float64)
    pts = (1.0 - u) ** 2 * root + 2.0 * u * (1.0 - u) * ctrl + u ** 2 * tip
    pts = pts + common.smoothstep(u, 0.55, 1.0) ** 1.5 * np.asarray(flick, dtype=np.float64)
    tip_r = max(tip_r, 0.003)
    rad = r * np.interp(u[:, 0], [0.0, 0.30, 0.64, 1.0], [0.88, 1.0, 0.76, tip_r / r])
    return sdf.spline_tube(pts, rad, samples=10)


def _pad_front(pad, x: float, z: float) -> tuple[np.ndarray, np.ndarray]:
    """Point on the front face of the ruff pad ellipsoid at front-view (x, z) and its normal."""
    c, rad = np.asarray(pad.center, dtype=np.float64), np.asarray(pad.radii, dtype=np.float64)
    q = 1.0 - ((x - c[0]) / rad[0]) ** 2 - ((z - c[2]) / rad[2]) ** 2
    p = np.array([x, c[1] - rad[1] * math.sqrt(max(q, 0.0)), z])
    n = (p - c) / rad ** 2
    if q <= 0.0:                      # outside the outline: point sideways / down, a little forward
        n[1] = -0.35 * np.linalg.norm(n)
    return p, n / np.linalg.norm(n)


def _ruff_tuft(t: dict, pad) -> sdf.SDF:
    (x0, z0), (x1, z1) = t["root"], t["tip"]
    p0, n0 = _pad_front(pad, x0, z0)
    p1, n1 = _pad_front(pad, x1, z1)
    r = t["r"]
    root = p0 - 0.40 * r * n0
    tip = p1 + t["out"] * n1
    length = float(np.linalg.norm(tip - root))
    return _cone_tuft(root, tip, r, t.get("tip_r", 0.004), bow=0.16 * length * n0,
                      flick=0.10 * length * (n1 + np.array([0.0, -0.4, 0.5])))


def _surface_tuft(base, root, tip, r: float, *, lift: float = 0.004, tip_r: float = 0.0035,
                  flick=(0.0, 0.0, 0.0)) -> sdf.SDF:
    """Tuft lying on the base surface from the ``root`` to the ``tip`` guide point."""
    root, tip = np.asarray(root, dtype=np.float64), np.asarray(tip, dtype=np.float64)
    guide = root + _U[:, None] * (tip - root)
    surf = base.project(guide, iterations=8)
    nrm = base.normal(surf)
    rad = _tuft_radii(r, tip_r)
    ctr = surf + _tuft_offsets(r, lift)[:, None] * nrm
    ctr = ctr + (common.smoothstep(_U, 0.45, 1.0) ** 1.5)[:, None] * np.asarray(flick, dtype=np.float64)
    return sdf.spline_tube(ctr, rad, samples=10)


def _skirt_point(lam_deg: float, z: float) -> np.ndarray:
    a = math.radians(lam_deg)
    return np.array([SKIRT_RADII[0] * math.sin(a), SKIRT_AXIS[1] - SKIRT_RADII[1] * math.cos(a), z])


def _group(shapes: list[sdf.SDF], k: float) -> sdf.SDF:
    return _Local(shapes[0] if len(shapes) == 1 else sdf.blend(*shapes, k=k))


def swirl_path(bp, base) -> dict[str, np.ndarray]:
    """Centre line (N, 3) and radii (N,) of the left haunch swirl tube, outer end first."""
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
    rad = np.interp(t, [0.0, 0.10, 0.55, 1.0], [0.0034, h["radius"], h["radius"], h["radius_in"]])
    sink = np.interp(t, [0.0, 0.12, 1.0], [0.85, h["sink"], h["sink"] * 0.8])
    pts = surf - (sink * rad)[:, None] * nrm
    return {"points": pts, "radius": rad}


def sculpt(bp, base) -> list[dict]:
    """Fused body fur; called by ``body.sculpt_parts``."""
    out: list[dict] = []
    pad = next(v for v in bp.BODY_VOLUMES if v.name == "ruff_pad")

    # --- chest ruff -------------------------------------------------------
    mid = [_ruff_tuft(t, pad) for t in RUFF_TUFTS if t["root"][0] == 0.0]
    side = [_ruff_tuft(t, pad) for t in RUFF_TUFTS if t["root"][0] != 0.0]
    out.append(dict(name="ruff_c", node=_group(mid, RUFF_INNER_BLEND), group="torso", blend=RUFF_BLEND, mirror=False))
    out.append(dict(name="ruff_s", node=_group(side, RUFF_INNER_BLEND), group="torso", blend=RUFF_BLEND, mirror=True))

    # --- fur skirt and flank fluff -----------------------------------------
    tufts = []
    for t in SKIRT_TUFTS:
        root, tip = _skirt_point(t["lam"][0], t["z"][0]), _skirt_point(t["lam"][1], t["z"][1])
        a = math.radians(t["lam"][1])
        flick = t["flick"] * np.array([math.sin(a), -math.cos(a), -0.35])
        tufts.append(_surface_tuft(base, root, tip, t["r"], lift=0.003, tip_r=t.get("tip", 0.0035), flick=flick))
    for t in FLUFF_TUFTS:
        tufts.append(_surface_tuft(base, t["root"], t["tip"], t["r"], lift=t["lift"], tip_r=t.get("tip_r", 0.0035)))
    out.append(dict(name="skirt", node=_group(tufts, RUFF_INNER_BLEND), group="torso", blend=SKIRT_BLEND, mirror=True))

    # --- haunch swirl -------------------------------------------------------
    path = swirl_path(bp, base)
    tube = sdf.spline_tube(path["points"], path["radius"], samples=64)
    knob = sdf.sphere(HAUNCH_SWIRL["knob"]).at(tuple(path["points"][-1]))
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


def specs(bp, lod: int = 0) -> list[locks.LockSpec]:
    """All body fur lock specs."""
    return ruff_specs(bp, lod)


def build(bp, lod: int = 0) -> list[Part]:
    """Free body fur parts (the bulk of the body fur is fused, see :func:`sculpt`)."""
    return common.lock_parts(specs(bp, lod), lod)
