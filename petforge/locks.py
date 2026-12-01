"""petforge.locks - parametric fur-lock / feather / wind-ribbon mesh generator.

A *lock* is a closed, tapered loft along a 3D spine curve with a flattened
lens-shaped cross-section (anime-hair chunk).  The same :class:`LockSpec`
regenerates at four levels of detail and carries per-vertex parametric
coordinates for UV layout, procedural painting and skinning.

Numpy only - no Blender import.

Geometry conventions
--------------------
* Units are meters.  Z up, creature faces -Y, its left is +X.
* Along the spine the frame is ``(T, N, B)``, ``B = T x N``.  ``N`` is the
  normal of the flat *top* face (aim it outward with ``LockSpec.up``), ``B``
  is the width direction.
* *Canonical lock space* (used by prototypes for :func:`place`, :func:`row`):
  root at the origin, growing along +Y, top face toward +Z, width along X.
* Every lock is one closed, watertight, outward-wound shell: quads along the
  body, a triangle fan at a pointed end, a flat triangle-fan cap at a blunt
  end.  Ribbons (``ribbon=True``) are closed too: a very thin diamond-section
  blade (4 ring vertices), so back-face culling and alpha blending behave.

Per-vertex attributes (``LockMesh.attrs``)
------------------------------------------
``lock_id`` int32   id of the lock (constant per lock)
``s``       float32 0 at the root .. 1 at the tip (normalized arc length)
``t``       float32 0 .. 1 around the cross-section.  0 = underside centre
                    (UV seam), 0.25 = +B edge, 0.5 = top centre, 0.75 = -B edge
``side``    float32 +1 top centre .. 0 at the two edges .. -1 underside centre

Per-corner UVs (``quad_uv`` / ``tri_uv``) unroll each lock into the unit
square: ``u = t`` (seam at the underside centre, so the top face is the middle
half ``u in [0.25, 0.75]``), ``v = s``.  ``LockMesh.rect_size`` gives the true
size (mean girth, length) in meters for atlas packing.

Self-intersection limits (see also README notes in :func:`build_lock`)
----------------------------------------------------------------------
* A ring folds over itself when the half-width exceeds the radius of
  curvature of the spine in the width direction.  The builder clamps the
  half-width to 85 % of that radius (and the top/under thickness likewise), so
  rings never invert, but a spine that bends tighter than the lock is wide will
  come out narrower than requested.
* Flat spiral curls (``Curl(mode="flat")``): with ``fill <= 1`` neighbouring
  turns touch but do not overlap.  ``fill > 1`` makes turns interpenetrate
  (clean crease, no z-fighting because the lens faces slope against each
  other); ``fill`` is limited so that the 85 % rule still holds.
  The innermost end of the spiral should keep ``end_radius`` above roughly
  1 mm at creature scale, otherwise triangles become needle thin.
* Different locks may freely interpenetrate each other and the body.

Quick example
-------------
>>> from petforge import locks, curves
>>> spec = locks.LockSpec(
...     name="tail_curl_01", group="tail",
...     spine=[(0, 0.05, 0.05), (0, 0.12, 0.12), (0, 0.20, 0.14)],
...     width=0.05, up=(1, 0, 0), width_profile="plume",
...     curl=locks.Curl(turns=1.5, mode="flat", direction=1),
... )
>>> mesh = locks.build_lock(spec, lod=0)
>>> mesh.triangle_count == locks.lock_triangle_count(spec, lod=0)
True
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field, replace
from typing import Callable, Iterable, Sequence, Union

import numpy as np

from . import curves as cv
from .mesh import MeshData, merge_meshes, vertex_normals

__all__ = [
    "LockSpec",
    "Curl",
    "LockMesh",
    "PROFILES",
    "leaf_profile",
    "resolve_profile",
    "build_lock",
    "build_locks",
    "merge_locks",
    "lock_resolution",
    "lock_triangle_count",
    "total_triangle_count",
    "transform_spec",
    "place",
    "mirror_spec",
    "mirror_specs",
    "fan",
    "row",
    "assign_ids",
    "away_from",
    "away_from_axis",
    "from_root",
    "ring_layout",
    "LOD_COUNT",
]

Vec3 = Union[Sequence[float], np.ndarray]
ProfileLike = Union[str, float, Callable[[np.ndarray], np.ndarray], Sequence[Sequence[float]]]
Variation = Union[float, Sequence[float], Callable[[float], float]]

LOD_COUNT = 4
#: fraction of the LOD0 lengthwise span count kept at each LOD
_LOD_SPAN_SCALE = (1.0, 0.6, 0.35, 0.2)
_LOD_SPAN_MIN = (4, 4, 3, 2)
#: maximum ring vertex count at each LOD (LOD0 uses ``LockSpec.ring``)
_LOD_RING_MAX = (64, 6, 4, 4)
_MIN_HALF = 1e-5  # smallest half-width / half-thickness of a ring, meters
_POINT_EPS = 1e-4  # profile widths below this (m) collapse the end to a point
_FOLD_LIMIT = 0.85  # max ratio of half extent to spine radius of curvature
_CHORD_TOLERANCE = 0.009  # LOD0 silhouette chord error as a fraction of the lock width
_MAX_AUTO_SPANS = 96
#: minimum lengthwise spans per full curl turn at each LOD (keeps spirals readable)
_LOD_CURL_SPANS_PER_TURN = (10.0, 8.0, 6.0, 5.0)
#: curl band widening at each LOD: chords of a coarse spiral would otherwise
#: leave slivers between neighbouring turns
_LOD_CURL_FILL = (1.0, 1.0, 1.2, 1.4)


# ---------------------------------------------------------------------------
# profiles
# ---------------------------------------------------------------------------

def leaf_profile(
    root: float = 0.3,
    peak: float = 0.38,
    tip_power: float = 1.0,
    root_power: float = 1.0,
    tip: float = 0.0,
) -> Callable[[np.ndarray], np.ndarray]:
    """Leaf-shaped width profile ``f(s) -> 0..1`` for ``s`` in [0, 1].

    The profile rises smoothly from ``root`` at s=0 to 1 at ``s = peak`` and
    falls to ``tip`` at s=1.

    * ``tip_power`` 1.0 = straight-ish pointed tip, 0.5 = round blunt tip,
      2.0 = long concave needle tip.
    * ``root_power`` shapes the root side the same way.
    * ``peak <= 0`` gives a monotonic taper from 1 at the root.
    """
    root = float(root)
    peak = float(np.clip(peak, 0.0, 0.999))
    tip = float(tip)

    def f(s: np.ndarray) -> np.ndarray:
        s = np.clip(np.asarray(s, dtype=np.float64), 0.0, 1.0)
        out = np.empty_like(s)
        if peak > 0.0:
            lo = s <= peak
            x = (peak - s[lo]) / peak
            out[lo] = root + (1.0 - root) * np.maximum(1.0 - x * x, 0.0) ** root_power
        else:
            lo = np.zeros(s.shape, dtype=bool)
        x = (s[~lo] - peak) / (1.0 - peak)
        out[~lo] = tip + (1.0 - tip) * np.maximum(1.0 - x * x, 0.0) ** tip_power
        return out

    return f


def _pchip(xk: np.ndarray, yk: np.ndarray) -> Callable[[np.ndarray], np.ndarray]:
    """Monotone cubic (Fritsch-Carlson) interpolant through keyframes."""
    xk = np.asarray(xk, dtype=np.float64)
    yk = np.asarray(yk, dtype=np.float64)
    order = np.argsort(xk, kind="stable")
    xk, yk = xk[order], yk[order]
    if len(xk) == 1:
        return lambda s: np.full(np.shape(s), yk[0], dtype=np.float64)
    h = np.diff(xk)
    if np.any(h <= 0):
        raise ValueError("profile keyframes must have distinct s values")
    delta = np.diff(yk) / h
    m = np.zeros(len(xk))
    m[0], m[-1] = delta[0], delta[-1]
    for i in range(1, len(xk) - 1):
        if delta[i - 1] * delta[i] > 0:
            w1 = 2 * h[i] + h[i - 1]
            w2 = h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / delta[i - 1] + w2 / delta[i])

    def f(s: np.ndarray) -> np.ndarray:
        s = np.clip(np.asarray(s, dtype=np.float64), xk[0], xk[-1])
        i = np.clip(np.searchsorted(xk, s, side="right") - 1, 0, len(xk) - 2)
        t = (s - xk[i]) / h[i]
        t2, t3 = t * t, t * t * t
        return (
            (2 * t3 - 3 * t2 + 1) * yk[i]
            + (t3 - 2 * t2 + t) * h[i] * m[i]
            + (-2 * t3 + 3 * t2) * yk[i + 1]
            + (t3 - t2) * h[i] * m[i + 1]
        )

    return f


#: Named width/thickness profiles.  All return a 0..1 multiplier of ``width``.
PROFILES: dict[str, Callable[[np.ndarray], np.ndarray]] = {
    # classic hair chunk: narrower root, widest at ~38 %, pointed tip
    "leaf": leaf_profile(root=0.3, peak=0.38, tip_power=1.0),
    # broad feather / ear lock: wide root, widest mid-way, firm pointed tip
    "feather": leaf_profile(root=0.5, peak=0.45, tip_power=0.85),
    # ruff / cheek tuft: widest at the root, tapers to a point
    "tuft": leaf_profile(root=0.9, peak=0.12, tip_power=1.0),
    # fluffy tail plume: fattest late, rounded blunt tip
    "plume": leaf_profile(root=0.35, peak=0.6, tip_power=0.7),
    # crescent blade (wind ribbons): pointed at both ends
    "blade": leaf_profile(root=0.0, peak=0.5, tip_power=1.25, root_power=1.25),
    # thin spike
    "needle": leaf_profile(root=0.6, peak=0.15, tip_power=1.6),
    # constant width (needs caps at both ends)
    "constant": lambda s: np.ones(np.shape(s), dtype=np.float64),
}


def resolve_profile(profile: ProfileLike) -> Callable[[np.ndarray], np.ndarray]:
    """Turn a profile description into a callable ``f(s array) -> array``.

    Accepted forms: a name from :data:`PROFILES`, a number (constant), a
    callable, or keyframes ``[(s, value), ...]`` (monotone cubic interpolation).
    """
    if callable(profile):
        return profile
    if isinstance(profile, str):
        try:
            return PROFILES[profile]
        except KeyError:
            raise ValueError(
                f"unknown profile {profile!r}; available: {sorted(PROFILES)}"
            ) from None
    if isinstance(profile, (int, float)):
        value = float(profile)
        return lambda s: np.full(np.shape(s), value, dtype=np.float64)
    keys = np.asarray(profile, dtype=np.float64)
    if keys.ndim != 2 or keys.shape[1] != 2:
        raise ValueError("profile keyframes must be a sequence of (s, value) pairs")
    return _pchip(keys[:, 0], keys[:, 1])


# ---------------------------------------------------------------------------
# specs
# ---------------------------------------------------------------------------

@dataclass(frozen=True, eq=False)
class Curl:
    """Spiral curl appended to the end of a lock spine.

    Attributes
    ----------
    turns : revolutions of the spiral (1.0 - 2.5 looks best).
    start_radius : distance from the spiral axis where the curl starts (m).
        ``None`` picks the radius at which the lock exactly fills the first
        turn (flat mode: ``half_width / (fill * (1 - decay) / (1 + decay))``).
    end_radius : radius at the tip (m); ``None`` = ``start_radius * decay**turns``.
    decay : radius ratio per full turn used for the automatic radii (0..1,
        smaller = tighter spiral with fewer visible turns).
    mode : ``"flat"`` - the spiral lies in the plane of the lock's flat face
        (lollipop / snail-shell look: the top face stays visible and winds
        inward).  ``"roll"`` - the lock rolls up over itself like a scroll or
        fern fiddlehead (the spiral is seen from the lock's edge).
    direction : flat: +1 curls toward +B (canonical +X), -1 toward -B.
        roll: +1 rolls toward +N (top face ends up inside), -1 toward -N.
    plane_normal : explicit world-space spiral axis; overrides ``mode`` and
        ``direction`` (the curl winds counter-clockwise seen from its tip).
    kind : ``"log"`` (self-similar) or ``"archimedean"`` (constant gap).
    lift : offset of the spiral centre out of its plane (m).  Flat mode:
        positive lifts the centre toward the top face (+N), giving a conical
        snail-shell curl.  Roll mode: positive shifts toward +B (a helix).
    fill : radial size of the lock relative to the gap between turns.
        1.0 = turns just touch, < 1 leaves a gap, > 1 overlaps.
    tip_fraction : last fraction of the swept angle over which the lock tapers
        to its tip.
    profile_end : the base spine (before the curl) uses the width profile on
        ``s in [0, profile_end]``; the curl continues from that width.
    """

    turns: float = 2.0
    start_radius: float | None = None
    end_radius: float | None = None
    decay: float = 0.42
    mode: str = "flat"
    direction: int = 1
    plane_normal: Vec3 | None = None
    kind: str = "log"
    lift: float = 0.0
    fill: float = 1.0
    tip_fraction: float = 0.3
    profile_end: float = 0.7


@dataclass(frozen=True, eq=False)
class LockSpec:
    """Parametric description of one lock (fur chunk, feather or ribbon).

    Attributes
    ----------
    name : unique name (``".L"`` / ``".R"`` suffixes are used for mirrored pairs).
    spine : ``(K, 3)`` control points in meters, root first.
    width : maximum full width in meters (edge to edge).
    thickness : maximum full thickness in meters (underside to ridge).
        ``None`` = ``0.3 * width`` (``0.05 * width`` for ribbons).
    group : part group, e.g. ``"ear"``, ``"crest"``, ``"cheek"``, ``"ruff"``,
        ``"tail"``, ``"wind"``.  Used for collections and material assignment.
    spine_kind : how ``spine`` is interpreted: ``"catmull"`` (centripetal
        Catmull-Rom through the points, default), ``"bezier"`` (piecewise cubic,
        3k+1 points) or ``"polyline"`` (a ready dense curve, used as is).
    width_profile : width multiplier along the lock: a :data:`PROFILES` name,
        a callable ``f(s)``, a constant or ``[(s, value), ...]`` keyframes.
        Default ``"leaf"``: 30 % at the root, widest at 38 %, pointed tip.
    thickness_profile : same for thickness; ``None`` follows the width profile.
    ridge : 0 = smoothly rounded top, 1 = creased tent-shaped top ridge.
    belly : fraction of the thickness below the spine plane (0 = flat
        underside, 0.5 = symmetric lens).
    edge : edge sharpness exponent of the lens (1 = round elliptical edge,
        2 = knife edge).
    twist : extra rotation about the spine: total radians applied linearly from
        root to tip, or ``[(s, radians), ...]`` keyframes.
    up : hint for the top-face normal: a 3-vector, a ``(K, 3)`` array of hints
        uniformly spaced along the base spine, or a callable
        ``f(points (N, 3)) -> (N, 3)`` (e.g. "away from the body centre").
        ``None`` = world +Z.
    up_mode : ``"root"`` (rotation-minimizing from the hint at the root),
        ``"ends"`` (additionally matches ``up_end`` / the hint at the end of the
        base spine) or ``"track"`` (follows the hint everywhere).
    up_end : hint at the end of the base spine for ``up_mode="ends"``.
    curl : optional :class:`Curl` appended after the spine.
    root : ``"auto"`` | ``"cap"`` (flat closed cap) | ``"point"``.
        Auto picks a point when the profile is ~0 at the root.
    tip : ``"auto"`` | ``"point"`` | ``"cap"`` (tiny flat cap).
    segments : lengthwise spans at LOD0; ``None`` = automatic: enough spans to
        keep the silhouette chord error below 1.2 % of the width (typically
        10-14 for a simple lock, 30-45 for a lock with a two-turn curl).
    detail : multiplier for the automatic span count's accuracy (2.0 halves
        the chord error, 0.5 doubles it).  Ignored when ``segments`` is set.
    ring : cross-section vertices at LOD0 (even, >= 4; 8 is the default).
    ring_bottom : interior underside vertices (odd); ``None`` = automatic.
    ribbon : thin-blade mode for wind ribbons (closed diamond section with 4
        ring vertices at every LOD, symmetric, very thin).
    color_role : free-form tag for the painter (e.g. ``"fur_white"``,
        ``"ear_back"``, ``"wind"``).
    bone : free-form tag naming the bone / chain the lock should follow.
    lock_id : explicit integer id; ``None`` = assigned by :func:`build_locks`.
    mirror_of : name of the lock this one was mirrored from (set by
        :func:`mirror_spec`).
    meta : any extra user data.
    """

    name: str
    spine: np.ndarray
    width: float = 0.03
    thickness: float | None = None
    group: str = "fur"
    spine_kind: str = "catmull"
    width_profile: ProfileLike = "leaf"
    thickness_profile: ProfileLike | None = None
    ridge: float = 0.2
    belly: float = 0.3
    edge: float = 1.4
    twist: float | Sequence[Sequence[float]] = 0.0
    up: object = None
    up_mode: str = "root"
    up_end: Vec3 | None = None
    curl: Curl | None = None
    root: str = "auto"
    tip: str = "auto"
    segments: int | None = None
    detail: float = 1.0
    ring: int = 8
    ring_bottom: int | None = None
    ribbon: bool = False
    color_role: str = "fur"
    bone: str | None = None
    lock_id: int | None = None
    mirror_of: str | None = None
    meta: dict = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "spine", cv.as_points(self.spine))
        if len(self.spine) < 2:
            raise ValueError(f"lock {self.name!r}: spine needs at least 2 points")
        if cv.curve_length(self.spine) < 1e-6:
            raise ValueError(f"lock {self.name!r}: spine has zero length")
        if not self.width > 0:
            raise ValueError(f"lock {self.name!r}: width must be > 0 (meters)")
        if self.thickness is not None and not self.thickness > 0:
            raise ValueError(f"lock {self.name!r}: thickness must be > 0 (meters)")
        if self.ring < 4 or self.ring % 2:
            raise ValueError(f"lock {self.name!r}: ring must be an even number >= 4")
        if self.spine_kind not in ("catmull", "bezier", "polyline"):
            raise ValueError(f"lock {self.name!r}: unknown spine_kind {self.spine_kind!r}")
        if self.root not in ("auto", "cap", "point"):
            raise ValueError(f"lock {self.name!r}: root must be 'auto', 'cap' or 'point'")
        if self.tip not in ("auto", "cap", "point"):
            raise ValueError(f"lock {self.name!r}: tip must be 'auto', 'cap' or 'point'")
        if self.up_mode not in ("root", "ends", "track"):
            raise ValueError(f"lock {self.name!r}: unknown up_mode {self.up_mode!r}")
        if self.segments is not None and self.segments < 2:
            raise ValueError(f"lock {self.name!r}: segments must be >= 2")
        if self.curl is not None:
            c = self.curl
            if c.mode not in ("flat", "roll"):
                raise ValueError(f"lock {self.name!r}: curl mode must be 'flat' or 'roll'")
            if c.turns <= 0:
                raise ValueError(f"lock {self.name!r}: curl turns must be > 0")
            if not 0.0 < c.decay < 1.0:
                raise ValueError(f"lock {self.name!r}: curl decay must be in (0, 1)")
            if c.direction not in (1, -1):
                raise ValueError(f"lock {self.name!r}: curl direction must be +1 or -1")

    def replace(self, **changes) -> "LockSpec":
        """Copy of the spec with some fields changed (``dataclasses.replace``)."""
        return replace(self, **changes)

    @property
    def full_thickness(self) -> float:
        """Resolved maximum thickness in meters."""
        if self.thickness is not None:
            return float(self.thickness)
        return (0.05 if self.ribbon else 0.3) * float(self.width)


@dataclass
class LockMesh(MeshData):
    """Mesh of one lock plus the data riggers and painters need.

    Extra attributes on top of :class:`petforge.mesh.MeshData`:

    name, group, color_role, bone : copied from the spec.
    lock_id, lod : id and level of detail of this build.
    stations : (n + 1,) ``s`` value of every lengthwise station (root .. tip).
    spine : (n + 1, 3) spine point at every station (bone chains go here).
    spine_tangents / spine_normals / spine_binormals : (n + 1, 3) frames.
    half_width : (n + 1,) half-width at every station (meters).
    length : arc length of the lock (meters).
    rect_size : (mean girth, length) in meters - aspect of the UV rectangle.
    """

    name: str = ""
    group: str = "fur"
    color_role: str = "fur"
    bone: str | None = None
    lock_id: int = 0
    lod: int = 0
    stations: np.ndarray | None = None
    spine: np.ndarray | None = None
    spine_tangents: np.ndarray | None = None
    spine_normals: np.ndarray | None = None
    spine_binormals: np.ndarray | None = None
    half_width: np.ndarray | None = None
    length: float = 0.0
    rect_size: tuple[float, float] = (0.0, 0.0)


# ---------------------------------------------------------------------------
# cross-section
# ---------------------------------------------------------------------------

def ring_layout(n_ring: int, ring_bottom: int | None = None) -> tuple[int, int]:
    """Split a ring vertex count into (interior top, interior underside) counts.

    Two vertices always sit on the two edges; both interior counts are odd so
    that the top ridge and the underside centre (UV seam) have a vertex.
    """
    if n_ring < 4 or n_ring % 2:
        raise ValueError("ring vertex count must be an even number >= 4")
    interior = n_ring - 2
    if ring_bottom is None:
        table = {4: 1, 6: 1, 8: 1, 10: 3, 12: 3, 14: 3, 16: 5}
        ring_bottom = table.get(n_ring, max(1, ((interior // 3) | 1)))
    if ring_bottom < 1 or ring_bottom % 2 == 0 or interior - ring_bottom < 1:
        raise ValueError(
            f"ring_bottom must be odd and leave an odd number of top vertices "
            f"(ring={n_ring}, ring_bottom={ring_bottom})"
        )
    return interior - ring_bottom, ring_bottom


def _cross_section(
    n_ring: int, ridge: float, edge: float, ring_bottom: int | None
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Normalized ring columns sorted by ``t``.

    Returns ``(t, x, y)``: ``t`` in [0, 1), ``x`` in [-1, 1] across the width
    (+1 = +B edge), ``y`` in [-1, 1] (+1 top ridge, -1 underside centre).
    """
    n_top, n_bot = ring_layout(n_ring, ring_bottom)
    p = max(float(edge), 0.25)
    ridge = float(np.clip(ridge, 0.0, 1.0))
    # top: from the +B edge (a = 0) over the ridge to the -B edge (a = pi)
    j = np.arange(1, n_top + 1)
    a = math.pi * j / (n_top + 1)
    x_top = np.cos(a)
    y_top = (1.0 - ridge) * np.sin(a) ** p + ridge * (1.0 - np.abs(np.cos(a)))
    t_top = 0.25 + 0.5 * j / (n_top + 1)
    # underside: from the -B edge (t = 0.75) through the seam to the +B edge
    k = np.arange(1, n_bot + 1)
    b = math.pi * k / (n_bot + 1)
    x_bot = -np.cos(b)
    y_bot = -(np.sin(b) ** p)
    t_bot = np.mod(0.75 + 0.5 * k / (n_bot + 1), 1.0)
    t = np.concatenate([[0.25], t_top, [0.75], t_bot])
    x = np.concatenate([[1.0], x_top, [-1.0], x_bot])
    y = np.concatenate([[0.0], y_top, [0.0], y_bot])
    t = np.where(np.abs(t - 1.0) < 1e-12, 0.0, t)
    order = np.argsort(t, kind="stable")
    return t[order], x[order], y[order]


