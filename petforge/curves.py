"""petforge.curves - 3D curve utilities (numpy only, no Blender).

A *curve* in this module is simply a polyline: an ``(N, 3)`` float array of
points in meters.  Splines are evaluated to dense polylines and everything
else (arc-length resampling, tangents, frames, spirals) works on polylines.

Conventions
-----------
* Units are meters, angles are radians unless a parameter name ends in
  ``_deg``.
* Blender axes: Z up, the creature faces -Y, its left side is +X.
* A frame along a curve is ``(T, N, B)`` with ``B = T x N`` (right handed).
  For locks, ``N`` is the normal of the flat *top* face and ``B`` is the width
  direction.

Quick examples
--------------
>>> import numpy as np
>>> from petforge import curves as cv
>>> spine = cv.catmull_rom([(0, 0, 0), (0, 0.05, 0.03), (0, 0.1, 0.03)])
>>> spine = cv.append_spiral(spine, turns=1.5, start_radius=0.03, end_radius=0.006,
...                          plane_normal=(1, 0, 0))
>>> fr = cv.frames(spine, up=(0, 0, 1))          # rotation-minimizing frames
>>> fr.normals.shape == spine.shape
True
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable, Sequence, Union

import numpy as np

__all__ = [
    "Frames",
    "SpiralArm",
    "as_points",
    "normalize",
    "make_rng",
    "cumulative_length",
    "curve_length",
    "cubic_bezier",
    "bezier_spline",
    "catmull_rom",
    "sample_at",
    "resample",
    "tangents",
    "turning_angles",
    "curvature",
    "rotate_about_axis",
    "rmf_normals",
    "frames",
    "line",
    "arc",
    "arc_from",
    "bent_spine",
    "s_curve",
    "spiral_arm",
    "append_spiral",
    "offset_curve",
    "jitter_points",
    "jitter_values",
    "transform_points",
    "mirror_points_x",
    "basis_matrix",
    "place_matrix",
    "rotation_matrix",
]

Vec3 = Union[Sequence[float], np.ndarray]
UpHint = Union[None, Sequence[float], np.ndarray, Callable[[np.ndarray], np.ndarray]]

_EPS = 1e-12


# ---------------------------------------------------------------------------
# basics
# ---------------------------------------------------------------------------

def as_points(points: Vec3) -> np.ndarray:
    """Convert input to a contiguous ``(N, 3)`` float64 array (N >= 1)."""
    p = np.ascontiguousarray(points, dtype=np.float64)
    if p.ndim == 1 and p.size == 3:
        p = p.reshape(1, 3)
    if p.ndim != 2 or p.shape[1] != 3:
        raise ValueError(f"expected an (N, 3) array of points, got shape {p.shape}")
    if not np.all(np.isfinite(p)):
        raise ValueError("curve points contain NaN or infinity")
    return p


def normalize(v: np.ndarray, eps: float = _EPS) -> np.ndarray:
    """Normalize vectors along the last axis; zero vectors stay zero."""
    v = np.asarray(v, dtype=np.float64)
    n = np.linalg.norm(v, axis=-1, keepdims=True)
    return v / np.maximum(n, eps)


def _unit(v: Vec3, what: str = "vector") -> np.ndarray:
    a = np.asarray(v, dtype=np.float64).reshape(3)
    n = float(np.linalg.norm(a))
    if n < _EPS:
        raise ValueError(f"{what} must be non-zero")
    return a / n


def _perpendicular(v: np.ndarray) -> np.ndarray:
    """Any unit vector perpendicular to unit vector ``v`` (deterministic)."""
    axis = np.zeros(3)
    axis[int(np.argmin(np.abs(v)))] = 1.0
    p = np.cross(v, axis)
    return p / np.linalg.norm(p)


def make_rng(seed: int | np.random.Generator | None) -> np.random.Generator:
    """Seeded random generator (``numpy.random.default_rng``).

    Passing an existing generator returns it unchanged, so helpers can share
    one stream.  ``None`` means seed 0: toolkit output is always deterministic.
    """
    if isinstance(seed, np.random.Generator):
        return seed
    return np.random.default_rng(0 if seed is None else int(seed))


def cumulative_length(points: Vec3) -> np.ndarray:
    """Cumulative arc length at each polyline point, ``(N,)``, starting at 0."""
    p = as_points(points)
    if len(p) < 2:
        return np.zeros(len(p))
    seg = np.linalg.norm(np.diff(p, axis=0), axis=1)
    return np.concatenate([[0.0], np.cumsum(seg)])


def curve_length(points: Vec3) -> float:
    """Total polyline length in meters."""
    return float(cumulative_length(points)[-1])


# ---------------------------------------------------------------------------
# splines
# ---------------------------------------------------------------------------

def cubic_bezier(p0: Vec3, p1: Vec3, p2: Vec3, p3: Vec3, t: np.ndarray) -> np.ndarray:
    """Evaluate one cubic Bezier segment at parameters ``t`` -> ``(len(t), 3)``."""
    t = np.asarray(t, dtype=np.float64).reshape(-1, 1)
    p0, p1, p2, p3 = (np.asarray(q, dtype=np.float64).reshape(1, 3) for q in (p0, p1, p2, p3))
    mt = 1.0 - t
    return mt ** 3 * p0 + 3.0 * mt ** 2 * t * p1 + 3.0 * mt * t ** 2 * p2 + t ** 3 * p3


def bezier_spline(control_points: Vec3, samples_per_segment: int = 24) -> np.ndarray:
    """Piecewise cubic Bezier through ``3k + 1`` control points -> dense polyline.

    Control points are ``[P0, H0a, H1b, P1, H1a, H2b, P2, ...]``: every third
    point lies on the curve, the two in between are handles.
    """
    cp = as_points(control_points)
    if len(cp) < 4 or (len(cp) - 1) % 3 != 0:
        raise ValueError(
            f"bezier_spline needs 3k+1 control points (4, 7, 10, ...), got {len(cp)}"
        )
    n = max(int(samples_per_segment), 2)
    t = np.linspace(0.0, 1.0, n + 1)
    out = []
    for i in range(0, len(cp) - 1, 3):
        seg = cubic_bezier(cp[i], cp[i + 1], cp[i + 2], cp[i + 3], t)
        out.append(seg if i == 0 else seg[1:])
    return np.concatenate(out, axis=0)


def catmull_rom(
    points: Vec3,
    samples_per_segment: int = 24,
    alpha: float = 0.5,
    closed: bool = False,
) -> np.ndarray:
    """Catmull-Rom spline through all ``points`` -> dense polyline.

    ``alpha`` = 0.5 gives the centripetal variant (no cusps or loops, the
    default), 0 the uniform and 1 the chordal variant.  With two points the
    result is a straight line.  The polyline passes exactly through every
    control point; open curves have ``(K - 1) * samples_per_segment + 1``
    points.
    """
    p = as_points(points)
    k = len(p)
    if k < 2:
        raise ValueError("catmull_rom needs at least 2 points")
    n = max(int(samples_per_segment), 1)
    if closed:
        ext = np.concatenate([p[-1:], p, p[:2]], axis=0)
        n_seg = k
    else:
        first = 2.0 * p[0] - p[1]
        last = 2.0 * p[-1] - p[-2]
        ext = np.concatenate([first[None], p, last[None]], axis=0)
        n_seg = k - 1
    u = np.linspace(0.0, 1.0, n + 1)[:-1]
    out = []
    for i in range(n_seg):
        p0, p1, p2, p3 = ext[i], ext[i + 1], ext[i + 2], ext[i + 3]
        t0 = 0.0
        t1 = t0 + max(float(np.linalg.norm(p1 - p0)) ** alpha, 1e-9)
        t2 = t1 + max(float(np.linalg.norm(p2 - p1)) ** alpha, 1e-9)
        t3 = t2 + max(float(np.linalg.norm(p3 - p2)) ** alpha, 1e-9)
        t = (t1 + (t2 - t1) * u)[:, None]
        a1 = (t1 - t) / (t1 - t0) * p0 + (t - t0) / (t1 - t0) * p1
        a2 = (t2 - t) / (t2 - t1) * p1 + (t - t1) / (t2 - t1) * p2
        a3 = (t3 - t) / (t3 - t2) * p2 + (t - t2) / (t3 - t2) * p3
        b1 = (t2 - t) / (t2 - t0) * a1 + (t - t0) / (t2 - t0) * a2
        b2 = (t3 - t) / (t3 - t1) * a2 + (t - t1) / (t3 - t1) * a3
        out.append((t2 - t) / (t2 - t1) * b1 + (t - t1) / (t2 - t1) * b2)
    end = p[0] if closed else p[-1]
    out.append(end[None])
    return np.concatenate(out, axis=0)


# ---------------------------------------------------------------------------
# sampling
# ---------------------------------------------------------------------------

def sample_at(points: Vec3, u: np.ndarray) -> np.ndarray:
    """Points at normalized arc-length parameters ``u`` in [0, 1] (linear interp)."""
    p = as_points(points)
    u = np.clip(np.asarray(u, dtype=np.float64).reshape(-1), 0.0, 1.0)
    if len(p) == 1:
        return np.repeat(p, len(u), axis=0)
    cum = cumulative_length(p)
    total = cum[-1]
    if total < _EPS:
        return np.repeat(p[:1], len(u), axis=0)
    d = u * total
    return np.stack([np.interp(d, cum, p[:, k]) for k in range(3)], axis=1)


def resample(points: Vec3, n: int) -> np.ndarray:
    """Resample a polyline to ``n`` points uniformly spaced in arc length."""
    if n < 2:
        raise ValueError("resample needs n >= 2")
    return sample_at(points, np.linspace(0.0, 1.0, int(n)))


def tangents(points: Vec3) -> np.ndarray:
    """Unit tangents ``(N, 3)``: central differences inside, second-order
    one-sided estimates at the two ends."""
    p = as_points(points)
    n = len(p)
    if n < 2:
        raise ValueError("tangents need at least 2 points")
    t = np.empty_like(p)
    t[0] = p[1] - p[0]
    t[-1] = p[-1] - p[-2]
    if n > 2:
        # average of the two unit segment directions: exact for circles
        d = normalize(np.diff(p, axis=0))
        t[1:-1] = d[:-1] + d[1:]
        # ends: extrapolate the segment direction by half a step (second order)
        t[0] = 1.5 * d[0] - 0.5 * d[1]
        t[-1] = 1.5 * d[-1] - 0.5 * d[-2]
    t = normalize(t)
    # repair degenerate tangents (duplicate points) by copying a neighbour
    bad = np.linalg.norm(t, axis=1) < 0.5
    if np.any(bad):
        good = np.flatnonzero(~bad)
        if len(good) == 0:
            raise ValueError("curve is degenerate (all points coincide)")
        idx = np.arange(n)
        nearest = good[np.argmin(np.abs(idx[:, None] - good[None, :]), axis=1)]
        t = t[nearest]
    return t


def turning_angles(points: Vec3) -> np.ndarray:
    """Turning angle (radians, >= 0) at each polyline vertex; 0 at both ends."""
    p = as_points(points)
    out = np.zeros(len(p))
    if len(p) > 2:
        d = normalize(np.diff(p, axis=0))
        cosang = np.clip(np.einsum("ij,ij->i", d[:-1], d[1:]), -1.0, 1.0)
        sinang = np.linalg.norm(np.cross(d[:-1], d[1:]), axis=1)
        out[1:-1] = np.arctan2(sinang, cosang)
    return out


def curvature(points: Vec3) -> np.ndarray:
    """Discrete curvature (1/m) at each polyline vertex (end values copied)."""
    p = as_points(points)
    if len(p) < 3:
        return np.zeros(len(p))
    seg = np.linalg.norm(np.diff(p, axis=0), axis=1)
    ang = turning_angles(p)
    k = np.zeros(len(p))
    k[1:-1] = ang[1:-1] / np.maximum(0.5 * (seg[:-1] + seg[1:]), _EPS)
    k[0] = k[1]
    k[-1] = k[-2]
    return k


# ---------------------------------------------------------------------------
# frames
# ---------------------------------------------------------------------------

def rotate_about_axis(v: np.ndarray, axis: np.ndarray, angle: np.ndarray | float) -> np.ndarray:
    """Rotate vectors ``v`` about unit ``axis`` by ``angle`` (Rodrigues, broadcasts)."""
    v = np.asarray(v, dtype=np.float64)
    axis = np.asarray(axis, dtype=np.float64)
    a = np.asarray(angle, dtype=np.float64)[..., None]
    c, s = np.cos(a), np.sin(a)
    return v * c + np.cross(axis, v) * s + axis * np.sum(axis * v, axis=-1, keepdims=True) * (1.0 - c)


def rotation_matrix(axis: Vec3, angle: float) -> np.ndarray:
    """3x3 rotation matrix for a right-handed rotation of ``angle`` rad about ``axis``."""
    a = _unit(axis, "rotation axis")
    x, y, z = a
    c, s = math.cos(angle), math.sin(angle)
    k = 1.0 - c
    return np.array(
        [
            [c + x * x * k, x * y * k - z * s, x * z * k + y * s],
            [y * x * k + z * s, c + y * y * k, y * z * k - x * s],
            [z * x * k - y * s, z * y * k + x * s, c + z * z * k],
        ]
    )


def rmf_normals(points: np.ndarray, tans: np.ndarray, n0: Vec3) -> np.ndarray:
    """Rotation-minimizing normals by the double-reflection method.

    ``n0`` is the start normal (it is made perpendicular to the first tangent).
    Returns unit normals ``(N, 3)`` perpendicular to ``tans``.
    Reference: Wang, Juettler, Zheng, Liu, "Computation of Rotation Minimizing
    Frames", ACM TOG 2008.
    """
    p = np.asarray(points, dtype=np.float64)
    t = np.asarray(tans, dtype=np.float64)
    n = len(p)
    r0 = np.asarray(n0, dtype=np.float64).reshape(3)
    r0 = r0 - np.dot(r0, t[0]) * t[0]
    ln = np.linalg.norm(r0)
    r0 = _perpendicular(t[0]) if ln < 1e-9 else r0 / ln
    pl = p.tolist()
    tl = t.tolist()
    out = [None] * n
    rx, ry, rz = float(r0[0]), float(r0[1]), float(r0[2])
    out[0] = (rx, ry, rz)
    for i in range(n - 1):
        ax, ay, az = pl[i]
        bx, by, bz = pl[i + 1]
        v1x, v1y, v1z = bx - ax, by - ay, bz - az
        c1 = v1x * v1x + v1y * v1y + v1z * v1z
        if c1 > 1e-30:
            tix, tiy, tiz = tl[i]
            k = 2.0 / c1 * (v1x * rx + v1y * ry + v1z * rz)
            lx, ly, lz = rx - k * v1x, ry - k * v1y, rz - k * v1z
            k = 2.0 / c1 * (v1x * tix + v1y * tiy + v1z * tiz)
            ux, uy, uz = tix - k * v1x, tiy - k * v1y, tiz - k * v1z
            tjx, tjy, tjz = tl[i + 1]
            v2x, v2y, v2z = tjx - ux, tjy - uy, tjz - uz
            c2 = v2x * v2x + v2y * v2y + v2z * v2z
            if c2 > 1e-30:
                k = 2.0 / c2 * (v2x * lx + v2y * ly + v2z * lz)
                rx, ry, rz = lx - k * v2x, ly - k * v2y, lz - k * v2z
            else:
                rx, ry, rz = lx, ly, lz
        out[i + 1] = (rx, ry, rz)
    nrm = np.asarray(out, dtype=np.float64)
    nrm = nrm - np.einsum("ij,ij->i", nrm, t)[:, None] * t
    return normalize(nrm)


@dataclass
class Frames:
    """Orthonormal frames along a polyline.

    ``binormals = tangents x normals``.  For locks, ``normals`` is the normal
    of the flat top face and ``binormals`` the width direction.
    """

    points: np.ndarray
    tangents: np.ndarray
    normals: np.ndarray
    binormals: np.ndarray

    def twisted(self, angles: np.ndarray | float) -> "Frames":
        """Frames rotated about their tangents by ``angles`` (radians, per point)."""
        ang = np.broadcast_to(np.asarray(angles, dtype=np.float64), (len(self.points),))
        n = normalize(rotate_about_axis(self.normals, self.tangents, ang))
        return Frames(self.points, self.tangents, n, np.cross(self.tangents, n))

    def __len__(self) -> int:
        return len(self.points)


def _resolve_up(up: UpHint, points: np.ndarray) -> np.ndarray | None:
    """Expand an up hint to one vector per point, or ``None``."""
    if up is None:
        return None
    if callable(up):
        h = np.asarray(up(points), dtype=np.float64)
        if h.shape != points.shape:
            raise ValueError(
                f"up-hint callable must return shape {points.shape}, got {h.shape}"
            )
        return h
    h = np.asarray(up, dtype=np.float64)
    if h.shape == (3,):
        return np.broadcast_to(h, points.shape).copy()
    if h.ndim == 2 and h.shape[1] == 3:
        if len(h) == len(points):
            return h.copy()
        # keyframes uniformly spaced in normalized arc length
        cum = cumulative_length(points)
        u = cum / max(cum[-1], _EPS)
        ku = np.linspace(0.0, 1.0, len(h))
        return np.stack([np.interp(u, ku, h[:, k]) for k in range(3)], axis=1)
    raise ValueError(f"up hint must be a 3-vector, (K, 3) array or callable, got shape {h.shape}")


def frames(
    points: Vec3,
    up: UpHint = None,
    mode: str = "root",
    up_end: Vec3 | None = None,
    twist: np.ndarray | float | None = None,
) -> Frames:
    """Frames along a polyline with an optional up/normal hint.

    Parameters
    ----------
    points : (N, 3) polyline.
    up : hint for the frame normal (the flat face of a lock points this way).
        A 3-vector, an (N, 3) / (K, 3) array (K keyframes uniformly spaced in
        arc length) or a callable ``f(points) -> (N, 3)``.  ``None`` uses world
        +Z (or -Y where the curve starts vertical).
    mode :
        ``"root"``  - rotation-minimizing frames started from the hint at the
        first point (no twisting along the curve; the default).
        ``"ends"``  - like ``"root"`` but an extra smooth twist is distributed
        along the curve so that the last normal matches ``up_end`` (or the
        hint at the last point) as closely as possible.
        ``"track"`` - the normal follows the hint at every point (projected
        perpendicular to the tangent).  Where the hint is parallel to the
        tangent the rotation-minimizing normal is used instead.
    up_end : optional hint at the last point for ``mode="ends"``.
    twist : extra rotation about the tangent: a float (total radians, growing
        linearly with arc length from 0 at the first point) or an (N,) array.
    """
    p = as_points(points)
    if len(p) < 2:
        raise ValueError("frames need at least 2 points")
    if mode not in ("root", "ends", "track"):
        raise ValueError(f"unknown frame mode {mode!r}; use 'root', 'ends' or 'track'")
    t = tangents(p)
    hint = _resolve_up(up, p)
    if hint is None:
        h0 = np.array([0.0, 0.0, 1.0])
        if abs(float(np.dot(h0, t[0]))) > 0.95:
            h0 = np.array([0.0, -1.0, 0.0])
        hint = np.broadcast_to(h0, p.shape).copy()
    n = rmf_normals(p, t, hint[0])
    cum = cumulative_length(p)
    u = cum / max(cum[-1], _EPS)

    if mode == "ends":
        target = hint[-1] if up_end is None else np.asarray(up_end, dtype=np.float64).reshape(3)
        target = target - np.dot(target, t[-1]) * t[-1]
        if np.linalg.norm(target) > 1e-9:
            target = target / np.linalg.norm(target)
            b_end = np.cross(t[-1], n[-1])
            err = math.atan2(float(np.dot(target, b_end)), float(np.dot(target, n[-1])))
            smooth = u * u * (3.0 - 2.0 * u)
            n = normalize(rotate_about_axis(n, t, err * smooth))
    elif mode == "track":
        proj = hint - np.einsum("ij,ij->i", hint, t)[:, None] * t
        ln = np.linalg.norm(proj, axis=1)
        hn = np.linalg.norm(hint, axis=1)
        ok = ln > 0.15 * np.maximum(hn, _EPS)
        if not np.any(ok):
            pass  # hint useless everywhere: keep RMF
        else:
            tracked = proj / np.maximum(ln, _EPS)[:, None]
            if not np.all(ok):
                # blend through degenerate stretches using the RMF twist angle
                b = np.cross(t, n)
                ang = np.arctan2(
                    np.einsum("ij,ij->i", tracked, b), np.einsum("ij,ij->i", tracked, n)
                )
                good = np.flatnonzero(ok)
                ang_good = np.unwrap(ang[good])
                ang_all = np.interp(np.arange(len(p)), good, ang_good)
                tracked = normalize(rotate_about_axis(n, t, ang_all))
            n = tracked

    if twist is not None:
        if np.ndim(twist) == 0:
            ang = float(twist) * u
        else:
            ang = np.asarray(twist, dtype=np.float64).reshape(-1)
            if len(ang) != len(p):
                raise ValueError(f"twist array must have {len(p)} entries, got {len(ang)}")
        n = normalize(rotate_about_axis(n, t, ang))
    return Frames(points=p, tangents=t, normals=n, binormals=np.cross(t, n))


# ---------------------------------------------------------------------------
# spine builders
# ---------------------------------------------------------------------------

def line(p0: Vec3, p1: Vec3, n: int = 2) -> np.ndarray:
    """Straight polyline from ``p0`` to ``p1`` with ``n`` points."""
    a = np.asarray(p0, dtype=np.float64).reshape(1, 3)
    b = np.asarray(p1, dtype=np.float64).reshape(1, 3)
    u = np.linspace(0.0, 1.0, max(int(n), 2))[:, None]
    return a + (b - a) * u


def arc(
    center: Vec3,
    radius: float,
    start_deg: float,
    end_deg: float,
    normal: Vec3 = (0.0, 0.0, 1.0),
    start_dir: Vec3 | None = None,
    n: int = 32,
) -> np.ndarray:
    """Circular arc around ``center`` in the plane with the given ``normal``.

    Angle 0 points along ``start_dir`` (projected into the plane; default is
    world +X, or +Y if the normal is along X); angles grow counter-clockwise
    when seen from the tip of ``normal``.
    """
    c = np.asarray(center, dtype=np.float64).reshape(3)
    nrm = _unit(normal, "arc normal")
    if start_dir is None:
        start_dir = (1.0, 0.0, 0.0) if abs(nrm[0]) < 0.9 else (0.0, 1.0, 0.0)
    e1 = np.asarray(start_dir, dtype=np.float64).reshape(3)
    e1 = e1 - np.dot(e1, nrm) * nrm
    if np.linalg.norm(e1) < 1e-9:
        raise ValueError("start_dir must not be parallel to the arc normal")
    e1 = e1 / np.linalg.norm(e1)
    e2 = np.cross(nrm, e1)
    a = np.radians(np.linspace(start_deg, end_deg, max(int(n), 2)))[:, None]
    return c + float(radius) * (np.cos(a) * e1 + np.sin(a) * e2)


def arc_from(
    start: Vec3,
    direction: Vec3,
    length: float,
    bend_deg: float = 0.0,
    toward: Vec3 = (0.0, 0.0, 1.0),
    n: int = 24,
) -> np.ndarray:
    """Arc of a given arc ``length`` that starts at ``start`` heading ``direction``.

    The curve bends by a total of ``bend_deg`` degrees toward ``toward``
    (made perpendicular to ``direction``).  ``bend_deg = 0`` gives a straight
    line.  Handy for simple fur-lock spines: root position, growth direction,
    length and how much the tip droops/curls.
    """
    s = np.asarray(start, dtype=np.float64).reshape(3)
    d = _unit(direction, "direction")
    n = max(int(n), 2)
    beta = math.radians(bend_deg)
    if abs(beta) < 1e-6:
        return s + np.linspace(0.0, float(length), n)[:, None] * d
    w = np.asarray(toward, dtype=np.float64).reshape(3)
    w = w - np.dot(w, d) * d
    if np.linalg.norm(w) < 1e-9:
        raise ValueError("'toward' must not be parallel to 'direction'")
    w = w / np.linalg.norm(w)
    if beta < 0.0:
        beta, w = -beta, -w
    radius = float(length) / beta
    a = np.linspace(0.0, beta, n)[:, None]
    return s + radius * (np.sin(a) * d + (1.0 - np.cos(a)) * w)


def bent_spine(
    length: float,
    bend_up_deg: float = 0.0,
    bend_side_deg: float = 0.0,
    n: int = 24,
) -> np.ndarray:
    """Spine in *canonical lock space*: root at the origin, growing along +Y.

    Canonical lock space is X = width, Y = length, Z = top-face normal.
    ``bend_up_deg`` curls the tip toward +Z (negative: droops toward -Z),
    ``bend_side_deg`` sweeps it toward +X.  Use :func:`place_matrix` /
    ``locks.place`` to move the result into the world.
    """
    n = max(int(n), 2)
    up = math.radians(bend_up_deg)
    side = math.radians(bend_side_deg)
    u = np.linspace(0.0, 1.0, n)
    ds = float(length) / (n - 1)
    # integrate a heading that turns at constant rates (pitch then yaw)
    pitch = up * (u[:-1] + u[1:]) * 0.5
    yaw = side * (u[:-1] + u[1:]) * 0.5
    d = np.stack(
        [np.cos(pitch) * np.sin(yaw), np.cos(pitch) * np.cos(yaw), np.sin(pitch)], axis=1
    )
    pts = np.zeros((n, 3))
    pts[1:] = np.cumsum(d * ds, axis=0)
    return pts


def s_curve(
    p0: Vec3,
    p1: Vec3,
    amplitude: float,
    side: Vec3 = (0.0, 0.0, 1.0),
    waves: float = 1.0,
    n: int = 48,
) -> np.ndarray:
    """S-shaped curve from ``p0`` to ``p1``.

    The curve is the straight chord plus a sine offset of ``amplitude`` meters
    along ``side`` (made perpendicular to the chord): first toward ``+side``,
    then toward ``-side``.  ``waves`` is the number of full sine periods.
    """
    a = np.asarray(p0, dtype=np.float64).reshape(3)
    b = np.asarray(p1, dtype=np.float64).reshape(3)
    chord = b - a
    ln = np.linalg.norm(chord)
    if ln < _EPS:
        raise ValueError("s_curve end points coincide")
    c = chord / ln
    w = np.asarray(side, dtype=np.float64).reshape(3)
    w = w - np.dot(w, c) * c
    if np.linalg.norm(w) < 1e-9:
        raise ValueError("'side' must not be parallel to the chord p0->p1")
    w = w / np.linalg.norm(w)
    u = np.linspace(0.0, 1.0, max(int(n), 3))[:, None]
    return a + chord * u + float(amplitude) * np.sin(2.0 * math.pi * waves * u) * w


@dataclass
class SpiralArm:
    """A spiral curl and the data needed to size geometry along it.

    Attributes
    ----------
    points : (M, 3) polyline; ``points[0]`` is the start point.
    theta : (M,) swept angle in radians (0 .. 2*pi*turns).
    radius : (M,) distance from the spiral axis at each point (meters).
    inner_ratio : (M,) ``r(theta + 2*pi) / r(theta)``: radius of the next inner
        turn relative to this one (0 when there is no inner turn left).
    center : (3,) spiral centre (on the plane through the start point).
    normal : (3,) unit plane normal; the spiral turns counter-clockwise when
        seen from the tip of this vector.
    """

    points: np.ndarray
    theta: np.ndarray
    radius: np.ndarray
    inner_ratio: np.ndarray
    center: np.ndarray
    normal: np.ndarray


def _spiral_radius(theta: np.ndarray, r0: float, r1: float, total: float, kind: str) -> np.ndarray:
    if kind == "log":
        b = math.log(r0 / r1) / total if total > 0 else 0.0
        return r0 * np.exp(-b * theta)
    if kind == "archimedean":
        return np.maximum(r0 + (r1 - r0) * theta / max(total, _EPS), 0.0)
    raise ValueError(f"unknown spiral kind {kind!r}; use 'log' or 'archimedean'")


def spiral_arm(
    start: Vec3,
    tangent: Vec3,
    plane_normal: Vec3,
    turns: float = 1.5,
    start_radius: float = 0.03,
    end_radius: float = 0.005,
    kind: str = "log",
    lift: float = 0.0,
    samples_per_turn: int = 48,
) -> SpiralArm:
    """Spiral curl that leaves ``start`` along ``tangent`` (tangent continuous).

    The spiral lies in the plane through ``start`` perpendicular to
    ``plane_normal`` (the normal is first made perpendicular to ``tangent``)
    and turns counter-clockwise when seen from the tip of the normal, i.e.
    it curls toward ``plane_normal x tangent``.

    Parameters
    ----------
    turns : number of full revolutions (may be fractional), > 0.
    start_radius, end_radius : distance from the spiral axis at the start and
        the end (meters).  ``end_radius`` < ``start_radius`` curls inward.
    kind : ``"log"`` (radius shrinks by a constant factor per turn; self
        similar, nautilus look) or ``"archimedean"`` (constant gap per turn).
    lift : total offset along ``plane_normal`` reached at the end (meters);
        makes a conical / snail-shell curl whose centre pops out of the plane.
    samples_per_turn : polyline density.
    """
    if turns <= 0:
        raise ValueError("spiral turns must be > 0")
    if start_radius <= 0 or end_radius <= 0:
        raise ValueError("spiral radii must be > 0")
    s = np.asarray(start, dtype=np.float64).reshape(3)
    t = _unit(tangent, "spiral start tangent")
    nrm = np.asarray(plane_normal, dtype=np.float64).reshape(3)
    nrm = nrm - np.dot(nrm, t) * t
    if np.linalg.norm(nrm) < 1e-9:
        raise ValueError("spiral plane_normal must not be parallel to the curve end tangent")
    nrm = nrm / np.linalg.norm(nrm)
    m = np.cross(nrm, t)  # in-plane direction toward the spiral centre
    total = 2.0 * math.pi * float(turns)
    count = max(int(math.ceil(samples_per_turn * turns)), 8) + 1
    theta = np.linspace(0.0, total, count)
    r = _spiral_radius(theta, float(start_radius), float(end_radius), total, kind)
    # slope of the radius at theta = 0 decides how far the start tangent leans in
    if kind == "log":
        dr0 = -math.log(start_radius / end_radius) / total * start_radius
    else:
        dr0 = (end_radius - start_radius) / total
    delta = math.atan2(-dr0, start_radius)
    e1 = -math.cos(delta) * m - math.sin(delta) * t
    e2 = math.cos(delta) * t - math.sin(delta) * m
    center = s - start_radius * e1
    w = theta / total
    lift_profile = float(lift) * w * w * (3.0 - 2.0 * w)
    pts = (
        center
        + r[:, None] * (np.cos(theta)[:, None] * e1 + np.sin(theta)[:, None] * e2)
        + lift_profile[:, None] * nrm
    )
    pts[0] = s
    r_next = _spiral_radius(theta + 2.0 * math.pi, float(start_radius), float(end_radius), total, kind)
    inner_ratio = np.clip(r_next / np.maximum(r, _EPS), 0.0, 1.0)
    return SpiralArm(points=pts, theta=theta, radius=r, inner_ratio=inner_ratio, center=center, normal=nrm)


def append_spiral(
    points: Vec3,
    turns: float = 1.5,
    start_radius: float = 0.03,
    end_radius: float = 0.005,
    plane_normal: Vec3 | None = None,
    kind: str = "log",
    lift: float = 0.0,
    samples_per_turn: int = 48,
) -> np.ndarray:
    """Append a tangent-continuous spiral curl to the end of a polyline.

    ``plane_normal`` is the axis the curl winds around (counter-clockwise seen
    from its tip).  ``None`` continues the bending direction of the last part
    of the curve (or picks a perpendicular if the curve is straight).
    Returns the concatenated polyline.  See :func:`spiral_arm` for parameters.
    """
    p = as_points(points)
    if len(p) < 2:
        raise ValueError("append_spiral needs a curve with at least 2 points")
    t = tangents(p)
    if plane_normal is None:
        k = max(len(p) // 4, 1)
        nrm = np.cross(t[-1 - k], t[-1])
        if np.linalg.norm(nrm) < 1e-6:
            nrm = _perpendicular(t[-1])
        plane_normal = nrm
    arm = spiral_arm(
        p[-1], t[-1], plane_normal, turns=turns, start_radius=start_radius,
        end_radius=end_radius, kind=kind, lift=lift, samples_per_turn=samples_per_turn,
    )
    return np.concatenate([p, arm.points[1:]], axis=0)


# ---------------------------------------------------------------------------
# offsets, jitter, transforms
# ---------------------------------------------------------------------------

def offset_curve(points: Vec3, direction: Vec3, distance: np.ndarray | float = 1.0) -> np.ndarray:
    """Move curve points along ``direction`` ((3,) or (N, 3)) by ``distance`` (scalar or (N,))."""
    p = as_points(points)
    d = np.asarray(direction, dtype=np.float64)
    if d.shape == (3,):
        d = np.broadcast_to(d, p.shape)
    if d.shape != p.shape:
        raise ValueError(f"direction must have shape (3,) or {p.shape}, got {d.shape}")
    dist = np.broadcast_to(np.asarray(distance, dtype=np.float64), (len(p),))
    return p + d * dist[:, None]


def _smooth_noise(n: int, rng: np.random.Generator, knots: int, dims: int) -> np.ndarray:
    """Smooth random values in [-1, 1], shape (n, dims), from ``knots`` control values."""
    knots = max(int(knots), 2)
    ctrl = rng.uniform(-1.0, 1.0, size=(knots, dims))
    x = np.linspace(0.0, knots - 1.0, n)
    i0 = np.clip(np.floor(x).astype(int), 0, knots - 2)
    f = (x - i0)[:, None]
    f = f * f * (3.0 - 2.0 * f)
    return ctrl[i0] * (1.0 - f) + ctrl[i0 + 1] * f


def jitter_points(
    points: Vec3,
    amplitude: float,
    seed: int | np.random.Generator | None = 0,
    pin: str = "root",
    knots: int = 4,
) -> np.ndarray:
    """Add smooth seeded random displacement to a curve.

    ``amplitude`` is the maximum displacement in meters.  ``pin`` selects which
    points stay fixed: ``"root"`` (first point; displacement grows to the tip),
    ``"both"`` (both ends) or ``"none"``.  ``knots`` controls how wavy the
    displacement is.  Deterministic for a given seed.
    """
    p = as_points(points)
    rng = make_rng(seed)
    noise = _smooth_noise(len(p), rng, knots, 3)
    cum = cumulative_length(p)
    u = cum / max(cum[-1], _EPS)
    if pin == "root":
        w = u
    elif pin == "both":
        w = np.sin(math.pi * u)
    elif pin == "none":
        w = np.ones_like(u)
    else:
        raise ValueError(f"unknown pin mode {pin!r}; use 'root', 'both' or 'none'")
    return p + float(amplitude) * noise * w[:, None]


def jitter_values(
    n: int,
    amplitude: float = 1.0,
    seed: int | np.random.Generator | None = 0,
    center: float = 0.0,
) -> np.ndarray:
    """``n`` seeded uniform random values in ``center +- amplitude``."""
    rng = make_rng(seed)
    return center + rng.uniform(-float(amplitude), float(amplitude), size=int(n))


def transform_points(points: Vec3, matrix: np.ndarray) -> np.ndarray:
    """Apply a 4x4 (or 3x3) transform to points."""
    p = as_points(points)
    m = np.asarray(matrix, dtype=np.float64)
    if m.shape == (3, 3):
        return p @ m.T
    if m.shape == (4, 4):
        return p @ m[:3, :3].T + m[:3, 3]
    raise ValueError(f"matrix must be 3x3 or 4x4, got {m.shape}")


def mirror_points_x(points: Vec3) -> np.ndarray:
    """Mirror points across the X=0 plane (left <-> right)."""
    p = as_points(points).copy()
    p[:, 0] *= -1.0
    return p


def basis_matrix(forward: Vec3, up: Vec3) -> np.ndarray:
    """3x3 rotation whose columns are (right, forward, up).

    Maps canonical lock space (X = width, Y = length, Z = top normal) to the
    world: ``forward`` is the growth direction, ``up`` the top-face normal
    (made perpendicular to ``forward``), ``right = forward x up``.
    """
    f = _unit(forward, "forward")
    u = np.asarray(up, dtype=np.float64).reshape(3)
    u = u - np.dot(u, f) * f
    if np.linalg.norm(u) < 1e-9:
        u = _perpendicular(f)
    u = u / np.linalg.norm(u)
    r = np.cross(f, u)
    return np.stack([r, f, u], axis=1)


def place_matrix(
    position: Vec3 = (0.0, 0.0, 0.0),
    forward: Vec3 = (0.0, 1.0, 0.0),
    up: Vec3 = (0.0, 0.0, 1.0),
    scale: float = 1.0,
) -> np.ndarray:
    """4x4 matrix placing canonical lock space at ``position`` (uniform scale)."""
    m = np.eye(4)
    m[:3, :3] = basis_matrix(forward, up) * float(scale)
    m[:3, 3] = np.asarray(position, dtype=np.float64).reshape(3)
    return m
