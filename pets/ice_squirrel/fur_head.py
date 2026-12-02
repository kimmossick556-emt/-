"""Head fur: fused cheek / brow fluff and the free-standing ear and crest feathers.

Form language: soft masses are sculpted INTO the fused body (:func:`sculpt`,
called by ``body``), free-standing feathers are chunky rounded locks whose
roots sit deep inside that fluff.

Fused (SDF parts, modelled on the creature's left and mirrored):

* ``cheek_fluff_*``  three overlapping soft pointed tufts per side fanning out of
  one cheek mass, the largest in the middle; they continue the wide curve of the
  lower face outline and end in upturned tips (face span with fluff about 0.19).
* ``brow_fluff``     low swell from the bridge of the nose up and out to the temple
  (the white "M" beside the forehead blaze, a soft lid over the eye).
* ``temple_fluff``   swell in front of the ear base that the temple tufts grow from.
* ``ear_mound``      fluffy socket at the upper-side corner of the head for the ear.
* ``crest_mound``    soft ridge on top of the forehead for the crest flames.

Locks (``specs``), all with thickness of roughly 35-50 % of the width, a low
ridge, a generous belly and soft edges:

* ``ear``       per side one big cupped leaf blade (``ear_main``, blue front that
  carries the rune) with two white rim rolls, a wing-like fan of four feather
  clumps behind / outside it (``ear_fan_1`` .. ``ear_fan_4``, 39 to 111 degrees
  from vertical, swept back) and one thin sickle whose tip is the highest point.
* ``ear_tuft``  white fluffy tufts at the inner base of the blade and the
  feathery cluster on the temple.
* ``crest``     three flame tufts between the ears (centre tallest and deepest
  blue) plus two short ones behind for the side view.

``sculpt(bp, base)`` returns the SDF parts, ``specs(bp, lod=0)`` the
``LockSpec`` list, ``build(bp, lod=0)`` the lock parts.
"""
from __future__ import annotations

import math

import numpy as np

from petforge import locks, sdf

from . import body, common
from .common import Part

# ---------------------------------------------------------------------------
# fused fluff (SDF), creature's left side
# ---------------------------------------------------------------------------

#: cheek fluff: three overlapping soft pointed tufts fanning out of one cheek mass.
#: ``root``: start of the tuft axis inside the cheek, ``rise``: degrees above the
#: horizontal in the front view, ``sweep``: degrees swung back, ``length`` along the
#: axis, ``r0``: base radius, ``sag`` / ``flick``: how far the middle hangs and the
#: tip turns up again (meters).  Short stubby cones (30-45 mm long, 14-18 mm base
#: radius, 3 mm tip) whose bases overlap: together they read as one fluffy cheek
#: with three soft teeth, the classic cat / fox cheek fur.
CHEEK_FLUFF: list[dict] = [
    dict(name="cheek_fluff_low", root=(0.050, -0.051, 0.1070), rise=-13.0, sweep=30.0, length=0.040,
         r0=0.0150, sag=0.0010, flick=0.0030, blend=0.010),
    dict(name="cheek_fluff_mid", root=(0.057, -0.046, 0.1215), rise=-9.0, sweep=29.0, length=0.047,
         r0=0.0175, sag=0.0012, flick=0.0040, blend=0.009),
    dict(name="cheek_fluff_up", root=(0.057, -0.042, 0.1375), rise=-2.0, sweep=32.0, length=0.040,
         r0=0.0140, sag=0.0010, flick=0.0035, blend=0.009),
]
_TUFT_U = (0.0, 0.34, 0.68, 1.0)
_TUFT_R = (1.0, 0.80, 0.50, None)       # share of r0 (stubby cone); the last one is the tip radius
TUFT_TIP_RADIUS = 0.0031


def _fluff_tuft(t: dict) -> tuple[np.ndarray, list[float]]:
    """Control points and radii of one cheek tuft."""
    a, b = math.radians(t["rise"]), math.radians(t["sweep"])
    d = np.array([math.cos(a) * math.cos(b), math.cos(a) * math.sin(b), math.sin(a)])
    up = np.array([0.0, 0.0, 1.0])
    root = np.asarray(t["root"], dtype=np.float64)
    pts, rad = [], []
    for u, r in zip(_TUFT_U, _TUFT_R):
        p = root + u * t["length"] * d - up * t["sag"] * math.sin(math.pi * u) + up * t["flick"] * u ** 3
        pts.append(p)
        rad.append(TUFT_TIP_RADIUS if r is None else r * t["r0"])
    return np.asarray(pts), rad