# ---------------------------------------------------------------------------
# dense path
# ---------------------------------------------------------------------------

@dataclass
class _Path:
    """Dense centre line with frames and resolved cross-section sizes."""

    points: np.ndarray       # (M, 3)
    tangents: np.ndarray
    normals: np.ndarray
    binormals: np.ndarray
    s: np.ndarray            # (M,) normalized arc length
    length: float
    half_width: np.ndarray   # (M,) meters
    top: np.ndarray          # (M,) height of the ridge above the spine plane
    bottom: np.ndarray       # (M,) depth of the underside below the spine plane
    measure: np.ndarray      # (M,) cumulative integral of sqrt(curvature) (m^0.5)
    root_value: float        # unclamped full width at s = 0 (m)
    tip_value: float         # unclamped full width at s = 1 (m)
    curl_start: int | None = None   # dense index where the curl begins
    curl_turns: float = 0.0


def _base_curve(spec: LockSpec) -> np.ndarray:
    sp = spec.spine
    if spec.spine_kind == "polyline":
        return sp if len(sp) >= 16 else cv.resample(sp, 65)
    if spec.spine_kind == "bezier":
        dense = cv.bezier_spline(sp, 32)
    else:
        dense = cv.catmull_rom(sp, 32)
    return cv.resample(dense, 129)


