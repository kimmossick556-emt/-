"""Assemble the whole ice squirrel from its part modules.

``assemble(lod=0)`` runs every part module, applies the blueprint's LOD rules,
gives every lock a creature-wide id and returns an :class:`Assembly`.
``to_blender(assembly)`` puts it into the current Blender scene as one object
per group with flat palette preview materials (one material per palette role,
assigned per face).

Group names (= object names in Blender, in this order)::

    body  pad  eye  lash  nose  mouth
    ear  ear_tuft  crest  brow  cheek
    ruff  body_tuft  haunch_swirl
    tail_curl  tail_lock  ribbon

No Blender import happens until ``to_blender`` is called (a cache miss of the
base body mesh needs ``bpy`` for the quad remesh, though).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

import numpy as np

from petforge.mesh import MeshData, merge_meshes

from . import blueprint as _blueprint
from . import body, common, face, fur_body, fur_head, ribbons, tail
from .common import GROUP_ORDER, Part

#: part modules in build order
MODULES = (body, face, fur_head, fur_body, tail, ribbons)

#: palette roles rendered glossy / translucent in the preview materials
GLOSSY_ROLES = {"pad_blue", "nose", "sclera", "iris_upper", "iris_lower", "iris_mid", "iris_rim",
                "pupil", "eye_highlight", "lash_navy"}
RIBBON_ROLES = {"ribbon": 0.42, "ribbon_stripe": 0.5, "ribbon_rim": 0.9}


@dataclass
class Assembly:
    """All parts of the creature at one LOD."""

    lod: int
    parts: list[Part] = field(default_factory=list)
    bp: object = None

    def groups(self) -> dict[str, list[Part]]:
        """Parts by group, in :data:`common.GROUP_ORDER` (unknown groups last)."""
        out: dict[str, list[Part]] = {}
        names = list(GROUP_ORDER) + sorted({p.group for p in self.parts} - set(GROUP_ORDER))
        for g in names:
            members = [p for p in self.parts if p.group == g]
            if members:
                out[g] = members
        return out

    def part(self, name: str) -> Part:
        for p in self.parts:
            if p.name == name:
                return p
        raise KeyError(name)

    def triangle_counts(self) -> dict[str, int]:
        """Triangles per group."""
        return {g: int(sum(p.triangle_count for p in ps)) for g, ps in self.groups().items()}

    @property
    def total_triangles(self) -> int:
        return int(sum(p.triangle_count for p in self.parts))

    def bounds(self, groups: Optional[list[str]] = None, exclude: tuple[str, ...] = ()) -> tuple[np.ndarray, np.ndarray]:
        """Axis-aligned bounds of the chosen groups (default: everything)."""
        sel = [p for p in self.parts if (groups is None or p.group in groups) and p.group not in exclude]
        lo = np.min([p.mesh.vertices.min(axis=0) for p in sel], axis=0)
        hi = np.max([p.mesh.vertices.max(axis=0) for p in sel], axis=0)
        return lo, hi

    def merged(self, group: str) -> tuple[MeshData, list[str]]:
        """One mesh for a group plus the palette role of every face
        (quads first, then triangles - the order ``bl.mesh_object`` uses)."""
        members = self.groups()[group]
        mesh = merge_meshes([p.mesh for p in members], attr_defaults={"lock_id": -1})
        q_roles: list[str] = []
        t_roles: list[str] = []
        for p in members:
            q, t = common.face_roles(p)
            q_roles.extend(q)
            t_roles.extend(t)
        return mesh, q_roles + t_roles


def _base_name(name: str) -> str:
    return name[:-2] if name.endswith(("_L", "_R")) else name


def _apply_lod_rules(bp, parts: list[Part], lod: int) -> list[Part]:
    rules = bp.LOD_LOCK_RULES.get(f"LOD{lod}", {})
    drop = set(rules.get("drop_groups", []))
    keep_ribbons = rules.get("keep_ribbons")
    keep_locks = rules.get("keep_locks")
    out = []
    for p in parts:
        if p.kind != "lock":
            out.append(p)
            continue
        if keep_locks is not None:
            if p.name in keep_locks or _base_name(p.name) in keep_locks:
                out.append(p)
            continue
        if p.group in drop:
            continue
        if p.group == "ribbon" and keep_ribbons is not None and p.name not in keep_ribbons:
            continue
        out.append(p)
    return out


def assemble(lod: int = 0, bp=None) -> Assembly:
    """Build every part of the creature at ``lod`` (0 = full detail .. 3)."""
    bp = _blueprint if bp is None else bp
    parts: list[Part] = []
    for mod in MODULES:
        parts.extend(mod.build(bp, lod))
    parts = _apply_lod_rules(bp, parts, lod)
    names = [p.name for p in parts]
    dup = {n for n in names if names.count(n) > 1}
    if dup:
        raise ValueError(f"duplicate part names: {sorted(dup)}")
    # creature-wide lock ids in assembly order
    lock_id = 0
    for p in parts:
        if p.kind == "lock":
            p.mesh.attrs["lock_id"] = np.full(p.mesh.n_vertices, lock_id, dtype=np.int32)
            p.mesh.lock_id = lock_id
            p.meta["lock_id"] = lock_id
            lock_id += 1
    return Assembly(lod=lod, parts=parts, bp=bp)


# ---------------------------------------------------------------------------
# Blender
# ---------------------------------------------------------------------------

def preview_material(bp, role: str):
    """Flat palette preview material ``pal_<role>`` (created once per file)."""
    import bpy

    from petforge import bl

    name = f"pal_{role}"
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    color = bp.PALETTE_LINEAR[role]
    if role in RIBBON_ROLES:
        return bl.flat_material(name, color, roughness=0.4, alpha=RIBBON_ROLES[role], emission=0.35)
    if role == "eye_highlight":
        return bl.flat_material(name, color, roughness=0.3, emission=0.6)
    return bl.flat_material(name, color, roughness=0.35 if role in GLOSSY_ROLES else 0.85)


def to_blender(assembly: Optional[Assembly] = None, *, lod: int = 0, reset: bool = True,
               collection: str = "ice_squirrel") -> dict[str, object]:
    """Create one Blender object per group; returns ``{group: object}``.

    Faces get the flat palette material of their role.  Lock attributes
    (``lock_id``, ``s``, ``t``, ``side``) and per-corner UVs are kept.
    """
    from petforge import bl

    if assembly is None:
        assembly = assemble(lod)
    bp = assembly.bp
    if reset:
        bl.reset_scene()
    objs: dict[str, object] = {}
    for group in assembly.groups():
        mesh, roles = assembly.merged(group)
        used = list(dict.fromkeys(roles))
        obj = bl.mesh_object(group, mesh, collection=collection,
                             color=tuple(bp.PALETTE_LINEAR[used[0]]) + (1.0,))
        for role in used:
            obj.data.materials.append(preview_material(bp, role))
        index = {r: i for i, r in enumerate(used)}
        obj.data.polygons.foreach_set("material_index", np.array([index[r] for r in roles], dtype=np.int32))
        obj.data.update()
        objs[group] = obj
    return objs