#: low swells draped on the head: guide points near the surface, radius and how
#: far the swell stands out of the base surface at each point (meters)
FLUFF_SWELLS: list[dict] = [
    dict(name="brow_fluff",
         pts=[(0.011, -0.093, 0.153), (0.024, -0.090, 0.161), (0.038, -0.082, 0.171), (0.050, -0.066, 0.181)],
         radii=[0.0065, 0.0100, 0.0100, 0.0060], relief=[0.0012, 0.0036, 0.0046, 0.0046], blend=0.008),
    dict(name="temple_fluff",
         pts=[(0.052, -0.074, 0.150), (0.060, -0.060, 0.159), (0.064, -0.044, 0.169)],
         radii=[0.0080, 0.0100, 0.0075], relief=[0.0028, 0.0048, 0.0050], blend=0.008),
]

#: soft mounds: (name, centre, radii, euler degrees, blend); centre parts have x = 0
FLUFF_MOUNDS: list[dict] = [
    dict(name="ear_mound", center=(0.052, -0.020, 0.184), radii=(0.019, 0.018, 0.014), rot=(0.0, -28.0, 0.0),
         blend=0.010, mirror=True),
    dict(name="crest_mound", center=(0.0, -0.044, 0.192), radii=(0.022, 0.024, 0.010), rot=(20.0, 0.0, 0.0),
         blend=0.010, mirror=False),
]


class _Local(sdf.SDF):
    """Evaluate ``child`` only near its bounding box (the head fluff is small
    compared with the creature, this keeps the body field fast).

    Farther than ``pad`` from the box the distance to the box is returned: a
    lower bound of the true distance that is never below ``pad``, so it cannot
    change the surface or any blend as long as ``pad`` exceeds the blend radius.
    """

    def __init__(self, child: sdf.SDF, pad: float = 0.03):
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


def sculpt(bp, base) -> list[dict]:
    """Fused head fluff (see the module docstring); called by ``body.sculpt_parts``."""
    out: list[dict] = []
    for m in FLUFF_MOUNDS:
        node = sdf.ellipsoid(m["radii"]).rotated(m["rot"]).at(m["center"])
        out.append(dict(name=m["name"], node=_Local(node), group="head", blend=m["blend"], mirror=m["mirror"]))
    for t in CHEEK_FLUFF:
        pts, rad = _fluff_tuft(t)
        out.append(dict(name=t["name"], node=_Local(sdf.spline_tube(pts, rad, samples=9)), group="head",
                        blend=t["blend"], mirror=True))
    for s in FLUFF_SWELLS:
        guide = np.asarray(s["pts"], dtype=np.float64)
        surf = base.project(guide, iterations=8)
        nrm = base.normal(surf)
        rad = np.asarray(s["radii"], dtype=np.float64)
        ctr = surf - (rad - np.asarray(s["relief"], dtype=np.float64))[:, None] * nrm
        node = _Local(sdf.spline_tube(ctr, rad, samples=9))
        out.append(dict(name=s["name"], node=node, group="head", blend=s["blend"], mirror=True))
    return out


# ---------------------------------------------------------------------------
# locks
# ---------------------------------------------------------------------------

#: width profiles: all with a soft, rounded-pointed tip
_P_BLADE = locks.leaf_profile(root=0.46, peak=0.44, tip_power=0.66)      # big ear leaf
_P_FEATHER = locks.leaf_profile(root=0.52, peak=0.42, tip_power=0.84)    # fan feather clump
_P_FLAME = locks.leaf_profile(root=0.66, peak=0.30, tip_power=0.80)      # crest flame
_P_TUFT = locks.leaf_profile(root=0.72, peak=0.34, tip_power=0.62)       # short fluffy tuft, round tip
_P_SICKLE = locks.leaf_profile(root=0.62, peak=0.26, tip_power=1.05)     # long thin crescent
_P_RIM = locks.leaf_profile(root=0.55, peak=0.42, tip_power=0.90)        # rolled edge of the ear leaf


def _plump(profile, power: float = 0.55):
    """Thickness profile that stays fuller than the width profile toward the tip."""
    return lambda s: np.asarray(profile(s), dtype=np.float64) ** power