def _twist_angles(twist, u: np.ndarray) -> np.ndarray | None:
    if np.ndim(twist) == 0:
        if float(twist) == 0.0:
            return None
        return float(twist) * u
    keys = np.asarray(twist, dtype=np.float64)
    if keys.ndim != 2 or keys.shape[1] != 2:
        raise ValueError("twist must be a number (radians) or [(s, radians), ...] keyframes")
    return _pchip(keys[:, 0], keys[:, 1])(u)


def _lock_path(spec: LockSpec, lod: int = 0) -> _Path:
    base = _base_curve(spec)
    fr = cv.frames(base, up=spec.up, mode=spec.up_mode, up_end=spec.up_end)
    wp = resolve_profile(spec.width_profile)
    tp = wp if spec.thickness_profile is None else resolve_profile(spec.thickness_profile)
    width = float(spec.width)
    thick = spec.full_thickness
    belly = 0.5 if spec.ribbon else float(np.clip(spec.belly, 0.0, 1.0))

    cum_b = cv.cumulative_length(base)
    len_b = float(cum_b[-1])
    ub = cum_b / len_b
    curl = spec.curl

    if curl is None:
        pts, tan, nrm = base, fr.tangents, fr.normals
        hw = 0.5 * width * wp(ub)
        th = thick * tp(ub)
        root_value = width * float(wp(np.array([0.0]))[0])
        tip_value = width * float(wp(np.array([1.0]))[0])
    else:
        pe = float(np.clip(curl.profile_end, 0.05, 1.0))
        hw_b = 0.5 * width * wp(ub * pe)
        th_b = thick * tp(ub * pe)
        hw_c, th_c = float(hw_b[-1]), float(th_b[-1])
        if hw_c < _POINT_EPS:
            raise ValueError(
                f"lock {spec.name!r}: the width profile is zero where the curl starts "
                f"(profile({pe:.2f}) ~ 0); use a profile that stays wide, e.g. 'plume'"
            )
        k = float(curl.decay)
        fill = float(curl.fill)
        t_end, n_end, b_end = fr.tangents[-1], fr.normals[-1], fr.binormals[-1]
        if curl.plane_normal is not None:
            axis = np.asarray(curl.plane_normal, dtype=np.float64).reshape(3)
            lift = float(curl.lift)
        elif curl.mode == "flat":
            axis = -float(curl.direction) * n_end
            lift = -float(curl.direction) * float(curl.lift)
        else:
            axis = float(curl.direction) * b_end
            lift = float(curl.direction) * float(curl.lift)
        ax = axis - np.dot(axis, t_end) * t_end
        if np.linalg.norm(ax) < 1e-9:
            raise ValueError(
                f"lock {spec.name!r}: curl plane_normal is parallel to the end of the spine"
            )
        inward = np.cross(ax / np.linalg.norm(ax), t_end)  # toward the spiral centre
        # which cross-section extents point toward / away from the spiral axis
        flat = abs(float(inward @ b_end)) >= abs(float(inward @ n_end))
        if flat:
            inner_c = outer_c = hw_c
        elif float(inward @ n_end) > 0.0:
            inner_c, outer_c = th_c * (1.0 - belly), th_c * belly
        else:
            inner_c, outer_c = th_c * belly, th_c * (1.0 - belly)
        # neighbouring turns touch when inner(theta) + outer(theta + 2 pi)
        # equals the radial gap r(theta) - r(theta + 2 pi)
        end_ratio = k ** float(curl.turns)
        if curl.kind != "log":
            end_ratio = max(end_ratio, 0.08)
        if curl.start_radius is not None:
            r0 = float(curl.start_radius)
        else:
            # gap to the next inner turn at the start, as a fraction of r0
            g0 = (1.0 - k) if curl.kind == "log" else min((1.0 - end_ratio) / float(curl.turns), 0.95)
            r0 = (inner_c + (1.0 - g0) * outer_c) / (g0 * fill)
            if not flat:
                r0 = max(r0, 0.8 * hw_c)
        r1 = float(curl.end_radius) if curl.end_radius is not None else r0 * end_ratio
        arm = cv.spiral_arm(
            base[-1], t_end, axis, turns=curl.turns, start_radius=r0, end_radius=r1,
            kind=curl.kind, lift=lift, samples_per_turn=48,
        )
        pts = np.concatenate([base, arm.points[1:]], axis=0)
        tan = cv.tangents(pts)
        nb = len(base)
        tan[: nb - 1] = fr.tangents[: nb - 1]
        nrm_c = cv.rmf_normals(pts[nb - 1:], tan[nb - 1:], n_end)
        nrm = np.concatenate([fr.normals[: nb - 1], nrm_c], axis=0)
        # cross-section sizes inside the curl: self-similar with the radius,
        # limited so that neighbouring turns touch (fill) and taper to the tip
        w = arm.theta / arm.theta[-1]
        x0 = 1.0 - float(np.clip(curl.tip_fraction, 0.02, 1.0))
        xt = np.clip((w - x0) / (1.0 - x0), 0.0, 1.0)
        tip_taper = np.maximum(1.0 - xt * xt, 0.0)
        rel = arm.radius / r0
        gap = arm.radius * (1.0 - arm.inner_ratio)
        used = np.maximum((inner_c + arm.inner_ratio * outer_c) * rel, 1e-12)
        limit = np.minimum(fill * gap / used, 1.0) * _LOD_CURL_FILL[lod]
        # ease the limit in over the first quarter turn so the size stays
        # continuous where the curl leaves the base spine
        e = np.clip(arm.theta / (0.5 * math.pi), 0.0, 1.0)
        ease = e * e * (3.0 - 2.0 * e)
        radial = 1.0 + (limit - 1.0) * ease
        if flat:
            hw_s = hw_c * rel * radial * tip_taper
            th_s = th_c * rel * tip_taper
        else:
            th_s = th_c * rel * radial * tip_taper
            hw_s = hw_c * np.sqrt(rel) * tip_taper
        hw = np.concatenate([hw_b, hw_s[1:]])
        th = np.concatenate([th_b, th_s[1:]])
        root_value = width * float(wp(np.array([0.0]))[0])
        tip_value = 0.0

    curl_start = None if curl is None else len(base) - 1
    cum = cv.cumulative_length(pts)
    length = float(cum[-1])
    s = cum / length
    twist = _twist_angles(spec.twist, s)
    if twist is not None:
        nrm = cv.normalize(cv.rotate_about_axis(nrm, tan, twist))
    nrm = cv.normalize(nrm - np.einsum("ij,ij->i", nrm, tan)[:, None] * tan)
    bin_ = np.cross(tan, nrm)

    top = th * (1.0 - belly)
    bottom = th * belly

    # fold-over protection: limit extents to a fraction of the bend radius
    seg = np.maximum(np.diff(cum), 1e-12)
    dt = np.diff(tan, axis=0) / seg[:, None]
    kvec = np.zeros_like(pts)
    kvec[1:-1] = 0.5 * (dt[:-1] + dt[1:])
    if len(pts) >= 6:
        # the one-sided end tangents halve the curvature next to the ends
        kvec[0] = kvec[1] = kvec[2]
        kvec[-1] = kvec[-2] = kvec[-3]
    else:
        kvec[0], kvec[-1] = kvec[1], kvec[-2]
    kb = np.abs(np.einsum("ij,ij->i", kvec, bin_))
    kn = np.einsum("ij,ij->i", kvec, nrm)
    with np.errstate(divide="ignore"):
        hw = np.minimum(hw, _FOLD_LIMIT / np.maximum(kb, 1e-9))
        top = np.minimum(top, _FOLD_LIMIT / np.maximum(kn, 1e-9))
        bottom = np.minimum(bottom, _FOLD_LIMIT / np.maximum(-kn, 1e-9))

    # silhouette curvature: spine bend plus the curvature of the outline that
    # comes from the width profile; its square root integrates to the number
    # of chords needed for a given chord error
    kappa = np.linalg.norm(kvec, axis=1)
    hw_s = np.gradient(hw, cum)
    hw_ss = np.abs(np.gradient(hw_s, cum))
    kernel = np.ones(7) / 7.0
    hw_ss = np.convolve(np.pad(hw_ss, 3, mode="edge"), kernel, mode="valid")
    k_eff = np.minimum(kappa + hw_ss, 4.0 / max(float(hw.max()), 1e-6))
    root_k = np.sqrt(np.maximum(k_eff, 0.0))
    measure = np.concatenate([[0.0], np.cumsum(0.5 * (root_k[:-1] + root_k[1:]) * seg)])
    return _Path(
        points=pts, tangents=tan, normals=nrm, binormals=bin_, s=s, length=length,
        half_width=hw, top=top, bottom=bottom, measure=measure,
        root_value=root_value, tip_value=tip_value,
        curl_start=curl_start, curl_turns=0.0 if curl is None else float(curl.turns),
    )


