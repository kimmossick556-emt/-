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
    dict(name="tail_puff_top", center=(0.0, 0.170, 0.214), radii=(0.064, 0.056, 0.052), blend=0.026,
         mirror=False, note="rear-top puff: full round rear corner of the side outline, steep back slope"),
    dict(name="tail_bun_low", center=(0.046, 0.150, 0.064), radii=(0.036, 0.055, 0.054), blend=0.020,
         mirror=True, note="cushion of the big lower side swirl"),
    dict(name="tail_bun_up", center=(0.044, 0.166, 0.176), radii=(0.036, 0.052, 0.052), blend=0.020,
         mirror=True, note="cushion of the upper side swirl"),
    dict(name="tail_bun_back", center=(0.0, 0.196, 0.122), radii=(0.058, 0.046, 0.058), blend=0.020,
         mirror=False, note="cushion of the back swirl (the lock spiral lies on it)"),
]

#: spiral swirls.  ``fused=True``: sculpted into the body (mirrored pair);
#: ``fused=False``: centre-line swirl, built as a fat half-buried tube lock.
#: ``center`` is a point near the cloud surface, ``axis`` the outward direction
#: of the swirl face, ``focus`` the depth of the projection centre below it.
SWIRLS: list[dict] = [
    dict(name="tail_swirl_low", center=(0.082, 0.150, 0.064), axis=(1.0, 0.06, -0.04), focus=0.060,
         start_deg=205.0, turns=1.70, r_out=0.0178, r_in=0.0066, fill=0.83, sink_out=-0.22, sink_in=-0.30,
         lead=0.085, lead_bend=2.5, fused=True, bone="tail_lower",
         note="the big lower curl of the side view"),
    dict(name="tail_swirl_up", center=(0.080, 0.166, 0.176), axis=(1.0, 0.16, 0.22), focus=0.060,
         start_deg=198.0, turns=1.62, r_out=0.0172, r_in=0.0064, fill=0.83, sink_out=-0.22, sink_in=-0.30,
         lead=0.090, lead_bend=1.5, fused=True, bone="tail_upper",
         note="upper side swirl: the breaking wave of the upper plume"),
    dict(name="tail_swirl_back", center=(0.0, 0.242, 0.122), axis=(0.0, 1.0, 0.06), focus=0.060,
         start_deg=212.0, turns=1.75, r_out=0.0190, r_in=0.0068, fill=0.84, sink_out=-0.10, sink_in=-0.25,
         lead=0.045, lead_bend=2.0, fused=False, bone="tail_lower",
         front="fur_white", back="light_blue",
         note="big spiral of the back view (lock: a centre-line spiral cannot be X-symmetric)"),
]

#: blend radius of the fused swirl tubes against the cloud and soft-groove
#: radius between neighbouring turns (meters)
SWIRL_BLEND = 0.005
SWIRL_GROOVE = 0.003

#: plume ridges (the fused, attached part of the petals): tube radius and how
#: deep its centre line sinks into the cloud, as fractions of the petal width /
#: of the tube radius; blend radius against the cloud (meters)
RIDGE_RADIUS = 0.40
RIDGE_SINK = 0.52
RIDGE_BLEND = 0.009

#: petal halo.  Every entry is one plume: it starts buried under ``root``
#: (a point near the cloud surface), runs along the surface in the direction
#: ``flow`` (world hint; the attached stretch is a fused ridge) and peels off at
#: the fraction ``peel`` of its ``length``: the free flame first heads toward
#: ``mid_dir`` and ends pointing along ``tip_dir`` (world directions: a clear
#: S-curve with an outward flick).  ``yaw`` = sideways bend of the attached
#: part in degrees (positive = toward ``n x flow``).  ``side``: "C" centre
#: line, "LR" mirrored pair modelled on +X; ``right`` = overrides for the lock
#: of the right side (lengths, directions - never the root, so the fused
#: ridges stay symmetric).
PETALS: list[dict] = []


def _petal(name: str, side: str, root, flow, length: float, width: float, peel: float, tip_dir,
           mid_dir=None, yaw: float = 0.0, thick: float = 0.38, front: str = "fur_white",
           back: str = "mid_blue", bone: str = "tail_upper", right: Optional[dict] = None, **extra) -> None:
    PETALS.append(dict(name=name, side=side, root=tuple(root), flow=tuple(flow), length=length, width=width,
                       peel=peel, tip_dir=tuple(tip_dir), mid_dir=None if mid_dir is None else tuple(mid_dir),
                       yaw=yaw, thick=thick, front=front, back=back, bone=bone, right=right or {}, **extra))


