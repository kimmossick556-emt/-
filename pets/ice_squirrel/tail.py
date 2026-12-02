"""Tail: ONE big cloud with spiral swirls sculpted into it and a halo of soft flame petals.

Structure (big to small)
------------------------
1. Core (fused base body, ``blueprint.BODY_VOLUMES`` group ``tail``): the stem,
   the forward-leaning egg ``tail_core``, the upper plume dome ``tail_plume``
   (its head-facing front is the smooth dark rune face) and two low ground
   lobes ``tail_lobe_low``.  Large blend radii: it is one cloud.
2. Sculpted fur (``sculpt`` hook, fused into the body, exactly X-symmetric):

   * ``BILLOWS`` - soft cushions under the swirls and extra cloud puffs;
   * ``SWIRLS``  - fat spiral tubes ("cinnamon rolls") lying half sunk on their
     cushions: a lower and an upper swirl on each side.  They wind clockwise
     seen from the creature's left (a wave breaking backward); the outer end
     runs on as a broad plume ridge that fades into the cloud;
   * plume ridges - the attached part of every petal of ``PETALS`` is a soft
     ridge in the cloud, so each flame grows out of a swelling of the fluff.

   The back swirl sits on the centre line.  A one-armed spiral cannot be
   mirror symmetric, so only its cushion and centre knob are fused; the spiral
   itself is the same fat tube built as a half-buried lock (group
   ``tail_curl``, clockwise seen from behind).
3. ``PETALS`` (group ``tail_lock``): the free ends of the plumes - big soft
   flame locks that peel off the cloud between and behind the swirls and
   follow their flow: over the top of the cloud to the rim of the back swirl
   (the lotus ring of the back view), out of the valleys between the swirls,
   along the ground lobes, and a crown on the flanks of the upper plume.

Coordinates: meters, Z up, the creature faces -Y, its left is +X.  Swirl
angles are measured in the swirl's own face, seen from outside: 0 deg = the
viewer's right, 90 deg = up, and the spiral runs clockwise from ``start_deg``
inward.

``sculpt(bp, base)`` returns the fused SDF parts, ``specs(bp, lod=0)`` the
``LockSpec`` list, ``build(bp, lod=0)`` the lock parts and
``body_face_roles`` the flat palette preview roles of the fused tail faces.
"""
from __future__ import annotations

import math
from typing import Optional, Sequence

import numpy as np

from petforge import curves as cv
from petforge import locks, sdf

from . import body, common
from .common import Part

# ---------------------------------------------------------------------------
# art parameters
# ---------------------------------------------------------------------------

#: soft cushions fused into the cloud.  ``mirror=True``: modelled on +X.
BILLOWS: list[dict] = [
    dict(name="tail_puff_top", center=(0.0, 0.165, 0.160), radii=(0.052, 0.050, 0.046), blend=0.028,
         mirror=False, note="rear-top puff: the top slopes down to a full round rear"),
    dict(name="tail_lobe_rear", center=(0.036, 0.182, 0.044), radii=(0.042, 0.046, 0.044), blend=0.018,
         mirror=True, note="rear ground lobes: second scallop of the base, notch on the centre line"),
    dict(name="tail_bun_low", center=(0.050, 0.148, 0.062), radii=(0.040, 0.056, 0.056), blend=0.020,
         mirror=True, note="cushion of the big lower side swirl (widest point of the pear)"),
    dict(name="tail_bun_up", center=(0.036, 0.166, 0.164), radii=(0.034, 0.050, 0.048), blend=0.020,
         mirror=True, note="cushion of the upper side swirl"),
    dict(name="tail_bun_back", center=(0.0, 0.188, 0.120), radii=(0.060, 0.048, 0.060), blend=0.022,
         mirror=False, note="cushion of the back swirl (the lock spiral lies on it)"),
]

#: spiral swirls.  ``fused=True``: sculpted into the body (mirrored pair);
#: ``fused=False``: centre-line swirl, built as a fat half-buried tube lock.
#: ``center`` is a point near the cloud surface, ``axis`` the outward direction
#: of the swirl face, ``focus`` the depth of the projection centre below it.
SWIRLS: list[dict] = [
    dict(name="tail_swirl_low", center=(0.090, 0.148, 0.062), axis=(1.0, 0.05, -0.05), focus=0.060,
         start_deg=165.0, turns=1.44, r_out=0.0168, r_in=0.0078, fill=0.94, sink_out=-0.15, sink_in=-0.22,
         lead=0.070, lead_bend=3.0, fused=True, bone="tail_lower",
         note="the big lower curl of the side view"),
    dict(name="tail_swirl_up", center=(0.074, 0.168, 0.168), axis=(1.0, 0.14, 0.30), focus=0.060,
         start_deg=198.0, turns=1.42, r_out=0.0150, r_in=0.0072, fill=0.94, sink_out=-0.15, sink_in=-0.22,
         lead=0.060, lead_bend=4.0, fused=True, bone="tail_upper",
         note="upper side swirl: the breaking wave of the upper plume"),
    dict(name="tail_swirl_back", center=(0.0, 0.236, 0.120), axis=(0.0, 1.0, 0.04), focus=0.060,
         start_deg=212.0, turns=1.45, r_out=0.0172, r_in=0.0075, fill=0.98, sink_out=0.0, sink_in=-0.25,
         lead=0.040, lead_bend=2.0, fused=False, bone="tail_lower",
         front="fur_white", back="light_blue",
         note="big spiral of the back view (lock: a centre-line spiral cannot be X-symmetric)"),
]