# ---------------------------------------------------------------------------
# resolution / LOD
# ---------------------------------------------------------------------------

def _check_lod(lod: int) -> int:
    if lod not in range(LOD_COUNT):
        raise ValueError(f"lod must be 0..{LOD_COUNT - 1}, got {lod!r}")
    return int(lod)


def _end_modes(spec: LockSpec, path: _Path) -> tuple[str, str]:
    root = spec.root
    if root == "auto":
        root = "point" if path.root_value < _POINT_EPS else "cap"
    tip = spec.tip
    if tip == "auto":
        tip = "point" if path.tip_value < _POINT_EPS else "cap"
    return root, tip


def _resolution(spec: LockSpec, path: _Path, lod: int) -> tuple[int, int, int]:
    """``(base spans, curl spans, ring vertices)`` for a lock at a LOD."""
    if spec.segments is not None:
        base = int(spec.segments)
    else:
        # chord error tolerance relative to the lock width
        tol = _CHORD_TOLERANCE * float(spec.width) / max(float(spec.detail), 1e-3)
        base = int(math.ceil(float(path.measure[-1]) / math.sqrt(8.0 * tol))) + 3
        base = int(np.clip(base, 6, _MAX_AUTO_SPANS))
    ring = 4 if spec.ribbon else min(int(spec.ring), _LOD_RING_MAX[lod])

    def total_spans(level: int) -> int:
        n = max(_LOD_SPAN_MIN[level], int(math.ceil(base * _LOD_SPAN_SCALE[level] - 1e-9)))
        return min(n, max(base, _LOD_SPAN_MIN[level]))

    if path.curl_start is None:
        return total_spans(lod), 0, ring
    # split between the base spine and the curl by silhouette measure, but
    # never let the curl drop below a minimum angular resolution
    total = max(float(path.measure[-1]), 1e-12)
    frac = 1.0 - float(path.measure[path.curl_start]) / total

    def split(level: int) -> tuple[int, int]:
        spans = total_spans(level)
        n_curl = int(round(spans * frac))
        if spec.segments is None:
            n_curl = max(n_curl, int(math.ceil(path.curl_turns * _LOD_CURL_SPANS_PER_TURN[level])))
        n_curl = max(n_curl, 2)
        return max(spans - n_curl, 2), n_curl

    n_base, n_curl = split(lod)
    if lod > 0:
        # with explicit ``segments`` the minimum applies only below LOD0 and
        # never beyond the LOD0 counts (keeps LODs monotonic)
        b0, c0 = split(0)
        if spec.segments is not None:
            n_curl = max(n_curl, int(math.ceil(path.curl_turns * _LOD_CURL_SPANS_PER_TURN[lod])))
        n_base, n_curl = min(n_base, b0), min(n_curl, c0)
    return n_base, n_curl, ring


