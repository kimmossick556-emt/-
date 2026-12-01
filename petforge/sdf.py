"""petforge.sdf - numpy signed-distance toolkit for the plush base body.

Build the head / torso / legs / tail core from a handful of smooth-blended
primitives, then mesh the result with :mod:`petforge.meshing`.

No Blender import.  Everything is vectorized over ``(N, 3)`` point arrays.

Conventions
-----------
* Units are meters, Z up, the creature faces -Y, its left side is +X.
* Distances are negative inside, positive outside.
* A blend radius ``k`` (meters) fillets two surfaces wherever their distance
  values differ by less than ``k``; the fillet is at most ``k / 4`` deep.
* Mirrored parts are modelled on +X (the creature's LEFT).  ``Scene.add(...,
  mirror=True)`` creates ``"name.L"`` (as given) and ``"name.R"`` (the copy
  at -X) and guarantees an exactly X-symmetric field.

Quick example
-------------
>>> import numpy as np
>>> from petforge import sdf
>>> sc = sdf.Scene()
>>> _ = sc.add("torso", sdf.ellipsoid((0.06, 0.07, 0.055)).at((0, 0.01, 0.07)))
>>> _ = sc.add("head", sdf.sphere(0.06).at((0, -0.04, 0.16)), blend=0.03)
>>> _ = sc.add("leg_front", sdf.round_cone((0.035, -0.03, 0.05), (0.035, -0.04, 0.012),
...                                        0.022, 0.016), blend=0.02, mirror=True)
>>> d, w = sc.evaluate(np.array([[0.0, 0.0, 0.07]]), weights=True)
>>> bool(d[0] < 0) and w.shape == (1, 4) and sc.part_names[2:] == ["leg_front.L", "leg_front.R"]
True
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence, Union

import numpy as np

from . import curves as cv

__all__ = [
    "SDF",
    "Sphere",
    "Ellipsoid",
    "Capsule",
    "RoundCone",
    "SplineTube",
    "RoundBox",
    "Torus",
    "Transform",
    "MirrorX",
    "SymmetricX",
    "Blend",
    "Combine",
    "Offset",
    "sphere",
    "ellipsoid",
    "capsule",
    "round_cone",
    "spline_tube",
    "rounded_box",
    "torus",
    "blend",
    "subtract",
    "intersect",
    "smooth_union",
    "smooth_subtraction",
    "smooth_intersection",
    "smin_mix",
    "smax_mix",
    "euler_matrix",
    "Part",
    "Scene",
]

Vec3 = Union[Sequence[float], np.ndarray]
_MIRROR = np.array([-1.0, 1.0, 1.0])


# ---------------------------------------------------------------------------
# smooth boolean operators on distance arrays
# ---------------------------------------------------------------------------

def smin_mix(a: np.ndarray, b: np.ndarray, k: float) -> tuple[np.ndarray, np.ndarray]:
    """Polynomial smooth minimum and the mix factor of ``b``.

    Returns ``(d, h)`` with ``d = lerp(a, b, h) - k*h*(1-h)`` and
    ``h = clamp(0.5 + 0.5*(a - b)/k, 0, 1)`` (h = 1 where ``b`` wins).
    ``k <= 0`` gives the hard minimum.
    """
    if k <= 0.0:
        h = (b < a).astype(np.float64)
        return np.minimum(a, b), h
    h = np.clip(0.5 + 0.5 * (a - b) / k, 0.0, 1.0)
    return a + (b - a) * h - k * h * (1.0 - h), h


def smax_mix(a: np.ndarray, b: np.ndarray, k: float) -> tuple[np.ndarray, np.ndarray]:
    """Polynomial smooth maximum and the mix factor of ``b`` (h = 1 where ``b`` wins)."""
    if k <= 0.0:
        h = (b > a).astype(np.float64)
        return np.maximum(a, b), h
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
    return a + (b - a) * h + k * h * (1.0 - h), h


def smooth_union(d1: np.ndarray, d2: np.ndarray, k: float) -> np.ndarray:
    """Smooth union of two distance arrays with blend radius ``k`` (meters)."""
    return smin_mix(np.asarray(d1, float), np.asarray(d2, float), k)[0]


def smooth_subtraction(d1: np.ndarray, d2: np.ndarray, k: float) -> np.ndarray:
    """Smoothly subtract shape 2 from shape 1 (``d1`` minus ``d2``)."""
    return smax_mix(np.asarray(d1, float), -np.asarray(d2, float), k)[0]


def smooth_intersection(d1: np.ndarray, d2: np.ndarray, k: float) -> np.ndarray:
    """Smooth intersection of two distance arrays."""
    return smax_mix(np.asarray(d1, float), np.asarray(d2, float), k)[0]


def euler_matrix(euler_deg: Vec3) -> np.ndarray:
    """Rotation matrix from XYZ Euler angles in degrees (Blender 'XYZ' order:
    rotate about X first, then Y, then Z, all in world axes)."""
    rx, ry, rz = (math.radians(float(a)) for a in euler_deg)
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)
    mx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]], dtype=np.float64)
    my = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]], dtype=np.float64)
    mz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]], dtype=np.float64)
    return mz @ my @ mx


def _vec3(v: Vec3, what: str) -> np.ndarray:
    a = np.asarray(v, dtype=np.float64)
    if a.shape != (3,):
        raise ValueError(f"{what} must be a 3-vector, got shape {a.shape}")
    return a


def _points(p) -> np.ndarray:
    a = np.asarray(p, dtype=np.float64)
    if a.ndim == 1 and a.size == 3:
        a = a.reshape(1, 3)
    if a.ndim != 2 or a.shape[1] != 3:
        raise ValueError(f"query points must have shape (N, 3), got {a.shape}")
    return a


# ---------------------------------------------------------------------------
# node base class
# ---------------------------------------------------------------------------

class SDF:
    """Base class of all distance-field nodes.

    Subclasses implement :meth:`distance` (for ``(N, 3)`` float64 points) and
    :meth:`bounds`.  Nodes are immutable; the transform helpers return new
    wrapped nodes and can be chained in reading order::

        sdf.ellipsoid((0.05, 0.04, 0.03)).rotated((0, 20, 0)).at((0, 0, 0.1))
    """

    def distance(self, p: np.ndarray) -> np.ndarray:  # pragma: no cover - abstract
        raise NotImplementedError

    def bounds(self) -> tuple[np.ndarray, np.ndarray]:  # pragma: no cover - abstract
        """Conservative axis-aligned bounds ``(lo, hi)`` of the zero set."""
        raise NotImplementedError

    def __call__(self, points) -> np.ndarray:
        return self.distance(_points(points))

    # -- differential queries ------------------------------------------------
    def gradient(self, points, eps: float = 1e-4) -> np.ndarray:
        """Numeric gradient ``(N, 3)`` by central differences (step ``eps`` m)."""
        p = _points(points)
        g = np.empty_like(p)
        for ax in range(3):
            e = np.zeros(3)
            e[ax] = eps
            g[:, ax] = (self.distance(p + e) - self.distance(p - e)) / (2.0 * eps)
        return g

    def normal(self, points, eps: float = 1e-4) -> np.ndarray:
        """Unit outward normals (normalized gradient) at ``points``."""
        return cv.normalize(self.gradient(points, eps))

    def project(
        self,
        points,
        iterations: int = 5,
        tol: float = 1e-6,
        max_step: float | None = None,
        eps: float = 1e-4,
    ) -> np.ndarray:
        """Move points onto the zero level set with Newton steps along the gradient.

        ``max_step`` (meters) limits each step (default: unlimited).  Stops
        early once every point is within ``tol`` meters of the surface.
        """
        p = _points(points).copy()
        for _ in range(int(iterations)):
            d = self.distance(p)
            if float(np.max(np.abs(d))) < tol:
                break
            g = self.gradient(p, eps)
            g2 = np.maximum(np.einsum("ij,ij->i", g, g), 1e-12)
            step = (d / g2)[:, None] * g
            if max_step is not None:
                ln = np.linalg.norm(step, axis=1)
                scale = np.minimum(1.0, max_step / np.maximum(ln, 1e-30))
                step *= scale[:, None]
            p -= step
        return p

    def raycast(
        self,
        origins,
        directions,
        max_distance: float = 10.0,
        iterations: int = 96,
        tol: float = 1e-6,
        step_scale: float = 0.9,
    ) -> tuple[np.ndarray, np.ndarray]:
        """Sphere-trace rays to the surface.

        Handy for placing lock roots on the skin: shoot a ray from outside
        toward the body (or from the body centre outward, where the field is
        negative: the ray then marches until it leaves the surface).

        Parameters
        ----------
        origins, directions : ``(N, 3)`` arrays (or single 3-vectors, which
            broadcast).  Directions are normalized.
        max_distance : rays longer than this count as misses (meters).
        iterations, tol : marching budget and hit tolerance (meters).
        step_scale : safety factor on each step (lower for inexact fields).

        Returns ``(points (N, 3), hit (N,) bool)``.  Points of missed rays are
        where the march stopped.
        """
        o = _points(origins)
        d = cv.normalize(_points(directions))
        o, d = np.broadcast_arrays(o, d)
        o = np.array(o, dtype=np.float64)
        d = np.array(d, dtype=np.float64)
        t = np.zeros(len(o))
        start_sign = np.sign(self.distance(o))
        start_sign[start_sign == 0] = 1.0
        hit = np.zeros(len(o), dtype=bool)
        active = np.ones(len(o), dtype=bool)
        for _ in range(int(iterations)):
            idx = np.flatnonzero(active)
            if len(idx) == 0:
                break
            dist = self.distance(o[idx] + t[idx, None] * d[idx]) * start_sign[idx]
            done = dist < tol
            hit[idx[done]] = True
            t[idx] += np.where(done, 0.0, np.maximum(dist, tol) * step_scale)
            active[idx[done]] = False
            active[idx[t[idx] > max_distance]] = False
        return o + t[:, None] * d, hit

    def is_symmetric(self, samples: int = 4096, tol: float = 1e-9, seed: int = 0) -> bool:
        """True when the field is mirror symmetric across X=0 (checked on
        seeded random samples inside the bounds)."""
        lo, hi = self.bounds()
        rng = np.random.default_rng(seed)
        pad = 0.1 * (hi - lo)
        p = rng.uniform(lo - pad, hi + pad, size=(int(samples), 3))
        return bool(np.max(np.abs(self.distance(p) - self.distance(p * _MIRROR))) <= tol)

    # -- transforms (each returns a new node) --------------------------------
    def at(self, position: Vec3) -> "SDF":
        """Translate by ``position`` (meters)."""
        return Transform(self, translation=position)

    def rotated(
        self,
        euler_deg: Vec3 | None = None,
        *,
        axis: Vec3 | None = None,
        angle_deg: float = 0.0,
        matrix: np.ndarray | None = None,
    ) -> "SDF":
        """Rotate about the origin: XYZ Euler degrees, axis + angle, or a 3x3 matrix."""
        if matrix is not None:
            rot = np.asarray(matrix, dtype=np.float64).reshape(3, 3)
        elif axis is not None:
            rot = cv.rotation_matrix(axis, math.radians(angle_deg))
        elif euler_deg is not None:
            rot = euler_matrix(euler_deg)
        else:
            raise ValueError("rotated() needs euler_deg, axis+angle_deg or matrix")
        return Transform(self, rotation=rot)

    def scaled(self, scale: float | Vec3) -> "SDF":
        """Scale about the origin.  Uniform scale is exact.  Non-uniform scale
        uses a first-order (gradient) distance correction and costs about 7x
        the evaluation time - prefer :class:`Ellipsoid` for squashed spheres."""
        return Transform(self, scale=scale)

    def transformed(
        self,
        position: Vec3 = (0.0, 0.0, 0.0),
        euler_deg: Vec3 = (0.0, 0.0, 0.0),
        scale: float | Vec3 = 1.0,
    ) -> "SDF":
        """Scale, then rotate (XYZ Euler degrees), then translate - in one node."""
        return Transform(self, rotation=euler_matrix(euler_deg), translation=position, scale=scale)

    def mirrored_x(self) -> "SDF":
        """The mirror image across the X=0 plane."""
        return MirrorX(self)

    def symmetric_x(self, k: float = 0.0) -> "SDF":
        """Union of the shape and its X mirror image (smooth with radius ``k``)."""
        return SymmetricX(self, k)

    def offset(self, distance: float) -> "SDF":
        """Inflate (positive) or shrink (negative) the surface by ``distance`` meters."""
        return Offset(self, distance)


# ---------------------------------------------------------------------------
# primitives
# ---------------------------------------------------------------------------

class Sphere(SDF):
    """Sphere of ``radius`` at ``center`` (exact)."""

    def __init__(self, radius: float, center: Vec3 = (0.0, 0.0, 0.0)):
        if radius <= 0:
            raise ValueError("sphere radius must be > 0")
        self.radius = float(radius)
        self.center = _vec3(center, "center")

    def distance(self, p):
        return np.linalg.norm(p - self.center, axis=1) - self.radius

    def bounds(self):
        return self.center - self.radius, self.center + self.radius


class Ellipsoid(SDF):
    """Axis-aligned ellipsoid with semi-axes ``radii`` (meters).

    Uses a first-order distance estimate that is exact on the surface and
    along the principal axes, and close elsewhere for moderate aspect ratios.
    """

    def __init__(self, radii: Vec3, center: Vec3 = (0.0, 0.0, 0.0)):
        self.radii = _vec3(radii, "radii")
        if np.any(self.radii <= 0):
            raise ValueError("ellipsoid radii must be > 0")
        self.center = _vec3(center, "center")

    def distance(self, p):
        q = p - self.center
        k0 = np.linalg.norm(q / self.radii, axis=1)
        k1 = np.linalg.norm(q / (self.radii * self.radii), axis=1)
        safe = k1 > 1e-12
        out = np.full(len(q), -float(self.radii.min()))
        out[safe] = k0[safe] * (k0[safe] - 1.0) / k1[safe]
        return out

    def bounds(self):
        return self.center - self.radii, self.center + self.radii


class Capsule(SDF):
    """Capsule (line segment ``a``-``b`` with ``radius``), exact."""

    def __init__(self, a: Vec3, b: Vec3, radius: float):
        if radius <= 0:
            raise ValueError("capsule radius must be > 0")
        self.a, self.b, self.radius = _vec3(a, "a"), _vec3(b, "b"), float(radius)

    def distance(self, p):
        pa = p - self.a
        ba = self.b - self.a
        l2 = float(ba @ ba)
        if l2 < 1e-18:
            return np.linalg.norm(pa, axis=1) - self.radius
        h = np.clip(pa @ ba / l2, 0.0, 1.0)
        return np.linalg.norm(pa - h[:, None] * ba, axis=1) - self.radius

    def bounds(self):
        return np.minimum(self.a, self.b) - self.radius, np.maximum(self.a, self.b) + self.radius


class RoundCone(SDF):
    """Round cone: the convex hull of two spheres (radius ``r1`` at ``a``,
    ``r2`` at ``b``).  Exact distance.  Ideal for limbs, snouts and tail cores."""

    def __init__(self, a: Vec3, b: Vec3, r1: float, r2: float):
        if r1 <= 0 or r2 <= 0:
            raise ValueError("round cone radii must be > 0")
        self.a, self.b = _vec3(a, "a"), _vec3(b, "b")
        self.r1, self.r2 = float(r1), float(r2)

    def distance(self, p):
        a, b, r1, r2 = self.a, self.b, self.r1, self.r2
        ba = b - a
        l2 = float(ba @ ba)
        rr = r1 - r2
        a2 = l2 - rr * rr
        pa = p - a
        if a2 <= 1e-18:  # one sphere swallows the other
            return np.minimum(
                np.linalg.norm(pa, axis=1) - r1, np.linalg.norm(p - b, axis=1) - r2
            )
        il2 = 1.0 / l2
        y = pa @ ba
        z = y - l2
        w = pa * l2 - y[:, None] * ba
        x2 = np.einsum("ij,ij->i", w, w)
        y2 = y * y * l2
        z2 = z * z * l2
        k = np.sign(rr) * rr * rr * x2
        d = (np.sqrt(x2 * a2 * il2) + y * rr) * il2 - r1
        c2 = np.sign(y) * a2 * y2 < k
        d = np.where(c2, np.sqrt(x2 + y2) * il2 - r1, d)
        c1 = np.sign(z) * a2 * z2 > k
        d = np.where(c1, np.sqrt(x2 + z2) * il2 - r2, d)
        return d

    def bounds(self):
        lo = np.minimum(self.a - self.r1, self.b - self.r2)
        hi = np.maximum(self.a + self.r1, self.b + self.r2)
        return lo, hi


class SplineTube(SDF):
    """Tube along a spline with a radius profile.

    ``points`` are Catmull-Rom control points (the tube passes through them),
    ``radii`` one radius per control point (or a single number), interpolated
    smoothly.  The tube is evaluated as a chain of ``samples`` round segments
    (distance to the segment minus the interpolated radius), which is smooth
    and accurate when the radius changes slowly along the tube.
    """

    def __init__(self, points: Vec3, radii: float | Sequence[float], samples: int = 24):
        ctrl = cv.as_points(points)
        if len(ctrl) < 2:
            raise ValueError("spline tube needs at least 2 points")
        r = np.asarray(radii, dtype=np.float64)
        if r.ndim == 0:
            r = np.full(len(ctrl), float(r))
        if len(r) != len(ctrl):
            raise ValueError("spline tube needs one radius per control point")
        if np.any(r <= 0):
            raise ValueError("spline tube radii must be > 0")
        samples = max(int(samples), 2)
        per = max(int(math.ceil(samples / (len(ctrl) - 1))), 1)
        dense = cv.catmull_rom(ctrl, per)
        # radius along the dense curve: control index parameter -> smooth interp
        idx = np.linspace(0.0, len(ctrl) - 1.0, len(dense))
        i0 = np.clip(np.floor(idx).astype(int), 0, len(ctrl) - 2)
        f = idx - i0
        f = f * f * (3.0 - 2.0 * f)
        self.points = dense
        self.radii = r[i0] * (1.0 - f) + r[i0 + 1] * f

    def distance(self, p):
        out = np.full(len(p), np.inf)
        pts, rad = self.points, self.radii
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            ba = b - a
            l2 = float(ba @ ba)
            pa = p - a
            if l2 < 1e-18:
                d = np.linalg.norm(pa, axis=1) - rad[i]
            else:
                h = np.clip(pa @ ba / l2, 0.0, 1.0)
                d = np.linalg.norm(pa - h[:, None] * ba, axis=1) - (rad[i] + (rad[i + 1] - rad[i]) * h)
            np.minimum(out, d, out=out)
        return out

    def bounds(self):
        lo = (self.points - self.radii[:, None]).min(axis=0)
        hi = (self.points + self.radii[:, None]).max(axis=0)
        return lo, hi


class RoundBox(SDF):
    """Box with half sizes ``half_extents`` and rounded edges of ``radius`` (exact)."""

    def __init__(self, half_extents: Vec3, radius: float = 0.0, center: Vec3 = (0.0, 0.0, 0.0)):
        self.half = _vec3(half_extents, "half_extents")
        if np.any(self.half <= 0):
            raise ValueError("box half extents must be > 0")
        self.radius = float(radius)
        if self.radius < 0 or self.radius > float(self.half.min()) + 1e-12:
            raise ValueError("box radius must be between 0 and the smallest half extent")
        self.center = _vec3(center, "center")

    def distance(self, p):
        q = np.abs(p - self.center) - (self.half - self.radius)
        outside = np.linalg.norm(np.maximum(q, 0.0), axis=1)
        inside = np.minimum(q.max(axis=1), 0.0)
        return outside + inside - self.radius

    def bounds(self):
        return self.center - self.half, self.center + self.half


class Torus(SDF):
    """Torus with ring radius ``major`` and tube radius ``minor`` around ``axis``
    (``"x"``, ``"y"`` or ``"z"``), exact."""

    def __init__(self, major: float, minor: float, center: Vec3 = (0.0, 0.0, 0.0), axis: str = "z"):
        if major <= 0 or minor <= 0:
            raise ValueError("torus radii must be > 0")
        if axis not in ("x", "y", "z"):
            raise ValueError("torus axis must be 'x', 'y' or 'z'")
        self.major, self.minor = float(major), float(minor)
        self.center = _vec3(center, "center")
        self.axis = "xyz".index(axis)

    def distance(self, p):
        q = p - self.center
        other = [i for i in range(3) if i != self.axis]
        ring = np.hypot(q[:, other[0]], q[:, other[1]]) - self.major
        return np.hypot(ring, q[:, self.axis]) - self.minor

    def bounds(self):
        ext = np.full(3, self.major + self.minor)
        ext[self.axis] = self.minor
        return self.center - ext, self.center + ext


# ---------------------------------------------------------------------------
# modifiers / combinators
# ---------------------------------------------------------------------------

class Transform(SDF):
    """Scale, then rotate, then translate a child node.

    ``world = rotation @ (scale * local) + translation``.
    """

    def __init__(
        self,
        child: SDF,
        rotation: np.ndarray | None = None,
        translation: Vec3 = (0.0, 0.0, 0.0),
        scale: float | Vec3 = 1.0,
    ):
        self.child = child
        self.rotation = np.eye(3) if rotation is None else np.asarray(rotation, float).reshape(3, 3)
        if not np.allclose(self.rotation @ self.rotation.T, np.eye(3), atol=1e-6):
            raise ValueError("Transform rotation must be an orthonormal 3x3 matrix")
        self.translation = _vec3(translation, "translation")
        s = np.asarray(scale, dtype=np.float64)
        self.scale = np.full(3, float(s)) if s.ndim == 0 else _vec3(s, "scale")
        if np.any(self.scale <= 0):
            raise ValueError("Transform scale must be > 0 (use mirrored_x() to mirror)")
        self.uniform = bool(np.allclose(self.scale, self.scale[0], rtol=1e-9))

    def _local(self, p):
        return ((p - self.translation) @ self.rotation) / self.scale

    def distance(self, p):
        q = self._local(p)
        f = self.child.distance(q)
        if self.uniform:
            return f * self.scale[0]
        # first-order correction: d ~ f / |S^-1 grad f|
        lo, hi = self.child.bounds()
        eps = 1e-4 * max(float(np.max(hi - lo)), 1e-6)
        g = np.empty_like(q)
        for ax in range(3):
            e = np.zeros(3)
            e[ax] = eps
            g[:, ax] = (self.child.distance(q + e) - self.child.distance(q - e)) / (2.0 * eps)
        denom = np.linalg.norm(g / self.scale, axis=1)
        denom = np.clip(denom, 1.0 / float(self.scale.max()), 1.0 / float(self.scale.min()))
        return f / denom

    def bounds(self):
        lo, hi = self.child.bounds()
        corners = np.array(
            [[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
        )
        w = (corners * self.scale) @ self.rotation.T + self.translation
        return w.min(axis=0), w.max(axis=0)


class MirrorX(SDF):
    """Mirror image of a child across the X=0 plane."""

    def __init__(self, child: SDF):
        self.child = child

    def distance(self, p):
        return self.child.distance(p * _MIRROR)

    def bounds(self):
        lo, hi = self.child.bounds()
        return np.array([-hi[0], lo[1], lo[2]]), np.array([-lo[0], hi[1], hi[2]])


class SymmetricX(SDF):
    """Smooth union of a child and its X mirror image (exactly symmetric)."""

    def __init__(self, child: SDF, k: float = 0.0):
        self.child, self.k = child, float(k)

    def distance(self, p):
        return smin_mix(self.child.distance(p), self.child.distance(p * _MIRROR), self.k)[0]

    def bounds(self):
        lo, hi = self.child.bounds()
        m = max(abs(lo[0]), abs(hi[0])) + 0.25 * self.k
        return np.array([-m, lo[1], lo[2]]), np.array([m, hi[1], hi[2]])


class Blend(SDF):
    """Smooth union of several children with one blend radius ``k``."""

    def __init__(self, children: Sequence[SDF], k: float = 0.0):
        if not children:
            raise ValueError("Blend needs at least one child")
        self.children, self.k = list(children), float(k)

    def distance(self, p):
        d = self.children[0].distance(p)
        for c in self.children[1:]:
            d = smin_mix(d, c.distance(p), self.k)[0]
        return d

    def bounds(self):
        los, his = zip(*(c.bounds() for c in self.children))
        pad = 0.25 * self.k
        return np.min(los, axis=0) - pad, np.max(his, axis=0) + pad


class Combine(SDF):
    """Smooth subtraction (``op="subtract"``) or intersection (``"intersect"``)
    of ``b`` from / with ``a``."""

    def __init__(self, a: SDF, b: SDF, op: str, k: float = 0.0):
        if op not in ("subtract", "intersect"):
            raise ValueError("Combine op must be 'subtract' or 'intersect'")
        self.a, self.b, self.op, self.k = a, b, op, float(k)

    def distance(self, p):
        db = self.b.distance(p)
        return smax_mix(self.a.distance(p), -db if self.op == "subtract" else db, self.k)[0]

    def bounds(self):
        lo, hi = self.a.bounds()
        return lo - 0.25 * self.k, hi + 0.25 * self.k


class Offset(SDF):
    """Inflate (``distance`` > 0) or shrink a child surface."""

    def __init__(self, child: SDF, distance: float):
        self.child, self.amount = child, float(distance)

    def distance(self, p):
        return self.child.distance(p) - self.amount

    def bounds(self):
        lo, hi = self.child.bounds()
        pad = max(self.amount, 0.0)
        return lo - pad, hi + pad


# -- lowercase factories (shorter to write in modelling scripts) -------------

def sphere(radius: float, center: Vec3 = (0.0, 0.0, 0.0)) -> Sphere:
    """Sphere of ``radius`` meters."""
    return Sphere(radius, center)


def ellipsoid(radii: Vec3, center: Vec3 = (0.0, 0.0, 0.0)) -> Ellipsoid:
    """Axis-aligned ellipsoid with semi-axes ``radii`` = (rx, ry, rz) meters."""
    return Ellipsoid(radii, center)


def capsule(a: Vec3, b: Vec3, radius: float) -> Capsule:
    """Capsule from world point ``a`` to ``b``."""
    return Capsule(a, b, radius)


def round_cone(a: Vec3, b: Vec3, r1: float, r2: float) -> RoundCone:
    """Round cone: radius ``r1`` at ``a`` blending to ``r2`` at ``b``."""
    return RoundCone(a, b, r1, r2)


def spline_tube(points: Vec3, radii: float | Sequence[float], samples: int = 24) -> SplineTube:
    """Tube through ``points`` with one radius per point."""
    return SplineTube(points, radii, samples)


def rounded_box(half_extents: Vec3, radius: float = 0.0, center: Vec3 = (0.0, 0.0, 0.0)) -> RoundBox:
    """Box with rounded edges."""
    return RoundBox(half_extents, radius, center)


def torus(major: float, minor: float, center: Vec3 = (0.0, 0.0, 0.0), axis: str = "z") -> Torus:
    """Torus around ``axis``."""
    return Torus(major, minor, center, axis)


def blend(*shapes: SDF, k: float = 0.0) -> Blend:
    """Smooth union node of several shapes (compound part)."""
    return Blend(shapes, k)


def subtract(a: SDF, b: SDF, k: float = 0.0) -> Combine:
    """Node: ``a`` with ``b`` smoothly carved out."""
    return Combine(a, b, "subtract", k)


def intersect(a: SDF, b: SDF, k: float = 0.0) -> Combine:
    """Node: smooth intersection of ``a`` and ``b``."""
    return Combine(a, b, "intersect", k)


# ---------------------------------------------------------------------------
# scene of named parts
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Part:
    """One named entry of a :class:`Scene` (see :meth:`Scene.add`)."""

    name: str
    shape: SDF
    op: str = "union"
    blend: float = 0.01
    mirror: bool = False
    pair_blend: float | None = None


class Scene(SDF):
    """Ordered list of named parts combined with smooth booleans.

    Parts are combined in the order they were added::

        d = part0
        d = op1(d, part1, blend1)
        d = op2(d, part2, blend2) ...

    Besides the distance, :meth:`evaluate` can return per-part *influence
    weights*: for every query point a row of non-negative weights that sum to
    1 and say how much each part shapes the surface there (1 for the part that
    owns the point, mixed inside blend fillets).  They are used later for
    region masks and skin weights.
    """

    def __init__(self) -> None:
        self.parts: list[Part] = []

    # -- construction -------------------------------------------------------
    def add(
        self,
        name: str,
        shape: SDF,
        *,
        op: str = "union",
        blend: float = 0.01,
        mirror: bool = False,
        pair_blend: float | None = None,
    ) -> "Scene":
        """Append a part.  Returns ``self`` so calls can be chained.

        Parameters
        ----------
        name : unique part name.
        shape : any :class:`SDF` node in world space.
        op : ``"union"`` (default), ``"subtract"`` (carve the shape out) or
            ``"intersect"``.  The first part must be a union.
        blend : blend radius in meters against everything added before.
        mirror : also add the mirror image across X=0.  The part as given
            becomes ``"name.L"`` (model it on +X), the copy ``"name.R"``.
        pair_blend : blend radius between the two mirrored copies
            (default: same as ``blend``).
        """
        if op not in ("union", "subtract", "intersect"):
            raise ValueError(f"unknown op {op!r}; use 'union', 'subtract' or 'intersect'")
        if not isinstance(shape, SDF):
            raise TypeError("shape must be a petforge.sdf.SDF node")
        if not self.parts and op != "union":
            raise ValueError("the first part of a scene must be a union")
        new_names = [f"{name}.L", f"{name}.R"] if mirror else [name]
        clash = set(new_names) & set(self.part_names)
        if clash:
            raise ValueError(f"duplicate part name(s): {sorted(clash)}")
        if blend < 0:
            raise ValueError("blend radius must be >= 0")
        self.parts.append(Part(name, shape, op, float(blend), bool(mirror), pair_blend))
        return self

    @property
    def part_names(self) -> list[str]:
        """Names of the weight columns (mirrored parts expand to .L and .R)."""
        out: list[str] = []
        for p in self.parts:
            out.extend([f"{p.name}.L", f"{p.name}.R"] if p.mirror else [p.name])
        return out

    def part_index(self, name: str) -> int:
        """Column of a part in the weight matrix."""
        try:
            return self.part_names.index(name)
        except ValueError:
            raise KeyError(f"no part named {name!r}; parts: {self.part_names}") from None

    # -- evaluation ---------------------------------------------------------
    def _evaluate_chunk(self, p: np.ndarray, want_w: bool):
        if not self.parts:
            raise ValueError("scene has no parts")
        n_cols = len(self.part_names)
        w = np.zeros((len(p), n_cols), dtype=np.float32) if want_w else None
        d = None
        col = 0
        pm = None
        for part in self.parts:
            dp = part.shape.distance(p)
            hm = None
            if part.mirror:
                if pm is None:
                    pm = p * _MIRROR
                k_pair = part.blend if part.pair_blend is None else float(part.pair_blend)
                dp, hm = smin_mix(dp, part.shape.distance(pm), k_pair)
            if d is None:
                d, h = dp, None
            elif part.op == "union":
                d, h = smin_mix(d, dp, part.blend)
            elif part.op == "subtract":
                d, h = smax_mix(d, -dp, part.blend)
            else:
                d, h = smax_mix(d, dp, part.blend)
            if want_w:
                if h is None:
                    h32 = np.ones(len(p), dtype=np.float32)
                else:
                    h32 = h.astype(np.float32)
                    w *= (1.0 - h32)[:, None]
                if part.mirror:
                    hm32 = hm.astype(np.float32)
                    w[:, col] += h32 * (1.0 - hm32)
                    w[:, col + 1] += h32 * hm32
                else:
                    w[:, col] += h32
            col += 2 if part.mirror else 1
        return d, w

    def evaluate(self, points, weights: bool = False, chunk: int = 1 << 18):
        """Signed distance (and optionally part weights) at ``points``.

        Parameters
        ----------
        points : (N, 3) array, meters.
        weights : also return the ``(N, n_parts)`` float32 influence matrix
            (columns in :attr:`part_names` order, rows sum to 1).
        chunk : points per evaluation batch (bounds peak memory).

        Returns ``d`` or ``(d, w)``.
        """
        p = _points(points)
        n = len(p)
        if n <= chunk:
            d, w = self._evaluate_chunk(p, weights)
            return (d, w) if weights else d
        d = np.empty(n)
        w = np.empty((n, len(self.part_names)), dtype=np.float32) if weights else None
        for i in range(0, n, chunk):
            dc, wc = self._evaluate_chunk(p[i:i + chunk], weights)
            d[i:i + chunk] = dc
            if weights:
                w[i:i + chunk] = wc
        return (d, w) if weights else d

    def distance(self, p):
        return self.evaluate(p)

    def weights(self, points, chunk: int = 1 << 18) -> np.ndarray:
        """Influence weights only, ``(N, n_parts)`` float32."""
        return self.evaluate(points, weights=True, chunk=chunk)[1]

    def dominant_part(self, points) -> np.ndarray:
        """Index (into :attr:`part_names`) of the strongest part per point."""
        return np.argmax(self.weights(points), axis=1)

    # -- bounds / symmetry --------------------------------------------------
    def bounds(self):
        """Conservative bounds of the surface (union parts plus blend bulge)."""
        if not self.parts:
            raise ValueError("scene has no parts")
        los, his = [], []
        for part in self.parts:
            if part.op != "union":
                continue
            lo, hi = part.shape.bounds()
            pad = 0.25 * part.blend
            los.append(lo - pad)
            his.append(hi + pad)
            if part.mirror:
                los.append(np.array([-hi[0], lo[1], lo[2]]) - pad)
                his.append(np.array([-lo[0], hi[1], hi[2]]) + pad)
        return np.min(los, axis=0), np.max(his, axis=0)