#: NOTE: neighbouring turns of a fused swirl must overlap enough to close the
#: tunnel between two turns and the cloud: sqrt(1 - fill^2) > -sink (else the
#: hi-res mesh gets enclosed pockets / degenerate faces).
#: blend radius of the fused swirl tubes against the cloud and soft-groove
#: radius between neighbouring turns (meters)
SWIRL_BLEND = 0.006
SWIRL_GROOVE = 0.004

#: plume ridges (the fused, attached part of the petals): tube radius and how
#: deep its centre line sinks into the cloud, as fractions of the petal width /
#: of the tube radius; blend radius against the cloud (meters)
RIDGE_RADIUS = 0.45
RIDGE_SINK = 0.78
RIDGE_BLEND = 0.010

#: how deep the centre line of an attached petal lock lies below the cloud
#: surface, as a fraction of its thickness (the lock is a fat lens: about
#: two thirds of it stay visible)
PETAL_SINK = 0.12

#: petal halo.  Every entry is one plume: it starts buried under ``root``
#: (a point near the cloud surface), runs along the surface in the direction
#: ``flow`` (world hint; the attached stretch is a fused ridge) and starts to
#: peel off at the fraction ``peel`` of its ``length``: the free flame keeps
#: following the cloud while its height above it grows to ``tip_rise`` meters
#: at the tip (an outward flick); with ``tip_dir`` (world direction) the tip
#: is also pulled that way by ``tip_weight``.  ``yaw`` = sideways bend over the
#: whole length in degrees (positive = to the left seen from outside): the
#: crescent curve; ``hook`` = extra sideways curl of the free tip in degrees.  ``side``: "C" centre
#: line, "LR" mirrored pair modelled on +X; ``right`` = overrides for the lock
#: of the right side (lengths, directions - never the root, so the fused
#: ridges stay symmetric).
PETALS: list[dict] = []


def _petal(name: str, side: str, root, flow, length: float, width: float, peel: float, tip_dir=None,
           mid_dir=None, yaw: float = 0.0, thick: float = 0.26, front: str = "fur_white",
           back: str = "mid_blue", bone: str = "tail_upper", right: Optional[dict] = None, **extra) -> None:
    PETALS.append(dict(name=name, side=side, root=tuple(root), flow=tuple(flow), length=length, width=width,
                       peel=peel, tip_dir=None if tip_dir is None else tuple(tip_dir),
                       mid_dir=None if mid_dir is None else tuple(mid_dir),
                       yaw=yaw, thick=thick, front=front, back=back, bone=bone, right=right or {}, **extra))


# Extra keys: ``rise`` = fraction of the length over which the plume comes up
# from its buried root to the surface, ``lift`` = extra height in meters (inner
# petals that lie on top of their neighbours).
#
def _petal_path(name: str, side: str, path, width: float, peel: float, **kw) -> None:
    """A plume along explicit control points (draped on the cloud) instead of a walked one.

    ``right`` may hold ``trim`` (keep only that fraction of the path on the right side).
    """
    pts = np.asarray(path, dtype=np.float64)
    length = float(np.linalg.norm(np.diff(pts, axis=0), axis=1).sum())
    _petal(name, side, pts[0], (0.0, 1.0, 0.0), length, width, peel,
           path=tuple(tuple(float(c) for c in v) for v in pts), **kw)


# ==== petal list ====
# Flow rule: the fur of the giant rolled tail runs clockwise seen from the
# creature's left: up the front flank, back over the top, down the rear.
# ---- rear lotus ring: flames radiating from the rim of the back swirl up the
# ---- rear slope; the free halves leave the rear-top shoulder up and back
_petal("tail_lotus_C", "C", (0.0, 0.238, 0.164), (0.0, -0.5, 1.0), 0.165, 0.064, 0.44,
       tip_rise=0.045, tip_dir=(0.0, 0.55, 0.83), tip_weight=0.42, hook=0.0, rise=0.22)
_petal("tail_lotus_a", "LR", (0.030, 0.236, 0.158), (0.50, -0.5, 1.0), 0.155, 0.058, 0.44, yaw=10.0,
       tip_rise=0.040, tip_dir=(0.40, 0.52, 0.76), tip_weight=0.42, hook=0.0, rise=0.22,
       right=dict(length=0.136, width=0.054, tip_dir=(0.28, 0.58, 0.77), hook=0.0))
_petal("tail_lotus_b", "LR", (0.048, 0.232, 0.138), (1.0, -0.45, 0.50), 0.128, 0.052, 0.44, yaw=14.0,
       tip_rise=0.034, tip_dir=(0.74, 0.42, 0.52), tip_weight=0.40, hook=0.0, rise=0.22,
       right=dict(length=0.114, tip_dir=(0.64, 0.50, 0.58), hook=0.0))