def lock_resolution(spec: LockSpec, lod: int = 0) -> tuple[int, int]:
    """``(lengthwise spans, ring vertices)`` used for ``spec`` at ``lod``."""
    lod = _check_lod(lod)
    n_base, n_curl, ring = _resolution(spec, _lock_path(spec, lod), lod)
    return n_base + n_curl, ring


def _triangle_count(spans: int, ring: int, root: str, tip: str) -> int:
    points = (root == "point") + (tip == "point")
    caps = (root == "cap") + (tip == "cap")
    return 2 * ring * (spans - points) + ring * points + ring * caps


def lock_triangle_count(spec: LockSpec, lod: int = 0) -> int:
    """Triangle count of ``build_lock(spec, lod)`` without building the mesh."""
    lod = _check_lod(lod)
    path = _lock_path(spec, lod)
    n_base, n_curl, ring = _resolution(spec, path, lod)
    root, tip = _end_modes(spec, path)
    return _triangle_count(n_base + n_curl, ring, root, tip)


def total_triangle_count(specs: Iterable[LockSpec], lod: int = 0) -> int:
    """Sum of :func:`lock_triangle_count` over many specs."""
    return int(sum(lock_triangle_count(s, lod) for s in specs))


def _quantile_indices(path: _Path, i0: int, i1: int, spans: int) -> np.ndarray:
    """Fractional dense indices of ``spans + 1`` stations between ``i0`` and ``i1``."""
    ds = np.diff(path.s[i0:i1 + 1])
    dmeas = np.diff(path.measure[i0:i1 + 1])
    w_arc, w_meas = 0.25, 0.75
    total = float(dmeas.sum())
    density = np.zeros(i1 - i0)
    if total < 1e-9:
        w_arc = 1.0
    else:
        density += w_meas * dmeas / total
    density += w_arc * ds / max(float(ds.sum()), 1e-12)
    cdf = np.concatenate([[0.0], np.cumsum(density)])
    cdf /= cdf[-1]
    q = np.linspace(0.0, 1.0, spans + 1)
    idx = np.interp(q, cdf, np.arange(i0, i1 + 1, dtype=np.float64))
    idx[0], idx[-1] = float(i0), float(i1)
    return idx


def _stations(path: _Path, n_base: int, n_curl: int) -> np.ndarray:
    """Fractional dense indices of all stations (adaptive spacing).

    Stations follow the integral of sqrt(silhouette curvature): equal chord
    error everywhere, so bends, curls and blunt ends get more spans than
    straight stretches and low LODs keep the silhouette as well as possible.
    The base spine and the curl are sampled separately so a curl always
    keeps its minimum angular resolution.
    """
    m = len(path.points)
    if path.curl_start is None or n_curl == 0:
        return _quantile_indices(path, 0, m - 1, n_base)
    a = _quantile_indices(path, 0, path.curl_start, n_base)
    b = _quantile_indices(path, path.curl_start, m - 1, n_curl)
    return np.concatenate([a, b[1:]])


def _interp_rows(a: np.ndarray, idx: np.ndarray) -> np.ndarray:
    i0 = np.clip(np.floor(idx).astype(int), 0, len(a) - 2)
    f = idx - i0
    if a.ndim == 1:
        return a[i0] * (1.0 - f) + a[i0 + 1] * f
    return a[i0] * (1.0 - f)[:, None] + a[i0 + 1] * f[:, None]


# ---------------------------------------------------------------------------
# builder
# ---------------------------------------------------------------------------