def _dir(from_vertical_deg: float, sweep_deg: float) -> np.ndarray:
    """Unit direction ``from_vertical`` degrees away from +Z, toward the creature's
    left (+X) swung back by ``sweep`` degrees (0 = straight sideways, 90 = straight back)."""
    a, b = math.radians(from_vertical_deg), math.radians(sweep_deg)
    return np.array([math.sin(a) * math.cos(b), math.sin(a) * math.sin(b), math.cos(a)])


def _spine(root, direction, length: float, bow=(0.0, 0.0, 0.0), flick=(0.0, 0.0, 0.0), n: int = 6) -> np.ndarray:
    """Control points of a clump: straight along ``direction``, bowed sideways by
    ``bow`` (vector, meters, largest at mid length) and with the last third
    swinging by ``flick`` (vector, meters at the tip).  Opposite signs give an S-curve."""
    root = np.asarray(root, dtype=np.float64)
    d = common.unit(direction)
    u = np.linspace(0.0, 1.0, n)
    pts = root + np.outer(u * length, d)
    pts += np.outer(np.sin(np.pi * u) * (1.0 - 0.25 * u), np.asarray(bow, dtype=np.float64))
    pts += np.outer(common.smoothstep(u, 0.45, 1.0) ** 1.5, np.asarray(flick, dtype=np.float64))
    return pts


def _lock(name: str, group: str, spine: np.ndarray, width: float, *, thick: float = 0.42, profile=_P_FEATHER,
          up=(0.0, -1.0, 0.0), front: str = "fur_white", back: str = "fur_shade", tip: str | None = None,
          tip_start: float = 0.72, bone: str = "head", ridge: float = 0.12, belly: float = 0.40,
          edge: float = 1.12, twist=0.0, segments: int | None = None, detail: float = 1.0,
          plump: float = 0.55, note: str = "") -> locks.LockSpec:
    """One chunky soft lock: ``thick`` is the thickness as a share of the width."""
    meta = {"color_back": back, "note": note}
    if tip is not None:
        meta.update({"color_tip": tip, "tip_start": tip_start})
    return locks.LockSpec(
        name=name, group=group, spine=np.asarray(spine, dtype=np.float64), width=width,
        thickness=thick * width, width_profile=profile, thickness_profile=_plump(profile, plump),
        ridge=ridge, belly=belly, edge=edge, twist=twist, up=tuple(float(v) for v in up),
        color_role=front, bone=bone, segments=segments, detail=detail, meta=meta,
    )


# --- ear -------------------------------------------------------------------

#: main ear blade: root (inside the ear mound), tilt outward from vertical, lean
#: back, length, width
EAR_BLADE = dict(root=(0.051, -0.027, 0.180), out_deg=26.0, back_deg=15.0, length=0.094, width=0.050,
                 thick=0.30, face=(0.22, -0.95, 0.20))

#: fan feathers behind / outside the blade, layered like a wing: the lower a
#: feather the shorter it is and the further forward its root (lower ones lie in
#: front).  ``ang``: degrees from vertical, ``sweep``: degrees swung back.
EAR_FAN: list[dict] = [
    dict(name="ear_fan_1", root=(0.051, -0.006, 0.179), ang=39.0, sweep=20.0, length=0.091, width=0.042,
         front="mid_blue", flick=0.009),
    dict(name="ear_fan_2", root=(0.052, -0.010, 0.176), ang=63.0, sweep=27.0, length=0.074, width=0.040,
         front="light_blue", flick=0.008),
    dict(name="ear_fan_3", root=(0.053, -0.015, 0.172), ang=87.0, sweep=34.0, length=0.063, width=0.036,
         front="light_blue", flick=0.007),
    dict(name="ear_fan_4", root=(0.054, -0.021, 0.167), ang=111.0, sweep=40.0, length=0.060, width=0.032,
         front="fur_white", flick=0.007),
]

EAR_SICKLE = dict(pts=[(0.052, -0.010, 0.186), (0.068, -0.002, 0.226), (0.073, 0.006, 0.254),
                       (0.064, 0.012, 0.273), (0.047, 0.015, 0.2805)], width=0.016, thick=0.40)

