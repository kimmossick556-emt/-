"""Canonical game-asset meshes of the ice squirrel.

The shipped asset has exactly two meshes per LOD, each with one material:

``fur``   everything opaque: fused body, paw pads, eye / lash / nose / mouth
          shells and every fur lock (material ``M_IceSquirrel_Fur``);
``wind``  the translucent wind ribbons (material ``M_IceSquirrel_Wind``,
          alpha blended, double sided).

:func:`build_asset` merges the parts of ``assemble.assemble(lod)`` into these
two meshes in a fixed, deterministic order.  UV layout, texture baking, skin
weights, morph targets and export all work on these meshes, so their vertex,
quad and triangle order is the contract between those steps: never reorder,
weld or split them downstream.

Face order follows ``MeshData`` / ``petforge.bl.mesh_object``: all quads first,
then all triangles.  Per-corner data (UVs) therefore comes as two arrays,
``(n_quads, 4, 2)`` and ``(n_tris, 3, 2)``.

Per-vertex attributes of the merged meshes (``mesh.attrs``):

``part_id``     index into ``AssetMesh.spans``
``lock_id``     creature-wide lock id (``-1`` for non-lock vertices)
``s``, ``t``    lock coordinates: ``s`` 0 root .. 1 tip, ``t`` 0..1 around
``side``        lock side: +1 top face .. -1 underside (0 for non-locks)
``part``        index of the dominant SDF scene part (body vertices, else -1)
``part_group``  0 head, 1 torso, 2 leg, 3 tail (body vertices, else -1)
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

import numpy as np

from petforge.mesh import MeshData, merge_meshes

from . import assemble as _assemble
from . import common
from .common import Part

#: part groups that go into the translucent ``wind`` mesh; everything else is ``fur``
WIND_GROUPS = ("ribbon",)
MESH_KEYS = ("fur", "wind")
OBJECT_NAMES = {"fur": "IceSquirrel_Fur", "wind": "IceSquirrel_Wind"}
MATERIAL_NAMES = {"fur": "M_IceSquirrel_Fur", "wind": "M_IceSquirrel_Wind"}


@dataclass
class PartSpan:
    """Where one part sits inside a merged asset mesh (half-open ranges)."""

    index: int
    name: str
    group: str
    kind: str
    v0: int
    v1: int
    q0: int
    q1: int
    t0: int
    t1: int
    part: Part = field(repr=False, default=None)


@dataclass
class AssetMesh:
    """One merged, export-ready mesh (``fur`` or ``wind``)."""

    key: str
    mesh: MeshData
    spans: list[PartSpan]
    #: palette role per face, quads first then triangles (flat preview colours)
    face_roles: list[str]

    def span(self, name: str) -> PartSpan:
        for sp in self.spans:
            if sp.name == name:
                return sp
        raise KeyError(name)

    @property
    def quad_part(self) -> np.ndarray:
        """Span index of every quad."""
        out = np.empty(self.mesh.n_quads, dtype=np.int32)
        for sp in self.spans:
            out[sp.q0:sp.q1] = sp.index
        return out

    @property
    def tri_part(self) -> np.ndarray:
        """Span index of every triangle."""
        out = np.empty(self.mesh.n_tris, dtype=np.int32)
        for sp in self.spans:
            out[sp.t0:sp.t1] = sp.index
        return out


def _merge(key: str, parts: list[Part]) -> AssetMesh:
    spans: list[PartSpan] = []
    meshes: list[MeshData] = []
    q_roles: list[str] = []
    t_roles: list[str] = []
    v = q = t = 0
    for i, p in enumerate(parts):
        m = p.mesh
        mm = MeshData(vertices=m.vertices, quads=m.quads, tris=m.tris, normals=m.normals,
                      attrs=dict(m.attrs), quad_uv=m.quad_uv, tri_uv=m.tri_uv)
        mm.attrs["part_id"] = np.full(m.n_vertices, i, dtype=np.int32)
        meshes.append(mm)
        spans.append(PartSpan(i, p.name, p.group, p.kind, v, v + m.n_vertices, q, q + m.n_quads,
                              t, t + m.n_tris, p))
        v, q, t = v + m.n_vertices, q + m.n_quads, t + m.n_tris
        qr, tr = common.face_roles(p)
        q_roles.extend(qr)
        t_roles.extend(tr)
    merged = merge_meshes(meshes, attr_defaults={"lock_id": -1, "part": -1, "part_group": -1})
    if merged.normals is None:
        merged.normals = merged.compute_normals()
    return AssetMesh(key=key, mesh=merged, spans=spans, face_roles=q_roles + t_roles)


def build_asset(lod: int = 0, bp=None, assembly: Optional[_assemble.Assembly] = None) -> dict[str, AssetMesh]:
    """The two canonical meshes ``{"fur": AssetMesh, "wind": AssetMesh}`` at ``lod``.

    Parts are taken group by group in ``common.GROUP_ORDER`` and, inside a
    group, in assembly order.  ``wind`` may be empty at low LODs (zero spans).
    """
    asm = _assemble.assemble(lod, bp) if assembly is None else assembly
    ordered = [p for members in asm.groups().values() for p in members]
    fur = [p for p in ordered if p.group not in WIND_GROUPS]
    wind = [p for p in ordered if p.group in WIND_GROUPS]
    out = {"fur": _merge("fur", fur)}
    out["wind"] = _merge("wind", wind) if wind else AssetMesh("wind", MeshData(vertices=np.zeros((0, 3))), [], [])
    return out


def to_blender(assets: dict[str, AssetMesh], *, reset: bool = True, collection: str = "ice_squirrel") -> dict[str, object]:
    """One Blender object per non-empty asset mesh (``IceSquirrel_Fur`` / ``IceSquirrel_Wind``).

    Vertex and face order equal the ``MeshData`` order; no materials are assigned.
    """
    from petforge import bl

    if reset:
        bl.reset_scene()
    objs: dict[str, object] = {}
    for key in MESH_KEYS:
        am = assets.get(key)
        if am is None or am.mesh.n_vertices == 0:
            continue
        objs[key] = bl.mesh_object(OBJECT_NAMES[key], am.mesh, collection=collection)
    return objs


def describe(assets: dict[str, AssetMesh]) -> str:
    """Short text table of the asset meshes (for logs)."""
    lines = []
    for key in MESH_KEYS:
        am = assets[key]
        m = am.mesh
        lines.append(f"{key}: {m.n_vertices} verts, {m.n_quads} quads, {m.n_tris} tris, "
                     f"{m.triangle_count} triangles, {len(am.spans)} parts")
        groups: dict[str, int] = {}
        for sp in am.spans:
            groups[sp.group] = groups.get(sp.group, 0) + 1
        lines.append("    " + ", ".join(f"{g} x{n}" for g, n in groups.items()))
    return "\n".join(lines)