# ---- under layer: narrower flames whose tips show between C / a and a / b
_petal("tail_lotus_u", "LR", (0.015, 0.240, 0.160), (0.24, -0.5, 1.0), 0.150, 0.046, 0.44, yaw=4.0,
       lift=-0.004, tip_rise=0.040, tip_dir=(0.18, 0.58, 0.80), tip_weight=0.42, hook=0.0, rise=0.20,
       back="light_blue", right=dict(length=0.134, tip_dir=(0.10, 0.64, 0.76), hook=0.0))
_petal("tail_lotus_v", "LR", (0.040, 0.235, 0.150), (0.78, -0.5, 0.80), 0.138, 0.046, 0.44, yaw=8.0,
       lift=-0.004, tip_rise=0.036, tip_dir=(0.60, 0.48, 0.64), tip_weight=0.42, hook=0.0, rise=0.20,
       back="light_blue", right=dict(length=0.124, hook=0.0))
# ---- lower ring: out of the lower rim of the back swirl over the rear ground lobes, hooking up
_petal("tail_lotus_low", "LR", (0.044, 0.234, 0.092), (0.8, -0.2, -1.0), 0.110, 0.048, 0.44, yaw=-30.0,
       tip_rise=0.030, tip_dir=(0.75, 0.35, 0.55), tip_weight=0.40, hook=0.0, rise=0.25, bone="tail_lower",
       back="light_blue", right=dict(length=0.098))
# ---- flank wreaths: long crescents around the side swirls (clockwise seen from the left)
_petal_path("tail_wreath_up", "LR", [(0.084, 0.094, 0.176), (0.074, 0.098, 0.208), (0.060, 0.122, 0.246),
                                     (0.054, 0.148, 0.257), (0.052, 0.176, 0.252), (0.050, 0.204, 0.232),
                                     (0.048, 0.224, 0.200)], 0.056, 0.70,
            tip_rise=0.030, rise=0.20, right=dict(tip_rise=0.024, trim=0.9))
_petal_path("tail_wreath_mid", "LR", [(0.090, 0.074, 0.105), (0.096, 0.119, 0.142), (0.096, 0.177, 0.142),
                                      (0.090, 0.222, 0.105), (0.080, 0.233, 0.070)], 0.050, 0.70,
            tip_rise=0.026, rise=0.20, bone="tail_lower", back="light_blue",
            right=dict(tip_rise=0.020, trim=0.92))
_petal_path("tail_wreath_low", "LR", [(0.094, 0.087, 0.073), (0.098, 0.108, 0.110), (0.099, 0.148, 0.124),
                                      (0.097, 0.188, 0.110), (0.090, 0.208, 0.078)], 0.044, 0.74,
            tip_rise=0.018, rise=0.20, lift=0.003, bone="tail_lower",
            right=dict(tip_rise=0.014))
_petal_path("tail_wreath_front", "LR", [(0.088, 0.078, 0.050), (0.094, 0.070, 0.085), (0.090, 0.066, 0.125),
                                        (0.078, 0.066, 0.165), (0.064, 0.070, 0.200)], 0.046, 0.64,
            tip_rise=0.032, rise=0.22, back="light_blue", right=dict(tip_rise=0.026, trim=0.93))
# ---- crown: broad flames lying on the summit, sweeping back, tips lifting off together
_petal("tail_crown_C", "C", (0.0, 0.092, 0.262), (0.0, 1.0, 0.1), 0.125, 0.062, 0.42,
       tip_rise=0.034, tip_dir=(0.0, 0.62, 0.78), tip_weight=0.35, hook=0.0)
_petal("tail_crown_a", "LR", (0.036, 0.092, 0.246), (0.22, 1.0, 0.15), 0.115, 0.050, 0.44, yaw=-6.0,
       tip_rise=0.028, tip_dir=(0.28, 0.62, 0.73), tip_weight=0.35, hook=0.0,
       right=dict(length=0.102))

#: lengthwise spans of the back swirl tube lock at LOD0
_SWIRL_SEGMENTS = 60


# ---------------------------------------------------------------------------
# swirl paths
# ---------------------------------------------------------------------------