#: small white tufts: root, direction, length, width (short, plump, round-tipped)
EAR_BASE_TUFTS: list[dict] = [
    dict(name="ear_tuft_a", root=(0.041, -0.042, 0.184), dir=(-0.12, -0.30, 0.94), length=0.028, width=0.021),
    dict(name="ear_tuft_b", root=(0.051, -0.045, 0.181), dir=(0.22, -0.34, 0.91), length=0.033, width=0.023),
    dict(name="ear_tuft_c", root=(0.060, -0.040, 0.176), dir=(0.60, -0.20, 0.77), length=0.027, width=0.020),
]
TEMPLE_TUFTS: list[dict] = [
    dict(name="temple_tuft_a", root=(0.057, -0.058, 0.164), dir=(0.50, 0.30, 0.81), length=0.029, width=0.021),
    dict(name="temple_tuft_b", root=(0.061, -0.054, 0.156), dir=(0.74, 0.46, 0.49), length=0.031, width=0.023),
    dict(name="temple_tuft_c", root=(0.062, -0.052, 0.148), dir=(0.82, 0.55, 0.12), length=0.026, width=0.020),
]

# --- crest -----------------------------------------------------------------

CREST: list[dict] = [
    dict(name="crest_center", mirror=False, root=(0.0, -0.052, 0.182), dir=(0.0, 0.36, 0.93), length=0.084,
         width=0.044, bow=(0.0, 0.011, 0.0), flick=(0.0, -0.014, 0.004), front="crest_blue", back="deep_blue"),
    dict(name="crest_side", mirror=True, root=(0.016, -0.046, 0.184), dir=(0.15, 0.46, 0.87), length=0.062,
         width=0.030, bow=(0.002, 0.008, 0.0), flick=(0.003, -0.009, 0.002), front="mid_blue", back="deep_blue"),
    dict(name="crest_rear", mirror=True, root=(0.010, -0.018, 0.188), dir=(0.12, 0.80, 0.58), length=0.050,
         width=0.030, bow=(0.0, 0.0, 0.006), flick=(0.002, 0.0, -0.006), front="mid_blue", back="deep_blue"),
]


def _ear_blade(bp) -> locks.LockSpec:
    b = EAR_BLADE
    o, k = math.radians(b["out_deg"]), math.radians(b["back_deg"])
    d = np.array([math.sin(o), math.sin(k) * math.cos(o), math.cos(k) * math.cos(o)])
    face = common.unit(b["face"])
    face = common.unit(face - np.dot(face, d) * d)
    # cupped along its length: the middle sags back, the tip comes forward and inward again
    spine = _spine(b["root"], d, b["length"], bow=-0.007 * face, flick=0.006 * face + np.array([-0.006, 0.0, 0.0]))
    return _lock("ear_main", "ear", spine, b["width"], thick=b["thick"], profile=_P_BLADE, up=face,
                 front="mid_blue", back="ear_back", bone="ear", ridge=0.0, belly=0.62, edge=1.05,
                 note="big cupped ear leaf; its blue front face carries the rune")


def _ear_rims(blade: locks.LockSpec) -> list[locks.LockSpec]:
    """Two white rolls along the edges of the ear leaf: they make it read cupped
    (raised fluffy border, recessed blue middle)."""
    mesh = locks.build_lock(blade, lod=0)
    sp, nrm, bn, hw = mesh.spine, mesh.spine_normals, mesh.spine_binormals, mesh.half_width
    s = np.asarray(mesh.stations, dtype=np.float64)
    keep = (s > 0.10) & (s < 0.985)
    out = []
    for tag, sign in (("outer", 1.0), ("inner", -1.0)):
        w = 0.0155 if sign > 0 else 0.0135
        pts = sp[keep] + sign * (hw[keep] - 0.30 * w)[:, None] * bn[keep] + 0.0030 * nrm[keep]
        pts = np.concatenate([pts, sp[-1:] + 0.0015 * nrm[-1:]], axis=0)
        ups = common.unit(nrm[keep].mean(axis=0) - sign * 0.55 * bn[keep].mean(axis=0))
        out.append(locks.LockSpec(
            name=f"ear_rim_{tag}", group="ear", spine=common.smooth_polyline(pts, 1), spine_kind="polyline",
            width=w, thickness=0.50 * w, width_profile=_P_RIM, thickness_profile=_plump(_P_RIM, 0.6),
            ridge=0.05, belly=0.45, edge=1.05, up=tuple(ups), color_role="fur_white", bone="ear",
            meta={"color_back": "light_blue", "note": "fluffy white border of the ear leaf"},
        ))
    return out