def build_lock(spec: LockSpec, lod: int = 0, lock_id: int | None = None) -> LockMesh:
    """Build the mesh of one lock.

    Parameters
    ----------
    spec : the lock description.
    lod : 0 (full detail) .. 3 (very low).  Lower LODs use fewer lengthwise
        spans (60 %, 35 %, 20 % of LOD0) and smaller rings (LOD1: 6, LOD2/3: 4
        vertices) sampled from the same dense curve, so the silhouette stays.
    lock_id : id written to the ``lock_id`` attribute (default: ``spec.lock_id``
        or 0).

    Returns
    -------
    LockMesh : watertight, outward-wound shell with smooth normals, attributes
    ``lock_id``, ``s``, ``t``, ``side`` and per-corner UVs (``u = t``,
    ``v = s``).

    Notes
    -----
    Vertex layout: ``[root apex] + rings (n_ring each, in order of t) +
    [tip apex]``.  The root apex is the pointed root itself or the centre of
    the flat root cap; likewise at the tip.

    Self-intersection: rings never fold (extents are clamped to 85 % of the
    bend radius).  In a spiral curl neighbouring turns touch at ``fill=1``
    (hairline interpenetration along the touching edges), stay clear for
    ``fill <= 0.9`` or with ``lift`` of about the lock thickness, and overlap
    on purpose for ``fill > 1`` and at LOD2 / LOD3 (band widened x1.2 / x1.4
    to hide the chord gaps of the coarse spiral).
    """
    lod = _check_lod(lod)
    path = _lock_path(spec, lod)
    n_base, n_curl, n_ring = _resolution(spec, path, lod)
    spans = n_base + n_curl
    root_mode, tip_mode = _end_modes(spec, path)
    if lock_id is None:
        lock_id = 0 if spec.lock_id is None else int(spec.lock_id)

    idx = _stations(path, n_base, n_curl)
    c = _interp_rows(path.points, idx)
    tan = cv.normalize(_interp_rows(path.tangents, idx))
    nrm = _interp_rows(path.normals, idx)
    nrm = cv.normalize(nrm - np.einsum("ij,ij->i", nrm, tan)[:, None] * tan)
    bin_ = np.cross(tan, nrm)
    s_st = _interp_rows(path.s, idx)
    s_st[0], s_st[-1] = 0.0, 1.0
    hw = np.maximum(_interp_rows(path.half_width, idx), _MIN_HALF)
    top = np.maximum(_interp_rows(path.top, idx), _MIN_HALF * 0.5)
    bot = np.maximum(_interp_rows(path.bottom, idx), 0.0)
    if (spec.ribbon or spec.belly > 0.0):
        bot = np.maximum(bot, _MIN_HALF * 0.5)

    if spec.ribbon:
        t_col, x_col, y_col = _cross_section(4, 0.0, 1.0, 1)
    else:
        t_col, x_col, y_col = _cross_section(n_ring, spec.ridge, spec.edge, spec.ring_bottom)
    n_ring = len(t_col)

    first = 1 if root_mode == "point" else 0
    last = spans - 1 if tip_mode == "point" else spans
    ring_st = np.arange(first, last + 1)
    n_rings = len(ring_st)
    if n_rings < 1:
        raise ValueError(f"lock {spec.name!r}: not enough spans ({spans}) for the end modes")

    yy = np.where(y_col[None, :] >= 0.0, top[ring_st, None] * y_col[None, :],
                  bot[ring_st, None] * y_col[None, :])
    rings = (
        c[ring_st, None, :]
        + (hw[ring_st, None] * x_col[None, :])[..., None] * bin_[ring_st, None, :]
        + yy[..., None] * nrm[ring_st, None, :]
    )
    n_v = n_rings * n_ring + 2
    verts = np.empty((n_v, 3))
    # apexes: the pointed end itself, or the centroid of the end ring for a
    # flat cap (the centroid never coincides with a ring vertex, even when
    # the underside is completely flat)
    verts[0] = c[0] if root_mode == "point" else rings[0].mean(axis=0)
    verts[1:-1] = rings.reshape(-1, 3)
    verts[-1] = c[-1] if tip_mode == "point" else rings[-1].mean(axis=0)
    apex_root, apex_tip = 0, n_v - 1

    s_attr = np.empty(n_v, dtype=np.float32)
    t_attr = np.empty(n_v, dtype=np.float32)
    side = np.empty(n_v, dtype=np.float32)
    s_attr[0], s_attr[-1] = 0.0, 1.0
    t_attr[0] = t_attr[-1] = 0.5
    side[0] = side[-1] = 0.0
    s_attr[1:-1] = np.repeat(s_st[ring_st], n_ring)
    t_attr[1:-1] = np.tile(t_col, n_rings)
    side[1:-1] = np.tile(y_col, n_rings)

    j0 = np.arange(n_ring)
    j1 = (j0 + 1) % n_ring
    u0 = t_col
    u1 = np.concatenate([t_col[1:], [1.0]])

    # quads between consecutive rings: (a_j, b_j, b_j+1, a_j+1)
    quads = np.zeros((0, 4), dtype=np.int32)
    quad_uv = np.zeros((0, 4, 2))
    if n_rings > 1:
        r = np.arange(n_rings - 1)
        a = 1 + r[:, None] * n_ring
        b = a + n_ring
        quads = np.stack(
            [a + j0[None, :], b + j0[None, :], b + j1[None, :], a + j1[None, :]], axis=-1
        ).reshape(-1, 4)
        va = s_st[ring_st[:-1]][:, None] + np.zeros((1, n_ring))
        vb = s_st[ring_st[1:]][:, None] + np.zeros((1, n_ring))
        uu0 = np.broadcast_to(u0[None, :], va.shape)
        uu1 = np.broadcast_to(u1[None, :], va.shape)
        quad_uv = np.stack(
            [
                np.stack([uu0, va], axis=-1),
                np.stack([uu0, vb], axis=-1),
                np.stack([uu1, vb], axis=-1),
                np.stack([uu1, va], axis=-1),
            ],
            axis=2,
        ).reshape(-1, 4, 2)

    # end fans: root (apex, r_j, r_j+1), tip (r_j, apex, r_j+1)
    first_ring = 1 + j0
    first_ring_next = 1 + j1
    last_ring = 1 + (n_rings - 1) * n_ring + j0
    last_ring_next = 1 + (n_rings - 1) * n_ring + j1
    tris_root = np.stack(
        [np.full(n_ring, apex_root), first_ring, first_ring_next], axis=1
    )
    tris_tip = np.stack([last_ring, np.full(n_ring, apex_tip), last_ring_next], axis=1)
    tris = np.concatenate([tris_root, tris_tip], axis=0)
    um = 0.5 * (u0 + u1)
    v_first = np.full(n_ring, s_st[ring_st[0]])
    v_last = np.full(n_ring, s_st[ring_st[-1]])
    uv_root = np.stack(
        [
            np.stack([um, np.zeros(n_ring)], axis=-1),
            np.stack([u0, v_first], axis=-1),
            np.stack([u1, v_first], axis=-1),
        ],
        axis=1,
    )
    uv_tip = np.stack(
        [
            np.stack([u0, v_last], axis=-1),
            np.stack([um, np.ones(n_ring)], axis=-1),
            np.stack([u1, v_last], axis=-1),
        ],
        axis=1,
    )
    tri_uv = np.concatenate([uv_root, uv_tip], axis=0)

    mesh = LockMesh(
        vertices=verts,
        quads=quads,
        tris=tris,
        attrs={
            "lock_id": np.full(n_v, int(lock_id), dtype=np.int32),
            "s": s_attr,
            "t": t_attr,
            "side": side,
        },
        quad_uv=quad_uv,
        tri_uv=tri_uv,
        name=spec.name,
        group=spec.group,
        color_role=spec.color_role,
        bone=spec.bone,
        lock_id=int(lock_id),
        lod=lod,
        stations=s_st,
        spine=c,
        spine_tangents=tan,
        spine_normals=nrm,
        spine_binormals=bin_,
        half_width=hw,
        length=path.length,
    )
    mesh.normals = vertex_normals(mesh.vertices, mesh.triangles())
    # mean girth of the cross-section (m) for UV rectangle aspect
    ring_pts = rings
    girth = np.linalg.norm(ring_pts - np.roll(ring_pts, -1, axis=1), axis=2).sum(axis=1)
    mesh.rect_size = (float(girth.mean()), float(path.length))
    return mesh


def assign_ids(specs: Sequence[LockSpec], start_id: int = 0) -> list[LockSpec]:
    """Give every spec without an explicit ``lock_id`` the next free id.

    Ids are assigned in list order starting at ``start_id`` (skipping ids that
    are already taken), so the result is deterministic.  Raises on duplicates.
    """
    taken = [s.lock_id for s in specs if s.lock_id is not None]
    if len(set(taken)) != len(taken):
        raise ValueError("duplicate explicit lock_id values in spec list")
    used = set(taken)
    out = []
    nxt = int(start_id)
    for sp in specs:
        if sp.lock_id is None:
            while nxt in used:
                nxt += 1
            used.add(nxt)
            sp = sp.replace(lock_id=nxt)
        out.append(sp)
    return out