# ---- plumes over the top of the cloud (front -> back).  They peel off at the
# ---- rear-top rim, above the back swirl: the upper half of the lotus ring
_petal("tail_top_C", "C", (0.0, 0.118, 0.272), (0.0, 1.0, 0.0), 0.152, 0.068, 0.56,
       tip_dir=(0.0, 0.85, 0.55), mid_dir=(0.0, 0.20, 1.0), back="mid_blue")
_petal("tail_top_a", "LR", (0.042, 0.118, 0.258), (0.36, 1.0, 0.0), 0.146, 0.060, 0.56, yaw=-8.0,
       tip_dir=(0.60, 0.70, 0.50), mid_dir=(0.50, 0.20, 1.0), back="mid_blue",
       right=dict(length=0.128, width=0.054, tip_dir=(0.45, 0.80, 0.55), mid_dir=(0.40, 0.15, 1.0),
                  back="light_blue"))
_petal("tail_top_b", "LR", (0.066, 0.122, 0.228), (0.60, 1.0, 0.06), 0.136, 0.052, 0.58, yaw=-10.0,
       tip_dir=(0.70, 0.70, 0.25), mid_dir=(1.0, 0.25, 0.55), back="light_blue",
       right=dict(length=0.120, tip_dir=(0.60, 0.75, 0.40), mid_dir=(1.0, 0.20, 0.70), back="mid_blue"))
# ---- shorter flames in front of them, on the middle of the dome
_petal("tail_top_d", "LR", (0.026, 0.092, 0.268), (0.16, 1.0, 0.0), 0.104, 0.048, 0.50,
       tip_dir=(0.15, 0.85, 0.55), mid_dir=(0.10, 0.10, 1.0), back="deep_blue",
       right=dict(length=0.090, tip_dir=(0.25, 0.80, 0.60)))
# ---- crown flames on the flanks of the upper plume (they frame the dark rune face)
_petal("tail_crown", "LR", (0.048, 0.076, 0.224), (0.22, -0.10, 1.0), 0.100, 0.046, 0.50, yaw=-8.0,
       tip_dir=(0.10, 0.75, 0.65), mid_dir=(0.25, -0.20, 1.0), back="deep_blue",
       right=dict(length=0.086, tip_dir=(0.20, 0.70, 0.70)))
# ---- out of the valley between the upper and the lower side swirl
_petal("tail_side_mid", "LR", (0.078, 0.118, 0.122), (0.10, 1.0, 0.06), 0.150, 0.050, 0.60, yaw=-8.0,
       tip_dir=(0.55, 0.80, 0.25), mid_dir=(1.0, 0.35, 0.20), back="mid_blue", bone="tail_lower",
       right=dict(length=0.132, tip_dir=(0.60, 0.70, 0.40)))
# ---- between the back swirl and the lower side swirls (4 and 8 o'clock of the ring)
_petal("tail_lotus_c", "LR", (0.050, 0.216, 0.094), (1.0, 0.45, -0.30), 0.090, 0.046, 0.48, yaw=-14.0,
       tip_dir=(0.70, 0.70, 0.15), mid_dir=(1.0, 0.30, -0.25), back="light_blue", bone="tail_lower",
       right=dict(length=0.080, tip_dir=(0.75, 0.60, 0.30)))
# ---- low sweeps behind the lower side swirls, tips flick up at the back
_petal("tail_low", "LR", (0.062, 0.188, 0.040), (0.30, 1.0, -0.12), 0.100, 0.048, 0.50, yaw=14.0,
       tip_dir=(0.35, 0.65, 0.70), mid_dir=(0.80, 0.55, 0.10), back="light_blue", bone="tail_lower",
       right=dict(length=0.088, tip_dir=(0.45, 0.70, 0.55)))