def _ear_fan(bp) -> list[locks.LockSpec]:
    out = []
    for i, f in enumerate(EAR_FAN):
        d = _dir(f["ang"], f["sweep"])
        # face of the feather: toward the viewer in front and a little up / outward
        side = common.unit(np.cross(d, (0.0, -1.0, 0.25)))
        face = common.unit(np.cross(side, d))
        if face[1] > 0.0:
            face = -face
        # S-curve: the body of the feather sags down / back, the tip flicks up and out
        droop = common.unit(np.cross(d, face))
        if droop[2] > 0.0:
            droop = -droop
        spine = _spine(f["root"], d, f["length"], bow=0.006 * droop + 0.004 * face,
                       flick=-f["flick"] * droop - 0.004 * face)
        out.append(_lock(f["name"], "ear", spine, f["width"], thick=0.36, profile=_P_FEATHER, up=face,
                         front=f["front"], back="ear_back", tip="fur_white", tip_start=0.70, bone="ear",
                         ridge=0.26, belly=0.36, note="fan feather clump"))
    return out


def _ear_sickle(bp) -> locks.LockSpec:
    k = EAR_SICKLE
    return _lock("ear_sickle", "ear", np.asarray(k["pts"]), k["width"], thick=k["thick"], profile=_P_SICKLE,
                 up=(0.35, -0.90, 0.25), front="light_blue", back="crest_blue", tip="fur_white", tip_start=0.86,
                 bone="ear", ridge=0.2, belly=0.4, note="thin crescent curving inward; highest point")


def _tufts(defs: list[dict], group: str) -> list[locks.LockSpec]:
    out = []
    for t in defs:
        d = common.unit(t["dir"])
        face = common.unit(np.array([0.0, -1.0, 0.2]) - np.dot((0.0, -1.0, 0.2), d) * d)
        lift = np.array([0.0, 0.0, 1.0]) - d[2] * d
        spine = _spine(t["root"], d, t["length"], bow=-0.0020 * lift, flick=0.0040 * lift, n=5)
        out.append(_lock(t["name"], group, spine, t["width"], thick=0.46, profile=_P_TUFT, up=face,
                         front="fur_white", back="fur_shade", bone="head", ridge=0.08, belly=0.45,
                         segments=7, plump=0.5))
    return out


def _crest(bp) -> list[tuple[locks.LockSpec, bool]]:
    out = []
    for c in CREST:
        d = common.unit(c["dir"])
        face = common.unit(np.array([0.0, -1.0, 0.45]) - np.dot((0.0, -1.0, 0.45), d) * d)
        spine = _spine(c["root"], d, c["length"], bow=c["bow"], flick=c["flick"])
        spec = _lock(c["name"], "crest", spine, c["width"], thick=0.40, profile=_P_FLAME, up=face,
                     front=c["front"], back=c["back"], tip="light_blue", tip_start=0.80, bone="head",
                     ridge=0.18, belly=0.40)
        out.append((spec, c["mirror"]))
    return out


def specs(bp, lod: int = 0) -> list[locks.LockSpec]:
    """Lock specs of the head fur (left / right pairs adjacent)."""
    sc = body.field(bp)
    out: list[locks.LockSpec] = []

    def add(spec: locks.LockSpec, mirror: bool = True, depth: float | None = None) -> None:
        spec = common.bury_root(spec, sc, depth=depth)
        out.extend(common.mirror_pair(spec) if mirror else [spec])

    blade = _ear_blade(bp)
    add(blade)
    for rim in _ear_rims(blade):
        add(rim, depth=0.003)
    for spec in _ear_fan(bp):
        add(spec)
    add(_ear_sickle(bp))
    for spec in _tufts(EAR_BASE_TUFTS, "ear_tuft") + _tufts(TEMPLE_TUFTS, "ear_tuft"):
        add(spec, depth=0.006)
    for spec, mirror in _crest(bp):
        add(spec, mirror)
    return out


def build(bp, lod: int = 0) -> list[Part]:
    """Ear, ear-tuft and crest lock parts."""
    return common.lock_parts(specs(bp, lod), lod)