def build_locks(specs: Sequence[LockSpec], lod: int = 0, start_id: int = 0) -> list[LockMesh]:
    """Build many locks.  Ids come from :func:`assign_ids` (list order)."""
    names = [s.name for s in specs]
    if len(set(names)) != len(names):
        dup = sorted({n for n in names if names.count(n) > 1})
        raise ValueError(f"duplicate lock names: {dup[:5]}")
    return [build_lock(s, lod=lod) for s in assign_ids(specs, start_id)]


def merge_locks(lock_meshes: Sequence[LockMesh]) -> MeshData:
    """Merge lock meshes into one :class:`MeshData`.

    ``info["locks"]`` lists, per lock: name, lock_id, group, color_role, bone,
    vertex range ``[v0, v1)``, triangle count, length and rect_size.
    """
    merged = merge_meshes(lock_meshes)
    table = []
    v0 = 0
    for m in lock_meshes:
        table.append(
            {
                "name": m.name,
                "lock_id": m.lock_id,
                "group": m.group,
                "color_role": m.color_role,
                "bone": m.bone,
                "v0": v0,
                "v1": v0 + m.n_vertices,
                "triangles": m.triangle_count,
                "length": m.length,
                "rect_size": m.rect_size,
            }
        )
        v0 += m.n_vertices
    merged.info["locks"] = table
    return merged


# ---------------------------------------------------------------------------
# convenience constructors
# ---------------------------------------------------------------------------

def away_from(point: Vec3) -> Callable[[np.ndarray], np.ndarray]:
    """Up-hint callable: the top face looks away from ``point``.

    Use with ``up_mode="track"`` (or the default ``"root"``) to aim the flat
    face of a lock outward from the body centre::

        LockSpec(..., up=locks.away_from((0, 0.02, 0.08)), up_mode="track")
    """
    c = np.asarray(point, dtype=np.float64).reshape(3)

    def hint(points: np.ndarray) -> np.ndarray:
        return np.asarray(points, dtype=np.float64) - c

    return hint


def away_from_axis(point: Vec3, axis: Vec3) -> Callable[[np.ndarray], np.ndarray]:
    """Up-hint callable: the top face looks radially away from a line
    (through ``point`` along ``axis``), e.g. the long axis of a tail."""
    c = np.asarray(point, dtype=np.float64).reshape(3)
    a = np.asarray(axis, dtype=np.float64).reshape(3)
    a = a / np.linalg.norm(a)

    def hint(points: np.ndarray) -> np.ndarray:
        rel = np.asarray(points, dtype=np.float64) - c
        return rel - (rel @ a)[:, None] * a

    return hint


def from_root(
    name: str,
    root: Vec3,
    direction: Vec3,
    length: float,
    width: float,
    bend_deg: float = 0.0,
    toward: Vec3 = (0.0, 0.0, -1.0),
    **fields,
) -> LockSpec:
    """Quick lock from a root point, a growth direction and a length.

    The spine is a circular arc of arc length ``length`` (meters) that leaves
    ``root`` along ``direction`` and bends by ``bend_deg`` degrees toward
    ``toward`` (default: droops down).  Any other :class:`LockSpec` field can
    be passed as a keyword (``up=...``, ``width_profile=...``, ``curl=...``).
    """
    spine = cv.arc_from(root, direction, length, bend_deg=bend_deg, toward=toward, n=33)
    fields.setdefault("spine_kind", "polyline")
    return LockSpec(name=name, spine=spine, width=width, **fields)


# ---------------------------------------------------------------------------
# transforms, mirroring, scattering
# ---------------------------------------------------------------------------

def _transform_up(up, rot: np.ndarray, matrix: np.ndarray):
    if up is None:
        return None
    if callable(up):
        inv = np.linalg.inv(matrix)

        def wrapped(points: np.ndarray, _f=up, _inv=inv, _rot=rot) -> np.ndarray:
            local = cv.transform_points(points, _inv)
            return np.asarray(_f(local), dtype=np.float64) @ _rot.T

        return wrapped
    return np.asarray(up, dtype=np.float64) @ rot.T


def transform_spec(spec: LockSpec, matrix: np.ndarray, name: str | None = None) -> LockSpec:
    """Apply a 4x4 rigid transform with uniform scale to a spec.

    Spine points, up hints and an explicit curl axis are transformed; width,
    thickness, curl radii and lift are multiplied by the scale factor.
    Mirroring matrices are rejected - use :func:`mirror_spec`.
    """
    m = np.asarray(matrix, dtype=np.float64).reshape(4, 4)
    lin = m[:3, :3]
    det = float(np.linalg.det(lin))
    if det <= 0:
        raise ValueError("transform_spec does not accept mirroring matrices; use mirror_spec")
    scale = det ** (1.0 / 3.0)
    rot = lin / scale
    if not np.allclose(rot @ rot.T, np.eye(3), atol=1e-6):
        raise ValueError("transform_spec needs rotation + uniform scale (no shear / non-uniform scale)")
    curl = spec.curl
    if curl is not None:
        curl = replace(
            curl,
            start_radius=None if curl.start_radius is None else curl.start_radius * scale,
            end_radius=None if curl.end_radius is None else curl.end_radius * scale,
            lift=curl.lift * scale,
            plane_normal=None
            if curl.plane_normal is None
            else np.asarray(curl.plane_normal, dtype=np.float64) @ rot.T,
        )
    return spec.replace(
        name=spec.name if name is None else name,
        spine=cv.transform_points(spec.spine, m),
        width=spec.width * scale,
        thickness=None if spec.thickness is None else spec.thickness * scale,
        up=_transform_up(spec.up, rot, m),
        up_end=None if spec.up_end is None else np.asarray(spec.up_end, dtype=np.float64) @ rot.T,
        curl=curl,
    )


def place(
    spec: LockSpec,
    position: Vec3,
    forward: Vec3,
    up: Vec3 = (0.0, 0.0, 1.0),
    scale: float = 1.0,
    name: str | None = None,
) -> LockSpec:
    """Move a canonical-space prototype into the world.

    The prototype's root (origin) goes to ``position``, its +Y (length) axis
    to ``forward`` and its +Z (top face) toward ``up``.  If the prototype has
    no up hint, +Z of canonical space is used, so the top face really points
    toward ``up``.
    """
    if spec.up is None:
        spec = spec.replace(up=(0.0, 0.0, 1.0))
    return transform_spec(spec, cv.place_matrix(position, forward, up, scale), name=name)


_SIDE_RE = re.compile(r"([._])([LR])$")


def _mirror_name(name: str) -> str:
    m = _SIDE_RE.search(name)
    if m:
        other = "R" if m.group(2) == "L" else "L"
        return name[: m.start()] + m.group(1) + other
    return name + ".R"


def mirror_spec(spec: LockSpec, name: str | None = None) -> LockSpec:
    """Mirror a spec across the X=0 plane (left <-> right).

    The result builds the exact mirror image of the original lock: spine and
    up hints are mirrored, twist and flat-curl direction are reversed.  A point
    ``(s, t)`` on the original corresponds to ``(s, 1 - t)`` on the mirror.
    The name gets its ``.L`` / ``.R`` suffix swapped (or ``.R`` appended) and
    ``mirror_of`` records the source name.
    """
    def mx(v):
        a = np.array(v, dtype=np.float64)
        a[..., 0] *= -1.0
        return a

    up = spec.up
    if callable(up):
        def up_m(points: np.ndarray, _f=up) -> np.ndarray:
            return mx(_f(mx(points)))
    elif up is None:
        up_m = None
    else:
        up_m = mx(up)

    twist = spec.twist
    if np.ndim(twist) == 0:
        twist_m = -float(twist)
    else:
        k = np.asarray(twist, dtype=np.float64).copy()
        k[:, 1] *= -1.0
        twist_m = k

    curl = spec.curl
    if curl is not None:
        if curl.plane_normal is not None:
            curl = replace(curl, plane_normal=-mx(curl.plane_normal))
        elif curl.mode == "flat":
            curl = replace(curl, direction=-curl.direction)
        else:
            curl = replace(curl, lift=-curl.lift)

    return spec.replace(
        name=_mirror_name(spec.name) if name is None else name,
        spine=cv.mirror_points_x(spec.spine),
        up=up_m,
        up_end=None if spec.up_end is None else mx(spec.up_end),
        twist=twist_m,
        curl=curl,
        mirror_of=spec.name,
        lock_id=None,
    )