def _swirl_frame(axis: Sequence[float]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """``(a, e_right, e_up)``: unit axis and the in-face basis seen from outside."""
    a = common.unit(axis)
    up = np.array([0.0, 0.0, 1.0])
    e_up = common.unit(up - float(up @ a) * a)
    e_right = np.cross(e_up, a)
    return a, e_right, e_up


def spiral_2d(sw: dict, per_turn: int = 40) -> dict[str, np.ndarray]:
    """Flat layout of a swirl: lead-in ridge followed by the spiral.

    Returns ``xy`` (N, 2) in the swirl face (x = viewer's right, y = up),
    ``radius`` (tube radius), ``sink`` (how far the tube centre lies below the
    surface, as a fraction of the tube radius) and ``theta`` (winding angle in
    radians: negative along the lead, 0 at the outer start of the spiral).
    """
    total = 2.0 * math.pi * float(sw["turns"])
    n = max(int(per_turn * sw["turns"]), 24) + 1
    t = np.linspace(0.0, total, n)
    u = t / total
    rt = sw["r_out"] + (sw["r_in"] - sw["r_out"]) * u
    # neighbouring turns overlap by (1 - fill): dR/dt = -fill * rt / pi
    step = np.diff(t)
    integrand = float(sw["fill"]) * rt / math.pi
    seg = 0.5 * (integrand[:-1] + integrand[1:]) * step
    r_end = 0.45 * float(sw["r_in"])
    big_r = r_end + np.concatenate([np.cumsum(seg[::-1])[::-1], [0.0]])
    phi = math.radians(float(sw["start_deg"])) - t
    xy = big_r[:, None] * np.stack([np.cos(phi), np.sin(phi)], axis=1)
    sink = sw["sink_out"] + (sw["sink_in"] - sw["sink_out"]) * common.smoothstep(u, 0.0, 1.0)
    # taper the innermost stretch so the tube closes into the centre knob
    end = common.smoothstep(u, 0.86, 1.0)
    rt = rt * (1.0 - 0.25 * end)
    theta = t.copy()
    lead = float(sw.get("lead", 0.0))
    if lead > 1e-6:
        m = max(int(round(lead / 0.004)), 4)
        s = np.linspace(lead, 0.0, m, endpoint=False)          # far end first
        tan0 = np.array([math.sin(phi[0]), -math.cos(phi[0])])  # travel direction at the start
        out0 = np.array([math.cos(phi[0]), math.sin(phi[0])])
        bend = float(sw.get("lead_bend", 0.0))
        lxy = xy[0] - s[:, None] * tan0 + (bend * s * s)[:, None] * out0
        w = s / lead
        lrt = rt[0] * (1.0 - 0.34 * w ** 2.0)
        lsink = sink[0] + (1.25 - sink[0]) * common.smoothstep(w, 0.50, 1.0)
        xy = np.concatenate([lxy, xy], axis=0)
        rt = np.concatenate([lrt, rt])
        sink = np.concatenate([lsink, sink])
        theta = np.concatenate([-s / max(float(big_r[0]), 1e-6), theta])
    return {"xy": xy, "radius": rt, "sink": sink, "theta": theta, "outer_radius": float(big_r[0] + sw["r_out"])}


def swirl_path(surface, sw: dict, per_turn: int = 40) -> dict[str, np.ndarray]:
    """A swirl laid on ``surface`` (an SDF): tube centre line, radii, normals.

    The flat spiral is projected from a focus point ``sw['focus']`` meters
    below the swirl centre, so every point lands on the near side of the cloud.
    """
    flat = spiral_2d(sw, per_turn)
    a, e_r, e_u = _swirl_frame(sw["axis"])
    c = np.asarray(sw["center"], dtype=np.float64)
    focus = c - float(sw["focus"]) * a
    plane = c + flat["xy"][:, :1] * e_r + flat["xy"][:, 1:2] * e_u
    targets = np.concatenate([plane, c[None]], axis=0)
    hits, ok = surface.raycast(np.broadcast_to(focus, targets.shape), targets - focus, max_distance=0.25)
    if not bool(np.all(ok)):
        raise ValueError(f"swirl {sw['name']!r}: projection missed the cloud surface (focus outside?)")
    nrm = surface.normal(hits)
    pts = hits[:-1] - (flat["sink"] * flat["radius"])[:, None] * nrm[:-1]
    pts = common.smooth_polyline(pts, 1)
    knob_r = 1.05 * float(sw["r_in"])
    knob = hits[-1] + (knob_r * (0.25 - float(sw["sink_in"]))) * nrm[-1]
    return {"points": pts, "radius": flat["radius"], "theta": flat["theta"], "normals": nrm[:-1],
            "knob": knob, "knob_radius": knob_r, "center": hits[-1], "axis": nrm[-1],
            "outer_radius": flat["outer_radius"]}


class Tube(sdf.SDF):
    """Round tube along a polyline, optionally with a soft groove between spiral turns.

    ``points`` (M, 3), ``radii`` (M,), ``theta`` (M,) winding angle of every
    point (only needed with ``groove > 0``).  The distance is the usual chain
    of round segments; where a second stretch of the tube that is more than
    half a turn away along the spiral comes close (the neighbouring turn), the
    two are joined with a smooth minimum of radius ``groove`` instead of a
    hard crease.  Points farther than ``margin`` from the bounding box only
    get the box distance (a lower bound), which keeps the evaluation cheap.
    """

    def __init__(self, points, radii, theta=None, groove: float = 0.0, margin: float = 0.022):
        p = np.asarray(points, dtype=np.float64)
        r = np.asarray(radii, dtype=np.float64)
        th = np.zeros(len(p)) if theta is None else np.asarray(theta, dtype=np.float64)
        if p.ndim != 2 or p.shape[1] != 3 or len(p) < 2 or len(r) != len(p) or len(th) != len(p):
            raise ValueError("Tube needs (M, 3) points and M radii / angles")
        self.a = p[:-1]
        self.ba = p[1:] - p[:-1]
        self.l2 = np.maximum(np.einsum("ij,ij->i", self.ba, self.ba), 1e-18)
        self.ra = r[:-1]
        self.dr = r[1:] - r[:-1]
        self.ta = th[:-1]
        self.dt = th[1:] - th[:-1]
        self.groove = float(groove) if theta is not None else 0.0
        self.margin = float(margin)
        self.lo = (p - r[:, None]).min(axis=0)
        self.hi = (p + r[:, None]).max(axis=0)

    def distance(self, p):
        q = np.maximum(np.maximum(self.lo - p, p - self.hi), 0.0)
        out = np.sqrt(np.einsum("ij,ij->i", q, q))
        idx = np.flatnonzero(out < self.margin)
        k = self.groove
        for i0 in range(0, len(idx), 8192):
            sel = idx[i0:i0 + 8192]
            pa = p[sel][:, None, :] - self.a[None, :, :]
            h = np.clip(np.einsum("nmj,mj->nm", pa, self.ba) / self.l2, 0.0, 1.0)
            pa -= h[:, :, None] * self.ba[None, :, :]
            d = np.sqrt(np.einsum("nmj,nmj->nm", pa, pa)) - (self.ra + self.dr * h)
            i1 = np.argmin(d, axis=1)
            rows = np.arange(len(sel))
            d1 = d[rows, i1]
            if k > 0.0:
                th = self.ta + self.dt * h
                gap = np.abs(th - th[rows, i1][:, None])
                x = np.clip((gap - math.pi) / (0.6 * math.pi), 0.0, 1.0)
                d2 = np.min(d + 4.0 * k * (1.0 - x * x * (3.0 - 2.0 * x)), axis=1)
                hh = np.clip(0.5 + 0.5 * (d1 - d2) / k, 0.0, 1.0)
                d1 = d1 + (d2 - d1) * hh - k * hh * (1.0 - hh)
            out[sel] = d1
        return out

    def bounds(self):
        return self.lo.copy(), self.hi.copy()


def _billow_node(b: dict) -> sdf.SDF:
    node = sdf.ellipsoid(b["radii"])
    if b.get("rot"):
        node = node.rotated(b["rot"])
    return node.at(b["center"])


def swirl_surface(base) -> sdf.Scene:
    """The cloud the swirls and plume ridges lie on: blueprint volumes plus the cushions."""
    sc = sdf.Scene()
    sc.add("base", base, blend=0.0)
    for b in BILLOWS:
        sc.add(b["name"], _billow_node(b), blend=float(b["blend"]), mirror=bool(b.get("mirror", False)))
    return sc


def petal_surface(bp) -> sdf.Scene:
    """The surface the petal locks lie on: cloud, cushions and the fused swirl tubes."""
    sc = swirl_surface(body.base_scene(bp))
    paths = swirl_paths(bp)
    for sw in SWIRLS:
        if sw["fused"]:
            path = paths[sw["name"]]
            sc.add(sw["name"], Tube(path["points"], path["radius"]), blend=SWIRL_BLEND, mirror=True)
    return sc


_PATHS: dict[int, dict[str, dict]] = {}


def swirl_paths(bp) -> dict[str, dict]:
    """Projected paths of all swirls (memoized per blueprint)."""
    key = id(bp)
    if key not in _PATHS:
        surf = swirl_surface(body.base_scene(bp))
        _PATHS[key] = {sw["name"]: swirl_path(surf, sw) for sw in SWIRLS}
    return _PATHS[key]


# ---------------------------------------------------------------------------
# plume walker
# ---------------------------------------------------------------------------

def _smooth01(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def plume_paths(field, plumes: Sequence[dict], samples: int = 41) -> list[dict]:
    """Walk plumes over the cloud (all at once).

    Each dict needs ``root``, ``flow``, ``length``, ``depth`` (start depth
    below the surface), ``hug`` (height of the attached stretch relative to
    the surface, negative = buried), ``peel`` (fraction of the length where
    the free part starts; > 1 = never), optional ``yaw_rate`` (sideways bend,
    degrees per unit of ``s``), ``rise``, ``tip_rise``, ``tip_dir`` and
    ``tip_weight``.  The plume keeps its height over the surface of ``field``;
    in the free part that height grows by ``tip_rise``, the heading is
    pulled toward ``tip_dir`` and curls sideways by ``hook`` degrees.
    Returns ``points`` (samples, 3) and top-face normals ``up`` per plume.
    """
    k = len(plumes)
    if k == 0:
        return []
    roots = field.project(np.array([p["root"] for p in plumes], dtype=np.float64), iterations=8)
    g = cv.normalize(field.gradient(roots))
    flow = np.array([p["flow"] for p in plumes], dtype=np.float64)
    tang = cv.normalize(flow - np.einsum("ij,ij->i", flow, g)[:, None] * g)
    depth = np.array([float(p["depth"]) for p in plumes])
    hug = np.array([float(p["hug"]) for p in plumes])
    peel = np.array([float(p.get("peel", 2.0)) for p in plumes])
    length = np.array([float(p["length"]) for p in plumes])
    yaw_rate = np.radians([float(p.get("yaw_rate", 0.0)) for p in plumes])
    rise = np.array([float(p.get("rise") or 0.34) for p in plumes])
    tip_dir = cv.normalize(np.array([p.get("tip_dir") or (0.0, 0.0, 1.0) for p in plumes], dtype=np.float64))
    tip_w = np.array([float(p.get("tip_weight", 0.75)) if p.get("tip_dir") else 0.0 for p in plumes])
    tip_rise = np.array([float(p.get("tip_rise", 0.0)) for p in plumes])
    hook = np.radians([float(p.get("hook", 0.0)) for p in plumes])
    pos = roots - depth[:, None] * g
    ds = length / (samples - 1)
    pts = [pos.copy()]
    ups = []
    for i in range(samples - 1):
        s0 = i / (samples - 1)
        s1 = (i + 1) / (samples - 1)
        g = cv.normalize(field.gradient(pos))
        d = field(pos)
        proj = tang - np.einsum("ij,ij->i", tang, g)[:, None] * g
        ok = np.linalg.norm(proj, axis=1) > 0.2
        tang = np.where(ok[:, None], cv.normalize(proj), tang)
        side = cv.normalize(np.cross(g, tang))
        # sideways bend of the attached part
        dy = yaw_rate / (samples - 1)
        tang = cv.normalize(np.cos(dy)[:, None] * tang + np.sin(dy)[:, None] * side)
        side = cv.normalize(np.cross(g, tang))
        # attached: steer toward the wanted height above the surface
        # free part: the wanted height grows toward the tip (outward flick)
        w = np.clip((s1 - peel) / np.maximum(1.0 - peel, 1e-6), 0.0, 1.0)
        want = -depth + (depth + hug) * _smooth01(s1 / np.minimum(rise, 0.6 * peel)) + tip_rise * w ** 1.6
        sin_a = np.clip((want - d) / ds, -0.6, 0.75)
        head = np.sqrt(1.0 - sin_a * sin_a)[:, None] * tang + sin_a[:, None] * g
        # optional pull of the tip toward a world direction
        wt = (_smooth01(w) * tip_w)[:, None]
        head = cv.normalize((1.0 - wt) * head + wt * tip_dir)
        # sideways curl of the free tip, in the plane of the blade (the comma shape)
        ang = (hook * w ** 1.5)[:, None]
        flat = side - np.einsum("ij,ij->i", side, head)[:, None] * head
        head = cv.normalize(np.cos(ang) * head + np.sin(ang) * cv.normalize(flat))
        ups.append(cv.normalize(np.cross(head, side)))
        pos = pos + ds[:, None] * head
        pts.append(pos.copy())
    ups.append(ups[-1])
    pts = np.stack(pts, axis=1)            # (K, samples, 3)
    ups = np.stack(ups, axis=1)
    return [{"points": pts[j], "up": ups[j], "root": roots[j]} for j in range(k)]


def _path_plume(field, q: dict, samples: int = 41) -> dict:
    """Explicit plume: control points draped on ``field`` with the walker's height profile.

    The tip is lifted along normals that are smoothed along the path, so a
    valley of the cloud under the free end cannot kink it.
    """
    dense = cv.catmull_rom(np.asarray(q["path"], dtype=np.float64), 24)
    trim = float(q.get("trim", 1.0))
    if trim < 0.999:
        cum = cv.cumulative_length(dense)
        dense = dense[cum <= trim * cum[-1]]
    s = np.linspace(0.0, 1.0, samples)
    peel = float(q.get("peel", 2.0))
    rise = min(float(q.get("rise") or 0.34), 0.6 * peel)
    w = np.clip((s - peel) / max(1.0 - peel, 1e-6), 0.0, 1.0)
    base = -q["depth"] + (q["depth"] + q["hug"]) * _smooth01(s / rise)
    pts = common.hug(dense, field, base, samples=samples, smooth=2)
    nrm = cv.normalize(field.gradient(pts))
    for _ in range(6):
        nrm[1:-1] = cv.normalize(0.25 * nrm[:-2] + 0.5 * nrm[1:-1] + 0.25 * nrm[2:])
    pts = pts + (float(q.get("tip_rise", 0.0)) * w ** 1.6)[:, None] * nrm
    return {"points": common.smooth_polyline(pts, 1), "up": nrm, "root": pts[0]}


def blade_frames(points: np.ndarray, up: np.ndarray, peel: float) -> np.ndarray:
    """Clean top-face normals of a petal: no flips, no twist in the free flame.

    The attached part keeps the (sign-consistent, smoothed) cloud normal; from
    the peel point on the frame is carried along the spine without twisting.
    """
    p = np.asarray(points, dtype=np.float64)
    n = len(p)
    d = cv.normalize(np.gradient(p, axis=0))
    u = np.array(up, dtype=np.float64)
    k = int(np.clip(round(float(peel) * (n - 1)), 3, n - 1))
    a = max(1, int(0.6 * k))                 # a sample that surely lies on the surface
    for i in range(a + 1, k + 1):
        if u[i] @ u[i - 1] < 0.0:
            u[i] = -u[i]
    for i in range(a - 1, -1, -1):
        if u[i] @ u[i + 1] < 0.0:
            u[i] = -u[i]
    for _ in range(3):
        u[1:k] = 0.25 * u[:k - 1] + 0.5 * u[1:k] + 0.25 * u[2:k + 1]
    u = cv.normalize(u - np.einsum("ij,ij->i", u, d)[:, None] * d)
    for i in range(k + 1, n):
        v = u[i - 1] - (u[i - 1] @ d[i]) * d[i]
        u[i] = v / max(float(np.linalg.norm(v)), 1e-9)
    return u


def _all_paths(field, jobs: Sequence[dict]) -> list[dict]:
    """Paths of walked and explicit plumes, in the order of ``jobs``."""
    walked = iter(plume_paths(field, [q for q in jobs if q.get("path") is None]))
    return [next(walked) if q.get("path") is None else _path_plume(field, q) for q in jobs]


def _ridge_plumes() -> list[dict]:
    """Walker input of the fused plume ridges (one per petal, +X side / centre)."""
    out = []
    for p in PETALS:
        r = RIDGE_RADIUS * float(p["width"])
        out.append(dict(name=p["name"], root=p["root"], flow=p["flow"], length=float(p["length"]),
                        depth=1.25 * r, hug=-RIDGE_SINK * r, peel=2.0,
                        yaw_rate=float(p.get("yaw", 0.0)),
                        radius=r, stop=min(float(p["peel"]) + 0.12, 0.95), side=p["side"], rise=p.get("rise"), path=p.get("path")))
    return out


# ---------------------------------------------------------------------------
# sculpt hook: fur fused into the body
# ---------------------------------------------------------------------------

def sculpt(bp, base) -> list[dict]:
    """Cushions, fused side swirls, the back swirl's centre knob and the plume ridges."""
    parts: list[dict] = []
    for b in BILLOWS:
        parts.append(dict(name=b["name"], node=_billow_node(b), group="tail", blend=float(b["blend"]),
                          mirror=bool(b.get("mirror", False))))
    # plume ridges: the attached part of every petal, as a soft swelling of the cloud
    surf = swirl_surface(base)
    ridges = _ridge_plumes()
    for rd, path in zip(ridges, _all_paths(surf, ridges)):
        pts = path["points"]
        n = len(pts)
        s = np.linspace(0.0, 1.0, n)
        keep = s <= rd["stop"] + 1e-9
        u = s[keep] / rd["stop"]
        rad = rd["radius"] * np.interp(u, [0.0, 0.3, 0.7, 1.0], [0.70, 1.0, 0.92, 0.45])
        node = Tube(common.smooth_polyline(pts[keep], 1), rad)
        parts.append(dict(name=rd["name"].replace("tail_", "tail_ridge_", 1), node=node, group="tail",
                          blend=RIDGE_BLEND, mirror=rd["side"] != "C"))
    paths = swirl_paths(bp)
    for sw in SWIRLS:
        path = paths[sw["name"]]
        knob = sdf.sphere(path["knob_radius"]).at(path["knob"])
        if sw["fused"]:
            tube = Tube(path["points"], path["radius"], path["theta"], groove=SWIRL_GROOVE)
            node = sdf.blend(tube, knob, k=0.003)
            parts.append(dict(name=sw["name"], node=node, group="tail", blend=SWIRL_BLEND, mirror=True))
        else:
            parts.append(dict(name=sw["name"] + "_knob", node=knob, group="tail", blend=0.004, mirror=False))
    return parts


# ---------------------------------------------------------------------------
# locks: back swirl tube
# ---------------------------------------------------------------------------

def swirl_lock_specs(bp, lod: int = 0) -> list[locks.LockSpec]:
    """Centre-line swirls as fat half-buried tube locks (same path as the fused ones)."""
    out: list[locks.LockSpec] = []
    paths = swirl_paths(bp)
    for sw in SWIRLS:
        if sw["fused"]:
            continue
        path = paths[sw["name"]]
        pts, rad = path["points"], path["radius"]
        cum = cv.cumulative_length(pts)
        s = cum / float(cum[-1])
        # close the tip into the fused centre knob
        rad = rad * (1.0 - 0.75 * common.smoothstep(s, 0.94, 1.0))
        width = 2.0 * float(rad.max())
        prof = rad / float(rad.max())

        def profile(q, _s=s, _p=prof):
            return np.interp(np.asarray(q, dtype=np.float64), _s, _p)

        out.append(locks.LockSpec(
            name=sw["name"], group="tail_curl", spine=pts, spine_kind="polyline", width=width,
            thickness=0.94 * width, width_profile=profile, ridge=0.0, belly=0.5, edge=1.0,
            up=path["normals"], up_mode="track", root="cap", tip="cap", segments=_SWIRL_SEGMENTS, ring=8,
            color_role=sw.get("front", "fur_white"), bone=sw.get("bone"),
            meta={"color_back": sw.get("back", "light_blue"), "side": "C",
                  "curl_center": tuple(float(v) for v in path["center"]),
                  "curl_axis": tuple(float(v) for v in path["axis"]), "curl_turns": float(sw["turns"])},
        ))
    return out


# ---------------------------------------------------------------------------
# locks: petal halo (the free flames of the plumes)
# ---------------------------------------------------------------------------

#: width profile of a petal: broad leaf with a soft pointed tip
_PETAL_PROFILE = locks.leaf_profile(root=0.45, peak=0.55, tip_power=0.95, tip=0.0)


def _petal_thickness(q):
    return np.asarray(_PETAL_PROFILE(q)) ** 0.95


def _mirror_dir(v):
    return None if v is None else (-float(v[0]), float(v[1]), float(v[2]))


def petal_specs(bp, lod: int = 0) -> list[locks.LockSpec]:
    """The petal halo: one lock per plume and side."""
    field = petal_surface(bp)
    jobs: list[dict] = []
    for p in PETALS:
        sides = ["C"] if p["side"] == "C" else ["L", "R"]
        for sd in sides:
            q = dict(p)
            if sd == "R":
                q.update(p.get("right", {}))
            thick = float(q.get("thick", 0.38)) * float(q["width"])
            q.update(sd=sd, thickness=thick, depth=1.3 * thick,
                     hug=float(q.get("lift", 0.0)) - PETAL_SINK * thick,
                     yaw_rate=float(q.get("yaw", 0.0)))
            if sd == "R":      # walk on the right side of the (symmetric) cloud
                q["root"] = _mirror_dir(q["root"])
                q["flow"] = _mirror_dir(q["flow"])
                q["tip_dir"] = _mirror_dir(q.get("tip_dir"))
                q["yaw_rate"] = -q["yaw_rate"]
                q["hook"] = -float(q.get("hook", 0.0))
                if q.get("path") is not None:
                    q["path"] = [_mirror_dir(v) for v in q["path"]]
            jobs.append(q)
    out: list[locks.LockSpec] = []
    for q, path in zip(jobs, _all_paths(field, jobs)):
        pts = common.smooth_polyline(path["points"], 4)
        ups = blade_frames(pts, path["up"], float(q["peel"]))
        name = q["name"] if q["sd"] == "C" else f"{q['name']}_{q['sd']}"
        out.append(locks.LockSpec(
            name=name, group="tail_lock", spine=pts, spine_kind="polyline", width=float(q["width"]),
            thickness=q["thickness"], width_profile=_PETAL_PROFILE, thickness_profile=_petal_thickness,
            ridge=0.10, belly=0.42, edge=1.12, up=ups, up_mode="track", ring=8,
            color_role=q["front"], bone=q.get("bone"),
            meta={"color_back": q["back"], "side": q["sd"], "peel": float(q["peel"])},
        ))
    return out


def specs(bp, lod: int = 0) -> list[locks.LockSpec]:
    """All tail lock specs: the back swirl tube first, then the petal halo."""
    return swirl_lock_specs(bp, lod) + petal_specs(bp, lod)


def build(bp, lod: int = 0) -> list[Part]:
    """Tail curl (back swirl) and tail lock (petal) parts."""
    return common.lock_parts(specs(bp, lod), lod)


# ---------------------------------------------------------------------------
# flat palette preview of the fused tail faces
# ---------------------------------------------------------------------------

def body_face_roles(bp, centers: np.ndarray, normals: np.ndarray) -> np.ndarray:
    """Palette role of fused tail faces from position, normal and concavity.

    * head-facing front of the upper plume: deep blue (the rune face);
    * grooves between swirl turns and deep folds: blue (concave surface);
    * undersides: pale shade.
    """
    c = np.asarray(centers, dtype=np.float64)
    n = np.asarray(normals, dtype=np.float64)
    roles = np.full(len(c), "fur_white", dtype=object)
    if len(c) == 0:
        return roles
    field = body.field(bp)
    e = 0.0025
    lap = -6.0 * field(c)
    for ax in range(3):
        off = np.zeros(3)
        off[ax] = e
        lap = lap + field(c + off) + field(c - off)
    lap = lap / (e * e)                      # about 2 x mean curvature (1 / m); negative = concave
    roles[(n[:, 2] < -0.55) & (c[:, 2] > 0.02)] = "fur_shade"
    roles[lap < -45.0] = "light_blue"
    roles[lap < -120.0] = "mid_blue"
    shield = (c[:, 0] / 0.050) ** 2 + ((c[:, 2] - 0.196) / 0.066) ** 2     # oval on the plume front
    front = (n[:, 1] < -0.30) & (shield < 1.0) & (c[:, 1] < 0.110)
    rim = (n[:, 1] < -0.12) & (shield < 1.40) & (c[:, 1] < 0.116) & ~front
    roles[rim] = "mid_blue"
    roles[front] = "deep_blue"
    return roles
