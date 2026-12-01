"""petforge.mesh - a tiny numpy mesh container and mesh sanity checks.

No Blender dependency.  All toolkit generators (locks, SDF meshing, Blender
read-back) exchange geometry as :class:`MeshData`.

Conventions
-----------
* Units are meters, Z is up, the creature faces -Y, its left side is +X.
* Faces are stored as two index arrays: ``quads`` (Q, 4) and ``tris`` (T, 3).
  Winding is counter-clockwise when seen from outside (outward normals).
* Per-vertex attributes live in ``attrs`` (name -> array with V rows).
* UVs are stored per face corner (``quad_uv`` (Q, 4, 2), ``tri_uv`` (T, 3, 2))
  so that vertices can stay welded across UV seams.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable, Mapping, Sequence

import numpy as np

__all__ = [
    "MeshData",
    "vertex_normals",
    "merge_meshes",
    "edge_report",
    "is_watertight",
    "signed_volume",
    "surface_area",
    "face_areas",
    "degenerate_face_count",
    "weld_vertices",
    "mirror_mesh_x",
]

_EMPTY_Q = np.zeros((0, 4), dtype=np.int32)
_EMPTY_T = np.zeros((0, 3), dtype=np.int32)


@dataclass
class MeshData:
    """Indexed polygon mesh (quads + triangles) with attributes.

    Attributes
    ----------
    vertices : (V, 3) float64, meters.
    quads : (Q, 4) int32 vertex indices, CCW seen from outside.
    tris : (T, 3) int32 vertex indices, CCW seen from outside.
    normals : (V, 3) float64 unit vertex normals or ``None``.
    attrs : per-vertex attributes, each array has V rows (float or int).
    quad_uv, tri_uv : per-corner UVs, ``(Q, 4, 2)`` / ``(T, 3, 2)`` or ``None``.
    info : free-form metadata (timings, names, ...).
    """

    vertices: np.ndarray
    quads: np.ndarray = field(default_factory=lambda: _EMPTY_Q.copy())
    tris: np.ndarray = field(default_factory=lambda: _EMPTY_T.copy())
    normals: np.ndarray | None = None
    attrs: dict[str, np.ndarray] = field(default_factory=dict)
    quad_uv: np.ndarray | None = None
    tri_uv: np.ndarray | None = None
    info: dict = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.vertices = np.ascontiguousarray(self.vertices, dtype=np.float64).reshape(-1, 3)
        self.quads = np.ascontiguousarray(self.quads, dtype=np.int32).reshape(-1, 4)
        self.tris = np.ascontiguousarray(self.tris, dtype=np.int32).reshape(-1, 3)
        if self.normals is not None:
            self.normals = np.ascontiguousarray(self.normals, dtype=np.float64).reshape(-1, 3)

    # ------------------------------------------------------------------ sizes
    @property
    def n_vertices(self) -> int:
        return int(self.vertices.shape[0])

    @property
    def n_quads(self) -> int:
        return int(self.quads.shape[0])

    @property
    def n_tris(self) -> int:
        return int(self.tris.shape[0])

    @property
    def n_faces(self) -> int:
        """Number of polygons (quads + triangles)."""
        return self.n_quads + self.n_tris

    @property
    def triangle_count(self) -> int:
        """Triangle count after triangulation (2 per quad + 1 per triangle)."""
        return 2 * self.n_quads + self.n_tris

    # --------------------------------------------------------------- queries
    def triangles(self) -> np.ndarray:
        """All faces as triangles, ``(2Q + T, 3)`` int32 (quads first)."""
        q = self.quads
        if len(q) == 0:
            return self.tris.copy()
        a = q[:, [0, 1, 2]]
        b = q[:, [0, 2, 3]]
        return np.concatenate([np.stack([a, b], axis=1).reshape(-1, 3), self.tris], axis=0)

    def triangle_uvs(self) -> np.ndarray | None:
        """Per-corner UVs matching :meth:`triangles`, ``(2Q + T, 3, 2)``."""
        if self.quad_uv is None and self.tri_uv is None:
            return None
        parts = []
        if self.n_quads:
            if self.quad_uv is None:
                raise ValueError("mesh has quads but no quad_uv")
            qa = self.quad_uv[:, [0, 1, 2]]
            qb = self.quad_uv[:, [0, 2, 3]]
            parts.append(np.stack([qa, qb], axis=1).reshape(-1, 3, 2))
        if self.n_tris:
            if self.tri_uv is None:
                raise ValueError("mesh has triangles but no tri_uv")
            parts.append(self.tri_uv)
        if not parts:
            return np.zeros((0, 3, 2))
        return np.concatenate(parts, axis=0)

    def faces_list(self) -> list[list[int]]:
        """Faces as python lists (quads first, then triangles)."""
        return self.quads.tolist() + self.tris.tolist()

    def bounds(self) -> tuple[np.ndarray, np.ndarray]:
        """Axis-aligned bounds ``(lo, hi)`` in meters."""
        if self.n_vertices == 0:
            raise ValueError("empty mesh has no bounds")
        return self.vertices.min(axis=0), self.vertices.max(axis=0)

    # ------------------------------------------------------------- utilities
    def copy(self) -> "MeshData":
        return MeshData(
            vertices=self.vertices.copy(),
            quads=self.quads.copy(),
            tris=self.tris.copy(),
            normals=None if self.normals is None else self.normals.copy(),
            attrs={k: v.copy() for k, v in self.attrs.items()},
            quad_uv=None if self.quad_uv is None else self.quad_uv.copy(),
            tri_uv=None if self.tri_uv is None else self.tri_uv.copy(),
            info=dict(self.info),
        )

    def compute_normals(self) -> np.ndarray:
        """(Re)compute smooth area-weighted vertex normals in place."""
        self.normals = vertex_normals(self.vertices, self.triangles())
        return self.normals

    def transformed(self, matrix: np.ndarray) -> "MeshData":
        """Return a copy transformed by a 4x4 matrix (rotation/scale/translation).

        Winding is flipped automatically when the matrix mirrors (det < 0).
        """
        m = np.asarray(matrix, dtype=np.float64).reshape(4, 4)
        out = self.copy()
        out.vertices = self.vertices @ m[:3, :3].T + m[:3, 3]
        if np.linalg.det(m[:3, :3]) < 0.0:
            out.quads = out.quads[:, ::-1].copy()
            out.tris = out.tris[:, ::-1].copy()
            if out.quad_uv is not None:
                out.quad_uv = out.quad_uv[:, ::-1].copy()
            if out.tri_uv is not None:
                out.tri_uv = out.tri_uv[:, ::-1].copy()
        if out.normals is not None:
            out.compute_normals()
        return out

    def validate(self) -> None:
        """Raise ``ValueError`` on out-of-range indices or mis-sized arrays."""
        v = self.n_vertices
        for name, f in (("quads", self.quads), ("tris", self.tris)):
            if f.size and (f.min() < 0 or f.max() >= v):
                raise ValueError(f"{name} reference vertices outside 0..{v - 1}")
        for name, a in self.attrs.items():
            if len(a) != v:
                raise ValueError(f"attribute {name!r} has {len(a)} rows, expected {v}")
        if self.normals is not None and len(self.normals) != v:
            raise ValueError("normals array does not match vertex count")
        if self.quad_uv is not None and self.quad_uv.shape != (self.n_quads, 4, 2):
            raise ValueError("quad_uv must have shape (Q, 4, 2)")
        if self.tri_uv is not None and self.tri_uv.shape != (self.n_tris, 3, 2):
            raise ValueError("tri_uv must have shape (T, 3, 2)")


# ---------------------------------------------------------------------------
# geometry helpers
# ---------------------------------------------------------------------------

def face_areas(vertices: np.ndarray, tris: np.ndarray) -> np.ndarray:
    """Triangle areas ``(T,)`` in square meters."""
    v = np.asarray(vertices, dtype=np.float64)
    t = np.asarray(tris)
    if len(t) == 0:
        return np.zeros(0)
    c = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
    return 0.5 * np.linalg.norm(c, axis=1)


def vertex_normals(vertices: np.ndarray, tris: np.ndarray) -> np.ndarray:
    """Smooth vertex normals, area-weighted average of triangle normals.

    Vertices without any (non-degenerate) face get ``(0, 0, 1)``.
    """
    v = np.asarray(vertices, dtype=np.float64)
    t = np.asarray(tris)
    n = np.zeros_like(v)
    if len(t):
        fn = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
        for k in range(3):
            np.add.at(n, t[:, k], fn)
    length = np.linalg.norm(n, axis=1)
    bad = length < 1e-20
    n[bad] = (0.0, 0.0, 1.0)
    length[bad] = 1.0
    return n / length[:, None]


def surface_area(mesh: MeshData) -> float:
    """Total surface area in square meters."""
    return float(face_areas(mesh.vertices, mesh.triangles()).sum())


def signed_volume(mesh: MeshData) -> float:
    """Signed enclosed volume (m^3); positive when faces are wound outward."""
    v = mesh.vertices
    t = mesh.triangles()
    if len(t) == 0:
        return 0.0
    a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
    return float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6.0)


def _directed_edges(mesh: MeshData) -> np.ndarray:
    """All directed polygon edges as an (E, 2) int64 array."""
    parts = []
    q = mesh.quads.astype(np.int64)
    if len(q):
        parts.append(np.stack([q, np.roll(q, -1, axis=1)], axis=2).reshape(-1, 2))
    t = mesh.tris.astype(np.int64)
    if len(t):
        parts.append(np.stack([t, np.roll(t, -1, axis=1)], axis=2).reshape(-1, 2))
    if not parts:
        return np.zeros((0, 2), dtype=np.int64)
    return np.concatenate(parts, axis=0)


def edge_report(mesh: MeshData) -> dict[str, int]:
    """Edge-manifold statistics of a mesh.

    Returns a dict with

    * ``edges``: number of distinct undirected edges,
    * ``boundary``: edges used by exactly one face (holes),
    * ``nonmanifold``: edges used by more than two faces,
    * ``inconsistent``: edges whose two faces disagree on winding
      (the same directed edge appears twice),
    * ``degenerate``: polygon edges whose two end points are the same vertex.

    A closed, consistently oriented 2-manifold has zeros everywhere except
    ``edges``.
    """
    e = _directed_edges(mesh)
    if len(e) == 0:
        return {"edges": 0, "boundary": 0, "nonmanifold": 0, "inconsistent": 0, "degenerate": 0}
    n = np.int64(max(mesh.n_vertices, 1))
    degenerate = int(np.count_nonzero(e[:, 0] == e[:, 1]))
    lo = np.minimum(e[:, 0], e[:, 1])
    hi = np.maximum(e[:, 0], e[:, 1])
    _, counts = np.unique(lo * n + hi, return_counts=True)
    _, dcounts = np.unique(e[:, 0] * n + e[:, 1], return_counts=True)
    return {
        "edges": int(len(counts)),
        "boundary": int(np.count_nonzero(counts == 1)),
        "nonmanifold": int(np.count_nonzero(counts > 2)),
        "inconsistent": int(np.count_nonzero(dcounts > 1)),
        "degenerate": degenerate,
    }


def is_watertight(mesh: MeshData) -> bool:
    """True when the mesh is a closed, consistently oriented edge-manifold."""
    r = edge_report(mesh)
    return (
        r["edges"] > 0
        and r["boundary"] == 0
        and r["nonmanifold"] == 0
        and r["inconsistent"] == 0
        and r["degenerate"] == 0
    )


def degenerate_face_count(mesh: MeshData, area_eps: float = 1e-14) -> int:
    """Number of triangles (after triangulation) with area below ``area_eps`` m^2."""
    return int(np.count_nonzero(face_areas(mesh.vertices, mesh.triangles()) < area_eps))


def weld_vertices(
    vertices: np.ndarray, faces: np.ndarray, tol: float = 1e-9
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Merge vertices closer than ``tol`` (grid quantisation) and drop collapsed faces.

    Returns ``(new_vertices, new_faces, index_map)`` where ``index_map[i]`` is
    the new index of old vertex ``i``.  Unreferenced vertices are removed.
    """
    v = np.asarray(vertices, dtype=np.float64)
    f = np.asarray(faces)
    key = np.round(v / tol).astype(np.int64)
    _, first, inverse = np.unique(key, axis=0, return_index=True, return_inverse=True)
    inverse = inverse.reshape(-1)
    f2 = inverse[f]
    k = f2.shape[1]
    keep = np.ones(len(f2), dtype=bool)
    for i in range(k):
        for j in range(i + 1, k):
            keep &= f2[:, i] != f2[:, j]
    f2 = f2[keep]
    used = np.zeros(len(first), dtype=bool)
    used[f2.reshape(-1)] = True
    remap = np.cumsum(used) - 1
    new_v = v[first][used]
    new_f = remap[f2].astype(np.int32)
    index_map = remap[inverse]
    index_map = np.where(used[inverse], index_map, -1)
    return new_v, new_f, index_map