def mirror_specs(
    specs: Sequence[LockSpec],
    center_tol: float = 1e-6,
    suffix: bool = True,
) -> list[LockSpec]:
    """Return ``specs`` plus mirrored copies, pairs adjacent (L then R).

    Specs whose whole spine lies on the X=0 plane (within ``center_tol``
    meters) are centre locks and are not duplicated.  With ``suffix=True``
    originals that do not already end in ``.L`` / ``.R`` get ``.L`` appended
    (the original is assumed to be on the creature's left, +X).  Because pairs
    are adjacent, :func:`build_locks` gives them consecutive ids (L = n,
    R = n + 1), deterministically.
    """
    out: list[LockSpec] = []
    for sp in specs:
        if float(np.max(np.abs(sp.spine[:, 0]))) <= center_tol:
            out.append(sp)
            continue
        left = sp
        if suffix and not _SIDE_RE.search(sp.name):
            left = sp.replace(name=sp.name + ".L")
        out.append(left)
        out.append(mirror_spec(left))
    return out


def _variation(value: Variation, u: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """Evaluate a per-copy variation: constant, (lo, hi) random range or f(u)."""
    if callable(value):
        return np.array([float(value(float(x))) for x in u])
    arr = np.asarray(value, dtype=np.float64)
    if arr.ndim == 0:
        return np.full(len(u), float(arr))
    if arr.shape == (2,):
        return rng.uniform(arr[0], arr[1], size=len(u))
    if arr.shape == (len(u),):
        return arr.copy()
    raise ValueError(
        "variation must be a number, a (lo, hi) range, a callable f(u) or one value per copy"
    )


def _finish_copy(
    spec: LockSpec, width_scale: float, spine_jitter: float, rng: np.random.Generator
) -> LockSpec:
    changes = {}
    if width_scale != 1.0:
        changes["width"] = spec.width * width_scale
        if spec.thickness is not None:
            changes["thickness"] = spec.thickness * width_scale
    if spine_jitter > 0.0:
        seed = int(rng.integers(0, 2**31 - 1))
        if spec.spine_kind == "polyline":
            changes["spine"] = cv.jitter_points(spec.spine, spine_jitter, seed)
        else:
            # move control points (root stays), keeps the curve smooth
            off = cv.make_rng(seed).uniform(-1.0, 1.0, size=spec.spine.shape)
            w = np.linspace(0.0, 1.0, len(spec.spine))[:, None]
            changes["spine"] = spec.spine + spine_jitter * off * w
    return spec.replace(**changes) if changes else spec


def fan(
    proto: LockSpec,
    count: int,
    *,
    origin: Vec3 = (0.0, 0.0, 0.0),
    axis: Vec3 = (0.0, 1.0, 0.0),
    start_deg: float = -45.0,
    end_deg: float = 45.0,
    scale: Variation = 1.0,
    width_scale: Variation = 1.0,
    angle_jitter_deg: float = 0.0,
    spine_jitter: float = 0.0,
    seed: int = 0,
    name: str | None = None,
) -> list[LockSpec]:
    """Array copies of ``proto`` rotated about an axis (ear fans, tail fans, ruffs).

    Copy ``i`` is rotated about ``axis`` through ``origin`` by an angle that
    runs from ``start_deg`` to ``end_deg`` (right-handed about ``axis``); the
    prototype is used where it stands at angle 0.  For a full ring use
    ``start_deg=0, end_deg=360 * (count - 1) / count``.

    ``scale`` (overall size about ``origin``) and ``width_scale`` (width and
    thickness only) accept a number, a ``(lo, hi)`` random range, a callable
    ``f(u)`` with ``u`` = 0..1 across the fan, or one value per copy.
    ``angle_jitter_deg`` and ``spine_jitter`` (meters, root stays fixed) add
    seeded randomness.  Names are ``"{name}_{i:02d}"``.
    """
    if count < 1:
        raise ValueError("fan count must be >= 1")
    rng = cv.make_rng(seed)
    base = proto.name if name is None else name
    u = np.linspace(0.0, 1.0, count) if count > 1 else np.array([0.5])
    angles = start_deg + (end_deg - start_deg) * u
    if angle_jitter_deg:
        angles = angles + rng.uniform(-angle_jitter_deg, angle_jitter_deg, size=count)
    scales = _variation(scale, u, rng)
    wscales = _variation(width_scale, u, rng)
    o = np.asarray(origin, dtype=np.float64).reshape(3)
    out = []
    for i in range(count):
        rot = cv.rotation_matrix(axis, math.radians(float(angles[i])))
        m = np.eye(4)
        m[:3, :3] = rot * scales[i]
        m[:3, 3] = o - m[:3, :3] @ o
        sp = transform_spec(proto, m, name=f"{base}_{i:02d}")
        out.append(_finish_copy(sp, float(wscales[i]), spine_jitter, rng))
    return out


def row(
    proto: LockSpec,
    guide: Vec3,
    count: int | None = None,
    *,
    forward: Vec3 | Callable[[float, np.ndarray, np.ndarray], Vec3] = (0.0, 0.0, 1.0),
    up: Vec3 | Callable[[float, np.ndarray, np.ndarray], Vec3] = (0.0, -1.0, 0.0),
    overlap: float = 0.4,
    scale: Variation = 1.0,
    width_scale: Variation = 1.0,
    tilt_deg: float = 0.0,
    stagger: float = 0.0,
    angle_jitter_deg: float = 0.0,
    spine_jitter: float = 0.0,
    seed: int = 0,
    name: str | None = None,
) -> list[LockSpec]:
    """Place copies of a canonical-space prototype along a guide curve.

    The prototype must be modelled in canonical lock space (root at the
    origin, growing along +Y, top face +Z; see ``curves.bent_spine``).  Copy
    roots are spaced uniformly in arc length along ``guide`` ((N, 3) polyline).

    Parameters
    ----------
    count : number of copies.  ``None`` derives it from ``overlap``:
        neighbours overlap by that fraction of the prototype width (shingles /
        feathers), i.e. spacing = ``width * (1 - overlap)``.
    forward, up : growth direction and top-face direction of each copy: a
        constant vector or a callable ``f(u, point, tangent) -> vector`` where
        ``u`` is 0..1 along the guide.
    tilt_deg : rotates each copy about its own growth axis so that one edge
        lifts over the neighbour (roof-tile layering).
    stagger : alternate copies are pushed along their ``up`` by +-stagger/2
        meters to avoid coplanar overlap.
    scale, width_scale, angle_jitter_deg, spine_jitter, seed : as in :func:`fan`.
    """
    g = cv.as_points(guide)
    if len(g) < 2:
        raise ValueError("row guide needs at least 2 points")
    length = cv.curve_length(g)
    if count is None:
        spacing = max(proto.width * (1.0 - float(np.clip(overlap, 0.0, 0.95))), 1e-6)
        count = max(int(math.ceil(length / spacing)) + 1, 2)
    if count < 1:
        raise ValueError("row count must be >= 1")
    rng = cv.make_rng(seed)
    base = proto.name if name is None else name
    u = np.linspace(0.0, 1.0, count) if count > 1 else np.array([0.5])
    pos = cv.sample_at(g, u)
    dense_t = cv.tangents(g)
    cum = cv.cumulative_length(g) / max(length, 1e-12)
    tan = cv.normalize(np.stack([np.interp(u, cum, dense_t[:, k]) for k in range(3)], axis=1))
    scales = _variation(scale, u, rng)
    wscales = _variation(width_scale, u, rng)
    out = []
    for i in range(count):
        f = forward(float(u[i]), pos[i], tan[i]) if callable(forward) else forward
        w = up(float(u[i]), pos[i], tan[i]) if callable(up) else up
        basis = cv.basis_matrix(f, w)
        fwd, upv = basis[:, 1], basis[:, 2]
        ang = math.radians(tilt_deg)
        if angle_jitter_deg:
            ang += math.radians(float(rng.uniform(-angle_jitter_deg, angle_jitter_deg)))
        if ang:
            upv = cv.rotate_about_axis(upv, fwd, ang)
        p = pos[i] + upv * (stagger * (0.5 if i % 2 else -0.5))
        sp = place(proto, p, fwd, upv, float(scales[i]), name=f"{base}_{i:02d}")
        out.append(_finish_copy(sp, float(wscales[i]), spine_jitter, rng))
    return out