_petal("tail_low_C", "C", (0.0, 0.214, 0.046), (0.0, 1.0, -0.30), 0.084, 0.050, 0.46,
       tip_dir=(0.0, 0.60, 0.80), mid_dir=(0.0, 1.0, 0.10), back="light_blue", bone="tail_lower")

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
        lrt = rt[0] * (1.0 - 0.30 * w ** 1.5)
        lsink = sink[0] + (1.25 - sink[0]) * common.smoothstep(w, 0.15, 1.0)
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
    the free part starts; > 1 = never), optional ``yaw_rate`` (sideways bend
    of the attached part, degrees per unit of ``s``), ``mid_dir`` and
    ``tip_dir``.  While attached the plume keeps its height over the surface
    of ``field``; the free part turns toward ``mid_dir`` and then ``tip_dir``.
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
    tip_dir = cv.normalize(np.array([p.get("tip_dir") or (0.0, 0.0, 1.0) for p in plumes], dtype=np.float64))
    mid_dir = cv.normalize(np.array([p.get("mid_dir") or p.get("tip_dir") or (0.0, 0.0, 1.0) for p in plumes],
                                    dtype=np.float64))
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
        dy = yaw_rate / (samples - 1) * (s0 < peel)
        tang = cv.normalize(np.cos(dy)[:, None] * tang + np.sin(dy)[:, None] * side)
        side = cv.normalize(np.cross(g, tang))
        # attached: steer toward the wanted height above the surface
        want = -depth + (depth + hug) * _smooth01(s1 / np.minimum(0.34, 0.6 * peel))
        sin_a = np.clip((want - d) / ds, -0.6, 0.75)
        head = np.sqrt(1.0 - sin_a * sin_a)[:, None] * tang + sin_a[:, None] * g
        # free: turn toward mid_dir, then toward tip_dir
        w = _smooth01((0.5 * (s0 + s1) - peel) / np.maximum(1.0 - peel, 1e-6))
        w1 = np.clip(2.0 * w, 0.0, 1.0)[:, None]
        w2 = np.clip(2.0 * w - 1.0, 0.0, 1.0)[:, None]
        head = cv.normalize((1.0 - w1) * head + w1 * mid_dir)
        head = cv.normalize((1.0 - w2) * head + w2 * tip_dir)
        ups.append(cv.normalize(np.cross(head, side)))
        pos = pos + ds[:, None] * head
        pts.append(pos.copy())
    ups.append(ups[-1])
    pts = np.stack(pts, axis=1)            # (K, samples, 3)
    ups = np.stack(ups, axis=1)
    return [{"points": pts[j], "up": ups[j], "root": roots[j]} for j in range(k)]


def _ridge_plumes() -> list[dict]:
    """Walker input of the fused plume ridges (one per petal, +X side / centre)."""
    out = []
    for p in PETALS:
        r = RIDGE_RADIUS * float(p["width"])
        out.append(dict(name=p["name"], root=p["root"], flow=p["flow"], length=float(p["length"]),
                        depth=1.25 * r, hug=-RIDGE_SINK * r, peel=2.0,
                        yaw_rate=float(p.get("yaw", 0.0)) / max(float(p["peel"]), 0.2),
                        radius=r, stop=min(float(p["peel"]) + 0.12, 0.95), side=p["side"]))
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
    for rd, path in zip(ridges, plume_paths(surf, ridges)):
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
_PETAL_PROFILE = locks.leaf_profile(root=0.50, peak=0.46, tip_power=0.90)


def _petal_thickness(q):
    return np.asarray(_PETAL_PROFILE(q)) ** 0.85


def _mirror_dir(v):
    return None if v is None else (-float(v[0]), float(v[1]), float(v[2]))


def petal_specs(bp, lod: int = 0) -> list[locks.LockSpec]:
    """The petal halo: one lock per plume and side."""
    field = body.field(bp)
    jobs: list[dict] = []
    for p in PETALS:
        sides = ["C"] if p["side"] == "C" else ["L", "R"]
        for sd in sides:
            q = dict(p)
            if sd == "R":
                q.update(p.get("right", {}))
            thick = float(q.get("thick", 0.38)) * float(q["width"])
            q.update(sd=sd, thickness=thick, depth=1.3 * thick, hug=-0.8 * thick,
                     yaw_rate=float(q.get("yaw", 0.0)) / max(float(q["peel"]), 0.2))
            if sd == "R":      # walk on the right side of the (symmetric) cloud
                q["root"] = _mirror_dir(q["root"])
                q["flow"] = _mirror_dir(q["flow"])
                q["tip_dir"] = _mirror_dir(q["tip_dir"])
                q["mid_dir"] = _mirror_dir(q.get("mid_dir"))
                q["yaw_rate"] = -q["yaw_rate"]
            jobs.append(q)
    out: list[locks.LockSpec] = []
    for q, path in zip(jobs, plume_paths(field, jobs)):
        pts = common.smooth_polyline(path["points"], 2)
        name = q["name"] if q["sd"] == "C" else f"{q['name']}_{q['sd']}"
        out.append(locks.LockSpec(
            name=name, group="tail_lock", spine=pts, spine_kind="polyline", width=float(q["width"]),
            thickness=q["thickness"], width_profile=_PETAL_PROFILE, thickness_profile=_petal_thickness,
            ridge=0.10, belly=0.42, edge=1.12, up=path["up"], up_mode="track", ring=8,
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
    front = (n[:, 1] < -0.42) & (c[:, 2] > 0.118) & (np.abs(c[:, 0]) < 0.060) & (c[:, 1] < 0.105)
    rim = (n[:, 1] < -0.22) & (c[:, 2] > 0.105) & (np.abs(c[:, 0]) < 0.068) & (c[:, 1] < 0.112) & ~front
    roles[rim] = "mid_blue"
    roles[front] = "deep_blue"
    return roles