def merge_meshes(
    meshes: Iterable[MeshData],
    attr_defaults: Mapping[str, float] | None = None,
) -> MeshData:
    """Concatenate meshes into one (no welding between them).

    Attributes missing on some inputs are filled with ``attr_defaults[name]``
    (default 0).  Normals are kept only if every input has them, UVs likewise.
    """
    meshes = [m for m in meshes if m is not None and m.n_vertices > 0]
    if not meshes:
        return MeshData(vertices=np.zeros((0, 3)))
    attr_defaults = dict(attr_defaults or {})
    names: list[str] = []
    for m in meshes:
        for k in m.attrs:
            if k not in names:
                names.append(k)
    offsets = np.cumsum([0] + [m.n_vertices for m in meshes])
    verts = np.concatenate([m.vertices for m in meshes], axis=0)
    quads = np.concatenate([m.quads + off for m, off in zip(meshes, offsets)], axis=0)
    tris = np.concatenate([m.tris + off for m, off in zip(meshes, offsets)], axis=0)
    have_n = all(m.normals is not None for m in meshes)
    normals = np.concatenate([m.normals for m in meshes], axis=0) if have_n else None
    attrs: dict[str, np.ndarray] = {}
    for name in names:
        proto = next(m.attrs[name] for m in meshes if name in m.attrs)
        cols = []
        for m in meshes:
            if name in m.attrs:
                cols.append(np.asarray(m.attrs[name]))
            else:
                shape = (m.n_vertices,) + proto.shape[1:]
                cols.append(np.full(shape, attr_defaults.get(name, 0), dtype=proto.dtype))
        attrs[name] = np.concatenate(cols, axis=0)
    have_uv = all(
        (m.n_quads == 0 or m.quad_uv is not None) and (m.n_tris == 0 or m.tri_uv is not None)
        for m in meshes
    )
    quad_uv = tri_uv = None
    if have_uv:
        quad_uv = np.concatenate(
            [m.quad_uv if m.quad_uv is not None else np.zeros((0, 4, 2)) for m in meshes], axis=0
        )
        tri_uv = np.concatenate(
            [m.tri_uv if m.tri_uv is not None else np.zeros((0, 3, 2)) for m in meshes], axis=0
        )
    return MeshData(
        vertices=verts, quads=quads, tris=tris, normals=normals, attrs=attrs,
        quad_uv=quad_uv, tri_uv=tri_uv,
    )


def mirror_mesh_x(mesh: MeshData) -> MeshData:
    """Mirror a mesh across the X=0 plane (winding fixed, attributes kept)."""
    m = np.diag([-1.0, 1.0, 1.0, 1.0])
    return mesh.transformed(m)


def as_triangle_soup(mesh: MeshData) -> tuple[np.ndarray, np.ndarray]:
    """Convenience: ``(vertices, triangles)`` arrays for external libraries."""
    return mesh.vertices, mesh.triangles()


def concat_index_ranges(counts: Sequence[int]) -> np.ndarray:
    """Start offsets for consecutive blocks of the given sizes, shape (len + 1,)."""
    return np.concatenate([[0], np.cumsum(np.asarray(counts, dtype=np.int64))])
