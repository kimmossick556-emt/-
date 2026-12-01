"""Shared building blocks of the ice-squirrel part modules.

Every part module (``body``, ``fur_head``, ``fur_body``, ``tail``, ``ribbons``,
``face``) exposes ``build(bp, lod=0) -> list[Part]``.  A :class:`Part` is one
mesh (a fur lock, a shell decal or the fused base body) plus the bookkeeping
later phases need: group name, palette roles, bone tag and - for locks - the
parametric :class:`petforge.locks.LockSpec` it was generated from.

Conventions: meters, Z up, the creature faces -Y, its left side is +X.

Palette roles
-------------
``Part.color_role`` is the palette role (a key of ``blueprint.PALETTE``) of the
broad visible face.  Locks may also carry ``color_back`` (underside),
``color_tip`` + ``tip_start`` (faces with ``s`` above ``tip_start`` use the tip
role) and the base body carries explicit per-face roles.  :func:`face_roles`
turns all of that into one role name per face for flat palette previews.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Callable, Iterable, Optional, Sequence

import numpy as np

from petforge import curves as cv
from petforge import locks
from petforge.mesh import MeshData, vertex_normals

Vec3 = Sequence[float]

#: Order in which groups are assembled (also the lock-id order).
GROUP_ORDER: tuple[str, ...] = (
    "body", "pad", "eye", "lash", "nose", "mouth",
    "ear", "ear_tuft", "crest", "brow", "cheek",
    "ruff", "body_tuft", "haunch_swirl",
    "tail_curl", "tail_lock", "ribbon",
)


@dataclass
class Part:
    """One mesh of the creature with its tags.

    Attributes
    ----------
    name : unique part name (``_L`` / ``_R`` suffix for mirrored pairs).
    group : part group, one of :data:`GROUP_ORDER`.
    mesh : geometry (a ``LockMesh`` for locks).
    kind : ``"body"`` (fused base surface), ``"lock"`` or ``"shell"`` (decal).
    color_role : palette role of the visible / top face.
    color_back : palette role of lock undersides (``None`` = same as front).
    color_tip : palette role of the lock tip (``None`` = no tip colour).
    tip_start : normalized arc length ``s`` where the tip colour starts.
    bone : free-form bone tag for the rigging phase.
    spec : the ``LockSpec`` of a lock part (regenerates other LODs).
    quad_roles, tri_roles : explicit per-face palette roles (base body).
    """

    name: str
    group: str
    mesh: MeshData
    kind: str = "lock"
    color_role: str = "fur_white"
    color_back: Optional[str] = None
    color_tip: Optional[str] = None
    tip_start: float = 1.0
    bone: Optional[str] = None
    spec: Optional[locks.LockSpec] = None
    quad_roles: Optional[list[str]] = None
    tri_roles: Optional[list[str]] = None
    meta: dict = field(default_factory=dict)

    @property
    def triangle_count(self) -> int:
        return int(self.mesh.triangle_count)


# ---------------------------------------------------------------------------
# small vector helpers
# ---------------------------------------------------------------------------

def unit(v: Vec3) -> np.ndarray:
    """Normalized copy of a 3-vector."""
    a = np.asarray(v, dtype=np.float64).reshape(3)
    n = float(np.linalg.norm(a))
    if n < 1e-12:
        raise ValueError("zero-length vector")
    return a / n


def mirror_x(p: Vec3) -> tuple[float, float, float]:
    """Mirror a point or direction across the X=0 plane."""
    return (-float(p[0]), float(p[1]), float(p[2]))


def smoothstep(x: np.ndarray, lo: float = 0.0, hi: float = 1.0) -> np.ndarray:
    """Hermite step from 0 at ``lo`` to 1 at ``hi``."""
    t = np.clip((np.asarray(x, dtype=np.float64) - lo) / max(hi - lo, 1e-12), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def smooth_polyline(points: np.ndarray, rounds: int = 2, pin_ends: bool = True) -> np.ndarray:
    """Light Laplacian smoothing of a polyline (keeps the end points)."""
    p = np.asarray(points, dtype=np.float64).copy()
    for _ in range(int(rounds)):
        q = p.copy()
        q[1:-1] = 0.25 * p[:-2] + 0.5 * p[1:-1] + 0.25 * p[2:]
        if not pin_ends:
            q[0] = 0.75 * p[0] + 0.25 * p[1]
            q[-1] = 0.75 * p[-1] + 0.25 * p[-2]
        p = q
    return p


# ---------------------------------------------------------------------------
# blueprint lock -> petforge LockSpec
# ---------------------------------------------------------------------------

def lock_spec(lk, name: Optional[str] = None, **overrides) -> locks.LockSpec:
    """Convert one ``blueprint.Lock`` into a ``petforge.locks.LockSpec``.

    The blueprint curl convention ("lift pushes the centre toward the lock's
    ``up`` side") is translated to petforge's ("lift is along ``plane_normal``").
    ``overrides`` replace any ``LockSpec`` field; ``meta`` entries are merged.
    """
    curl = None
    if lk.curl is not None:
        c = lk.curl
        sign = 1.0 if float(np.dot(c.plane_normal, lk.up)) >= 0.0 else -1.0
        curl = locks.Curl(turns=c.turns, start_radius=c.start_radius, end_radius=c.end_radius,
                          plane_normal=tuple(c.plane_normal), lift=sign * c.lift, fill=c.fill,
                          mode="flat")
    meta = {"color_back": lk.color_back, "side": lk.side, "note": lk.note}
    meta.update(overrides.pop("meta", {}))
    fields = dict(
        name=name or lk.name, spine=np.asarray(lk.spine, dtype=np.float64), width=lk.width,
        thickness=lk.thickness, group=lk.group, width_profile=lk.profile, up=tuple(lk.up),
        curl=curl, ribbon=lk.ribbon, color_role=lk.color_front, bone=lk.bone, meta=meta,
    )
    fields.update(overrides)
    return locks.LockSpec(**fields)


def mirror_pair(spec: locks.LockSpec) -> list[locks.LockSpec]:
    """``[left, right]`` for a spec modelled on the creature's left (+X).

    The left copy gets the suffix ``_L``; the right one is the exact mirror
    image (``petforge.locks.mirror_spec``) named ``_R``.
    """
    base = spec.name[:-2] if spec.name.endswith(("_L", "_R")) else spec.name
    left = spec.replace(name=base + "_L", meta={**spec.meta, "side": "L"})
    right = locks.mirror_spec(left, name=base + "_R")
    right = right.replace(meta={**right.meta, "side": "R"})
    return [left, right]


def specs_from_blueprint(defs: Iterable, **overrides) -> list[locks.LockSpec]:
    """Lock specs for blueprint definitions; ``mirror=True`` ones become L/R pairs."""
    out: list[locks.LockSpec] = []
    for lk in defs:
        spec = lock_spec(lk, **{k: (dict(v) if isinstance(v, dict) else v) for k, v in overrides.items()})
        if lk.mirror:
            out.extend(mirror_pair(spec))
        else:
            out.append(spec)
    return out


def lock_parts(specs: Sequence[locks.LockSpec], lod: int = 0) -> list[Part]:
    """Build lock meshes for ``specs`` and wrap them as parts.

    Lock ids are provisional here (list order); ``assemble`` renumbers them
    over the whole creature.
    """
    parts: list[Part] = []
    for i, spec in enumerate(specs):
        mesh = locks.build_lock(spec, lod=lod, lock_id=i)
        parts.append(Part(
            name=spec.name, group=spec.group, mesh=mesh, kind="lock",
            color_role=spec.color_role, color_back=spec.meta.get("color_back"),
            color_tip=spec.meta.get("color_tip"), tip_start=float(spec.meta.get("tip_start", 1.0)),
            bone=spec.bone, spec=spec, meta=dict(spec.meta),
        ))
    return parts


# ---------------------------------------------------------------------------
# surface helpers (locks that grow out of / lie on the base body)
# ---------------------------------------------------------------------------

def bury_root(spec: locks.LockSpec, body, depth: Optional[float] = None,
              max_shift: float = 0.03) -> locks.LockSpec:
    """Move the root control point of a lock below the body surface.

    The first spine point is pushed along the inward surface normal until it
    lies ``depth`` meters inside ``body`` (default: 30 % of the lock width, at
    least 2 mm), so the root cap is never visible and no gap can open.  Roots
    that are already deeper are left alone.
    """
    if depth is None:
        depth = max(0.3 * float(spec.width), 0.002)
    sp = np.array(spec.spine, dtype=np.float64)
    p = sp[0].copy()
    d = float(body(p[None])[0])
    if d <= -depth:
        return spec
    for _ in range(6):
        g = body.gradient(p[None])[0]
        gn = float(np.linalg.norm(g))
        if gn < 1e-9:
            break
        step = (d + depth) / gn
        p = p - np.clip(step, -max_shift, max_shift) * g / gn
        d = float(body(p[None])[0])
        if abs(d + depth) < 2e-4:
            break
    if float(np.linalg.norm(p - sp[0])) > max_shift:
        p = sp[0] + (p - sp[0]) * max_shift / float(np.linalg.norm(p - sp[0]))
    sp[0] = p
    return spec.replace(spine=sp)


def hug(points: np.ndarray, body, offset: float | np.ndarray = 0.004, *, samples: int = 49,
        smooth: int = 3, only_inside: bool = False) -> np.ndarray:
    """Drape a guide curve over the body surface.

    ``points`` are Catmull-Rom control points (or a dense polyline with more
    than 16 points).  The curve is resampled to ``samples`` points and every
    point is moved along the SDF gradient until it floats ``offset`` meters
    above the surface (``offset`` may be one value per sample: e.g. growing
    toward the tip so the tip lifts off).  ``only_inside=True`` only pushes out
    points that are closer than ``offset`` and leaves the rest where they are.
    The result is a smooth polyline for ``LockSpec(spine_kind="polyline")``.
    """
    p = np.asarray(points, dtype=np.float64)
    dense = p if len(p) > 16 else cv.catmull_rom(p, 24)
    dense = cv.resample(dense, int(samples))
    off = np.broadcast_to(np.asarray(offset, dtype=np.float64), (len(dense),)).copy()
    q = dense.copy()
    for _ in range(4):
        d = body(q)
        g = body.gradient(q)
        gn = np.maximum(np.linalg.norm(g, axis=1), 1e-9)
        delta = off - d
        if only_inside:
            delta = np.maximum(delta, 0.0)
        q = q + (np.clip(delta, -0.02, 0.02) / gn)[:, None] * g / gn[:, None]
    return smooth_polyline(q, smooth) if smooth > 0 else q


def surface_normal_hint(body) -> Callable[[np.ndarray], np.ndarray]:
    """Up-hint callable: the lock's top face follows the body's outward normal."""
    def hint(points: np.ndarray) -> np.ndarray:
        return body.gradient(np.asarray(points, dtype=np.float64))
    return hint


# ---------------------------------------------------------------------------
# lobe coordinates: directions and paths on an ellipsoid lobe of the body
# ---------------------------------------------------------------------------

def polar_dir(phi_deg: float, lam_deg: float = 0.0) -> np.ndarray:
    """Unit direction from two angles (degrees).

    ``phi`` runs in the sagittal (YZ) plane from the front over the top to the
    back: 0 = forward (-Y), 90 = up (+Z), 180 = backward (+Y), 270 = down.
    ``lam`` tilts the direction sideways toward the creature's left (+X).
    """
    phi, lam = math.radians(phi_deg), math.radians(lam_deg)
    return np.array([math.sin(lam), -math.cos(phi) * math.cos(lam), math.sin(phi) * math.cos(lam)])


def ellipsoid_point(center: Vec3, radii: Vec3, direction: Vec3) -> np.ndarray:
    """Point where the ray from ``center`` along ``direction`` leaves an
    axis-aligned ellipsoid with the given ``radii``."""
    d = unit(direction)
    r = np.asarray(radii, dtype=np.float64)
    t = 1.0 / math.sqrt(float(np.sum((d / r) ** 2)))
    return np.asarray(center, dtype=np.float64) + t * d


def lobe_path(center: Vec3, radii: Vec3, angles: Sequence[Sequence[float]]) -> np.ndarray:
    """Control points on an ellipsoid lobe from ``(phi, lam)`` pairs (see
    :func:`polar_dir`).  An optional third value scales the radius (1.1 = 10 %
    outside the lobe)."""
    pts = []
    c = np.asarray(center, dtype=np.float64)
    for a in angles:
        p = ellipsoid_point(c, radii, polar_dir(a[0], a[1]))
        if len(a) > 2:
            p = c + (p - c) * float(a[2])
        pts.append(p)
    return np.asarray(pts)


def draped_lock(name: str, ctrl: np.ndarray, body, *, width: float, thickness: Optional[float] = None,
                offset: float = 0.002, tip_lift: float = 0.0, lift_start: float = 0.55,
                lift_power: float = 1.5, root_depth: Optional[float] = None, root_len: float = 0.14,
                samples: int = 41, smooth: int = 3, free: bool = False, **fields) -> locks.LockSpec:
    """Lock that lies on the body surface like a big feather or brush stroke.

    ``ctrl`` are rough control points (root first) near the surface.  The spine
    is draped over ``body``: buried ``root_depth`` meters at the root, floating
    ``offset`` meters above the surface along its length and lifting off by an
    extra ``tip_lift`` toward the tip (from ``lift_start`` on).  The flat top
    face follows the surface normal, so neighbouring locks overlap like petals.

    ``free=True`` keeps the control curve where it is and only pushes out the
    stretches that dip closer than ``offset`` to the surface (tufts whose tips
    are given explicitly and stick out); the root is still buried.
    """
    if thickness is None:
        thickness = 0.3 * width
    if root_depth is None:
        root_depth = max(0.5 * thickness, 0.002)
    p = np.asarray(ctrl, dtype=np.float64)
    dense = p if len(p) > 16 else cv.catmull_rom(p, 24)
    dense = cv.resample(dense, int(samples))
    s = cv.cumulative_length(dense)
    s = s / max(float(s[-1]), 1e-12)
    off = offset + tip_lift * smoothstep(s, lift_start, 1.0) ** lift_power
    w_root = smoothstep(s, 0.0, root_len)
    off = -root_depth * (1.0 - w_root) + off * w_root
    if free:
        spine = hug(dense, body, np.where(w_root < 1.0, -1.0, off), samples=int(samples), smooth=0,
                    only_inside=True)
        # bury the root stretch: blend toward the fully draped (buried) curve
        buried = hug(dense, body, off, samples=int(samples), smooth=0)
        spine = buried * (1.0 - w_root)[:, None] + spine * w_root[:, None]
        spine = smooth_polyline(spine, smooth)
    else:
        spine = hug(dense, body, off, samples=int(samples), smooth=smooth)
    fields.setdefault("up", surface_normal_hint(body))
    fields.setdefault("up_mode", "track")
    return locks.LockSpec(name=name, spine=spine, spine_kind="polyline", width=width,
                          thickness=thickness, **fields)


def spiral_lock(name: str, body, center: Vec3, radii: Vec3, axis: Vec3, *,
                up_ref: Vec3 = (0.0, 0.0, 1.0), psi_start_deg: float = -90.0, turns: float = 2.2,
                alpha_start_deg: float = 78.0, decay: float = 0.36, clockwise: bool = True,
                fill: float = 0.92, max_width: float = 0.05, thickness_ratio: float = 0.42,
                offset: float = 0.0015, center_lift: float = 0.003, root_depth: float = 0.006,
                root_turn: float = 0.3, tip_turn: float = 0.4, samples_per_turn: int = 44,
                lead: Optional[np.ndarray] = None, **fields) -> locks.LockSpec:
    """Plume that winds into a flat spiral curl on the face of a ball lobe.

    The curl is a logarithmic spiral in *angular* coordinates around ``axis``
    (the outward direction of the lobe face that shows the spiral): the spine
    sits ``alpha`` degrees away from the axis, starting at ``alpha_start_deg``
    and shrinking by the factor ``decay`` per turn, for ``turns`` revolutions.
    ``psi`` is the position around the axis, measured from ``up_ref`` and
    increasing clockwise when seen from outside (``clockwise=True``).  The band
    is as wide as the gap to the next inner turn (times ``fill``), capped at
    ``max_width``, so the turns nest like a cinnamon roll; it is draped on the
    fused body surface and its flat face follows the surface normal.  ``lead``
    are optional control points of a lead-in stroke before the spiral.
    """
    a = unit(axis)
    c = np.asarray(center, dtype=np.float64)
    e_up = np.asarray(up_ref, dtype=np.float64)
    e_up = unit(e_up - np.dot(e_up, a) * a)
    e_cw = np.cross(e_up, a) * (1.0 if clockwise else -1.0)
    total = 2.0 * math.pi * float(turns)
    n = max(int(samples_per_turn * turns), 16) + 1
    theta = np.linspace(0.0, total, n)
    alpha = math.radians(alpha_start_deg) * decay ** (theta / (2.0 * math.pi))
    psi = math.radians(psi_start_deg) + theta
    d = (np.cos(alpha)[:, None] * a
         + np.sin(alpha)[:, None] * (np.cos(psi)[:, None] * e_up + np.sin(psi)[:, None] * e_cw))
    r = np.asarray(radii, dtype=np.float64)
    rho = 1.0 / np.sqrt(np.sum((d / r) ** 2, axis=1))
    pts = c + rho[:, None] * d
    # band half-width: fills the gap to the neighbouring turns
    half = fill * alpha * (1.0 - decay) / (1.0 + decay) * rho
    half = np.minimum(half, 0.5 * max_width)
    x = np.clip((theta - (total - 2.0 * math.pi * tip_turn)) / (2.0 * math.pi * tip_turn), 0.0, 1.0)
    half *= np.sqrt(np.maximum(1.0 - x * x, 0.0))
    off = offset + center_lift * (1.0 - alpha / alpha[0])
    if lead is None:
        # the spiral itself starts at the buried root
        ramp = smoothstep(theta, 0.0, 2.0 * math.pi * root_turn)
        half *= 0.45 + 0.55 * ramp
        w_root = smoothstep(theta, 0.0, 2.0 * math.pi * root_turn * 0.6)
        off = -root_depth * (1.0 - w_root) + off * w_root
    else:
        # lead-in stroke: buried root -> joins the first spiral point smoothly
        lead = np.asarray(lead, dtype=np.float64).reshape(-1, 3)
        dense = cv.catmull_rom(np.concatenate([lead, pts[[0, 3, 6]]], axis=0), 24)
        cut = int(np.argmin(np.linalg.norm(dense - pts[0], axis=1)))
        k = max(8, int(round(cv.curve_length(dense[: cut + 1]) / max(cv.curve_length(pts[:9]) / 8.0, 1e-6))))
        lead_pts = cv.resample(dense[: cut + 1], k + 1)[:-1]
        u = np.linspace(0.0, 1.0, k, endpoint=False)
        pts = np.concatenate([lead_pts, pts], axis=0)
        half = np.concatenate([half[0] * (0.45 + 0.55 * smoothstep(u, 0.0, 0.8)), half])
        w_root = smoothstep(u, 0.0, 0.45)
        off = np.concatenate([-root_depth * (1.0 - w_root) + offset * w_root, off])
    spine = hug(pts, body, off, samples=len(pts), smooth=2)
    cum = cv.cumulative_length(spine)
    s = cum / max(float(cum[-1]), 1e-12)
    width = 2.0 * float(half.max())
    prof = np.clip(2.0 * half / width, 0.0, 1.0)

    def profile(q: np.ndarray, _s=s, _p=prof) -> np.ndarray:
        return np.interp(np.asarray(q, dtype=np.float64), _s, _p)

    fields.setdefault("up", surface_normal_hint(body))
    fields.setdefault("up_mode", "track")
    fields.setdefault("ridge", 0.05)
    fields.setdefault("belly", 0.35)
    fields.setdefault("edge", 1.15)
    meta = dict(fields.pop("meta", {}))
    meta.update({"curl_center": tuple(float(v) for v in ellipsoid_point(c, radii, a)),
                 "curl_axis": tuple(float(v) for v in a), "curl_turns": float(turns)})
    return locks.LockSpec(name=name, spine=spine, spine_kind="polyline", width=width,
                          thickness=thickness_ratio * width, width_profile=profile,
                          tip="point", meta=meta, **fields)


def roots_report(parts: Sequence[Part], body, tol: float = 0.0005) -> list[tuple[str, float]]:
    """Locks whose root centre is NOT inside the body: ``[(name, distance), ...]``.

    Ribbons are skipped (they float on purpose).
    """
    bad = []
    for p in parts:
        if p.kind != "lock" or p.group == "ribbon" or getattr(p.mesh, "spine", None) is None:
            continue
        if p.meta.get("floating"):
            continue
        d = float(body(np.asarray(p.mesh.spine[0])[None])[0])
        if d > tol:
            bad.append((p.name, d))
    return bad


# ---------------------------------------------------------------------------
# shell decals (eyes, nose, paw pads): thin patches conforming to the body
# ---------------------------------------------------------------------------

def ellipse_outline(a: float, b: float, n: int = 28, center: Sequence[float] = (0.0, 0.0),
                    rot_deg: float = 0.0) -> np.ndarray:
    """Closed ellipse outline ``(n, 2)``, counter-clockwise, semi-axes ``a``, ``b``."""
    t = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False)
    x, y = a * np.cos(t), b * np.sin(t)
    r = math.radians(rot_deg)
    return np.stack([x * math.cos(r) - y * math.sin(r) + center[0],
                     x * math.sin(r) + y * math.cos(r) + center[1]], axis=1)


def ray_polygon_radius(origin: Sequence[float], angles: np.ndarray, polygon: np.ndarray) -> np.ndarray:
    """Distance from ``origin`` to a closed 2D polygon along rays at ``angles`` (radians).

    The origin must be inside the polygon (star-shaped as seen from it).
    Rays that miss return 0.
    """
    o = np.asarray(origin, dtype=np.float64)
    a = np.asarray(polygon, dtype=np.float64) - o
    b = np.roll(a, -1, axis=0)
    d = np.stack([np.cos(angles), np.sin(angles)], axis=1)            # (R, 2)
    e = b - a                                                         # (E, 2)
    # solve o + t d = a + u e  for every ray / edge pair
    den = d[:, None, 0] * e[None, :, 1] - d[:, None, 1] * e[None, :, 0]
    den = np.where(np.abs(den) < 1e-15, 1e-15, den)
    t = (a[None, :, 0] * e[None, :, 1] - a[None, :, 1] * e[None, :, 0]) / den
    u = (a[None, :, 0] * d[:, None, 1] - a[None, :, 1] * d[:, None, 0]) / den
    ok = (t > 0.0) & (u >= -1e-9) & (u <= 1.0 + 1e-9)
    t = np.where(ok, t, np.inf)
    r = t.min(axis=1)
    return np.where(np.isfinite(r), r, 0.0)


def clip_outline(outline: np.ndarray, clip: np.ndarray, origin: Sequence[float], n: int = 32) -> np.ndarray:
    """Radial intersection of two closed outlines as seen from ``origin`` (inside both)."""
    ang = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False)
    r = np.minimum(ray_polygon_radius(origin, ang, outline), ray_polygon_radius(origin, ang, clip))
    o = np.asarray(origin, dtype=np.float64)
    return o + r[:, None] * np.stack([np.cos(ang), np.sin(ang)], axis=1)


def decal(body, center: Vec3, normal: Vec3, up: Vec3, outline: np.ndarray, *, rings: int = 3,
          offset: float = 0.0006, dome: float = 0.0, origin_uv: Optional[Sequence[float]] = None,
          standoff: float = 0.03) -> MeshData:
    """Thin shell patch that conforms to the body surface.

    A 2D ``outline`` ((K, 2) meters, counter-clockwise, in the decal plane with
    +u = ``normal x up`` ... i.e. u to the viewer's right when looking at the
    surface from outside, +v = ``up``) is filled with concentric rings and shot
    onto ``body`` along ``-normal``; vertices then float ``offset`` meters above
    the surface (plus ``dome`` at the centre, falling to zero at the rim).  The
    outermost ring is pushed slightly below the surface so the patch has no
    visible open edge.  Returns outward-facing quads plus a centre fan.
    """
    c = np.asarray(center, dtype=np.float64)
    n = unit(normal)
    v_ax = np.asarray(up, dtype=np.float64)
    v_ax = unit(v_ax - np.dot(v_ax, n) * n)
    u_ax = np.cross(v_ax, n)            # viewer-right when looking along -n
    poly = np.asarray(outline, dtype=np.float64)
    k = len(poly)
    o2 = poly.mean(axis=0) if origin_uv is None else np.asarray(origin_uv, dtype=np.float64)
    rings = max(int(rings), 1)
    uv = [o2[None]]
    lift = [np.array([offset + dome])]
    for r in range(1, rings + 1):
        f = r / rings
        uv.append(o2 + (poly - o2) * f)
        h = offset + dome * (1.0 - f * f)
        lift.append(np.full(k, -0.6 * offset if r == rings else h))
    uv = np.concatenate(uv, axis=0)
    lift = np.concatenate(lift)
    origins = c + uv[:, :1] * u_ax + uv[:, 1:2] * v_ax + standoff * n
    hits, ok = body.raycast(origins, -n, max_distance=2.5 * standoff)
    # rays that miss (outline hangs over an edge) fall back to the decal plane
    hits = np.where(ok[:, None], hits, origins - standoff * n)
    nrm = body.normal(hits)
    verts = hits + lift[:, None] * nrm
    tris = [[0, 1 + j, 1 + (j + 1) % k] for j in range(k)]
    quads = []
    for r in range(1, rings):
        a0, b0 = 1 + (r - 1) * k, 1 + r * k
        for j in range(k):
            j1 = (j + 1) % k
            quads.append([a0 + j, b0 + j, b0 + j1, a0 + j1])
    mesh = MeshData(vertices=verts, quads=np.asarray(quads, dtype=np.int32).reshape(-1, 4),
                    tris=np.asarray(tris, dtype=np.int32))
    # make sure the winding faces outward (along +normal)
    fn = vertex_normals(mesh.vertices, mesh.triangles())
    if float(np.mean(fn @ n)) < 0.0:
        mesh.quads = mesh.quads[:, ::-1].copy()
        mesh.tris = mesh.tris[:, ::-1].copy()
    mesh.compute_normals()
    return mesh


# ---------------------------------------------------------------------------
# palette roles per face
# ---------------------------------------------------------------------------

def face_roles(part: Part) -> tuple[list[str], list[str]]:
    """Palette role of every quad and every triangle of a part.

    Locks: the underside (``side`` attribute below -0.25 on average) takes
    ``color_back``; faces whose mean ``s`` exceeds ``tip_start`` take
    ``color_tip``; everything else ``color_role``.  Parts with explicit
    ``quad_roles`` / ``tri_roles`` (the base body) return those.
    """
    m = part.mesh
    if part.quad_roles is not None or part.tri_roles is not None:
        return list(part.quad_roles or []), list(part.tri_roles or [])

    def roles(faces: np.ndarray) -> list[str]:
        out = np.full(len(faces), part.color_role, dtype=object)
        if len(faces) == 0:
            return list(out)
        if part.kind == "lock" and "side" in m.attrs:
            side = m.attrs["side"][faces].mean(axis=1)
            s = m.attrs["s"][faces].mean(axis=1)
            if part.color_tip and part.tip_start < 1.0:
                out[s >= part.tip_start] = part.color_tip
            if part.color_back:
                out[side < -0.25] = part.color_back
        return list(out)

    return roles(m.quads), roles(m.tris)
