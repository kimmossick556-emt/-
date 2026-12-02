"""Fused plush base body of the ice squirrel.

The head, torso, legs and tail core are smooth-blended SDF primitives taken
from ``blueprint.BODY_VOLUMES``.  The field is meshed with marching cubes and
quad-remeshed (X-symmetric QuadriFlow) into the clean base mesh every fur lock
grows out of.  The expensive mesh is cached under ``build/ice_squirrel/cache``
keyed by a hash of all parameters.

Public API
----------
``base_scene(bp)``             -> ``petforge.sdf.Scene`` of the blueprint volumes only (memoized)
``build_scene(bp)``            -> the full body field: volumes + sculpted fur (no Blender needed)
``field(bp)``                  -> same full scene, memoized per process
``sculpt_parts(bp)``           -> extra SDF parts contributed by the part modules (see below)
``base_mesh(bp, lod=0)``       -> ``MeshData`` (cached; needs ``bpy`` on a cache miss)
``build(bp, lod=0)``           -> ``[Part]``: the body plus the paw-pad shells
``PART_GROUPS``                -> scene part name -> blueprint volume group
"""
from __future__ import annotations

import hashlib
import importlib
import json
import os
from typing import Optional

import numpy as np

from petforge import meshing, sdf
from petforge.mesh import MeshData

from . import common
from .common import Part

#: bump to invalidate cached base meshes when the meshing code changes
_CACHE_VERSION = 4

#: marching-cubes cell (m) and quad count of the base mesh per LOD
LOD_CELL = (0.0016, 0.002, 0.0025, 0.003)
LOD_FACES = (12000, 5600, 2200, 800)

#: part modules that may contribute sculpted fur to the fused body.  A module
#: takes part by defining ``sculpt(bp, base) -> list[dict]`` where ``base`` is
#: :func:`base_scene` (blueprint volumes only, useful for surface queries) and
#: every dict describes one SDF part:
#:
#: ``name``   unique part name (mirrored parts become ``name.L`` / ``name.R``)
#: ``node``   ``petforge.sdf`` node in world space (model mirrored parts on +X)
#: ``group``  ``"head"``, ``"torso"``, ``"leg"`` or ``"tail"`` (skinning / palette region)
#: ``blend``  smooth-union radius in meters (default 0.006)
#: ``mirror`` also add the X-mirrored copy (default False)
#: ``op``     ``"union"`` (default) or ``"subtract"``
#: ``pair_blend`` blend between the two mirrored copies (default: ``blend``)
#:
#: Keep the fused body X-symmetric (centre parts on X = 0, everything else
#: mirrored): the quad remesh, UV mirroring and rigging rely on it.
SCULPT_MODULES = ("fur_head", "fur_body", "tail")

_REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CACHE_DIR = os.path.join(_REPO, "build", "ice_squirrel", "cache")

_SCENES: dict[int, sdf.Scene] = {}
_BASE_SCENES: dict[int, sdf.Scene] = {}
_SCULPTS: dict[int, list] = {}
_GROUP_ORDER = {"head": 0, "torso": 1, "leg": 2, "tail": 3}


def volume_node(v) -> sdf.SDF:
    """SDF node of one ``blueprint.Volume`` (as defined, i.e. the +X copy)."""
    if v.kind == "ellipsoid":
        node = sdf.ellipsoid(v.radii)
        if any(abs(a) > 1e-9 for a in v.rot_deg):
            node = node.rotated(v.rot_deg)
        return node.at(v.center)
    if v.kind == "capsule":
        if abs(v.r0 - v.r1) < 1e-9:
            return sdf.capsule(v.p0, v.p1, v.r0)
        return sdf.round_cone(v.p0, v.p1, v.r0, v.r1)
    raise ValueError(f"volume {v.name!r}: unknown kind {v.kind!r}")


def base_scene(bp) -> sdf.Scene:
    """Scene of the blueprint volumes only (no sculpted fur), memoized.

    Mirrored volumes become ``name.L`` / ``name.R`` parts, so the field is
    exactly X-symmetric as long as centre volumes sit on X = 0.
    """
    key = id(bp)
    if key not in _BASE_SCENES:
        sc = sdf.Scene()
        for v in bp.BODY_VOLUMES:
            sc.add(v.name, volume_node(v), blend=v.blend, mirror=v.mirror,
                   pair_blend=getattr(v, "pair_blend", None))
        _BASE_SCENES[key] = sc
    return _BASE_SCENES[key]


def sculpt_parts(bp) -> list[dict]:
    """Sculpted-fur SDF parts from the ``sculpt(bp, base)`` hooks of :data:`SCULPT_MODULES`."""
    key = id(bp)
    if key not in _SCULPTS:
        base = base_scene(bp)
        out: list[dict] = []
        for modname in SCULPT_MODULES:
            mod = importlib.import_module(f"{__package__}.{modname}")
            fn = getattr(mod, "sculpt", None)
            if fn is None:
                continue
            for d in fn(bp, base):
                if d.get("group") not in _GROUP_ORDER:
                    raise ValueError(f"sculpt part {d.get('name')!r} of {modname}: group must be one of "
                                     f"{sorted(_GROUP_ORDER)}")
                out.append(dict(d))
        _SCULPTS[key] = out
    return _SCULPTS[key]


def build_scene(bp) -> sdf.Scene:
    """The fused body field: blueprint volumes, then the sculpted-fur parts."""
    sc = sdf.Scene()
    for v in bp.BODY_VOLUMES:
        sc.add(v.name, volume_node(v), blend=v.blend, mirror=v.mirror,
               pair_blend=getattr(v, "pair_blend", None))
    for d in sculpt_parts(bp):
        sc.add(d["name"], d["node"], op=d.get("op", "union"), blend=float(d.get("blend", 0.006)),
               mirror=bool(d.get("mirror", False)), pair_blend=d.get("pair_blend"))
    return sc


def field(bp) -> sdf.Scene:
    """Memoized :func:`build_scene` (one scene per blueprint module)."""
    key = id(bp)
    if key not in _SCENES:
        _SCENES[key] = build_scene(bp)
    return _SCENES[key]


def part_groups(bp) -> dict[str, str]:
    """Scene part name -> group (head, torso, leg, tail)."""
    out: dict[str, str] = {}
    for v in bp.BODY_VOLUMES:
        for n in ([f"{v.name}.L", f"{v.name}.R"] if v.mirror else [v.name]):
            out[n] = v.group
    for d in sculpt_parts(bp):
        for n in ([f"{d['name']}.L", f"{d['name']}.R"] if d.get("mirror") else [d["name"]]):
            out[n] = d["group"]
    return out


def _field_fingerprint(sc: sdf.Scene) -> str:
    """Content hash of a field: its values on a fixed pseudo-random point set."""
    rng = np.random.default_rng(20240607)
    lo = np.array([-0.22, -0.20, -0.03])
    hi = np.array([0.22, 0.36, 0.36])
    pts = lo + rng.random((6000, 3)) * (hi - lo)
    vals = np.round(np.asarray(sc(pts), dtype=np.float64), 6)
    return hashlib.sha1(vals.tobytes()).hexdigest()


def _params_hash(bp, cell: float, faces: int) -> str:
    blob = json.dumps({"v": _CACHE_VERSION, "field": _field_fingerprint(field(bp)), "cell": cell,
                       "faces": faces}, sort_keys=True)
    return hashlib.sha1(blob.encode()).hexdigest()[:16]


def base_mesh(bp, lod: int = 0, *, cell: Optional[float] = None, target_faces: Optional[int] = None,
              cache: bool = True, verbose: bool = False) -> MeshData:
    """Quad base mesh of the fused body (cached on disk).

    ``info`` carries ``part_names`` and the mesh has the per-vertex attributes
    ``part`` (index of the dominant scene part) and ``part_group`` (0 head,
    1 torso, 2 leg, 3 tail).
    """
    cell = LOD_CELL[lod] if cell is None else float(cell)
    faces = LOD_FACES[lod] if target_faces is None else int(target_faces)
    sc = field(bp)
    key = _params_hash(bp, cell, faces)
    path = os.path.join(CACHE_DIR, f"body_{key}.npz")
    if cache and os.path.exists(path):
        z = np.load(path)
        mesh = MeshData(vertices=z["vertices"], quads=z["quads"], tris=z["tris"], normals=z["normals"])
        mesh.info.update({"cache": path, "cached": True})
    else:
        hi = meshing.mesh_sdf(sc, cell=cell, verbose=verbose)
        mesh = meshing.quad_remesh(hi, faces, field=sc, symmetric=bool(hi.info.get("symmetric")),
                                   verbose=verbose)
        if cache:
            os.makedirs(CACHE_DIR, exist_ok=True)
            np.savez_compressed(path, vertices=mesh.vertices, quads=mesh.quads, tris=mesh.tris,
                                normals=mesh.normals)
        mesh.info.update({"cache": path, "cached": False})
    w = sc.weights(mesh.vertices)
    names = sc.part_names
    groups = part_groups(bp)
    order = _GROUP_ORDER
    part = np.argmax(w, axis=1).astype(np.int32)
    mesh.attrs["part"] = part
    mesh.attrs["part_group"] = np.array([order[groups[names[i]]] for i in part], dtype=np.int32)
    mesh.info["part_names"] = names
    return mesh


# ---------------------------------------------------------------------------
# flat palette regions of the base body (blockout preview of the markings)
# ---------------------------------------------------------------------------

def _body_face_roles(bp, mesh: MeshData, faces: np.ndarray) -> list[str]:
    """Palette role per face from simple position / normal rules."""
    if len(faces) == 0:
        return []
    names = mesh.info["part_names"]
    v = mesh.vertices
    c = v[faces].mean(axis=1)
    n = mesh.normals[faces].mean(axis=1)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    # majority part of the face = part of its first vertex is good enough here
    part = np.array([names[i] for i in mesh.attrs["part"][faces[:, 0]]], dtype=object)
    base = np.array([p.split(".")[0] for p in part], dtype=object)
    roles = np.full(len(faces), "fur_white", dtype=object)

    # hind feet: periwinkle sock up to the ankle
    sock = float(bp.MARKINGS["hind_socks"]["height"])
    roles[((base == "hindfoot") | (base == "hindtoes")) & (c[:, 2] < sock)] = "toe_blue"
    # forepaws: the sculpted toe bumps and the paw front are pale blue
    paw = bp.ANCHORS["forepaw_L"]
    tips = (base == "forepaw") & (c[:, 1] < paw[1] - 0.006) & (c[:, 2] < float(bp.MARKINGS["fore_toes"]["height"]) + 0.004)
    roles[tips | (base == "foretoes")] = "toe_blue_light"

    # tail: dark head-facing front of the upper plume, blue grooves between the
    # swirl turns (rules live in tail.body_face_roles)
    tail = np.array([b.startswith("tail") for b in base])
    if tail.any():
        from . import tail as _tail
        roles[tail] = _tail.body_face_roles(bp, c[tail], n[tail])

    # forehead blaze: periwinkle flame from between the brows up into the crest
    blaze = bp.MARKINGS["forehead_blaze"]
    z0 = float(blaze["bottom_point"][2])
    z1 = float(bp.ANCHORS["skull_top"][2]) + 0.004
    t = np.clip((c[:, 2] - z0) / max(z1 - z0, 1e-9), 0.0, 1.0)
    half = 0.5 * float(blaze["width_top"]) * t ** 0.75
    head = np.asarray(mesh.attrs["part_group"])[faces[:, 0]] == _GROUP_ORDER["head"]   # volumes + sculpted head fluff
    on_blaze = head & (c[:, 2] > z0) & (np.abs(c[:, 0]) < half) & (c[:, 1] < float(bp.ANCHORS["skull_top"][1]) + 0.012)
    roles[on_blaze & (t < 0.55)] = "mid_blue"
    roles[on_blaze & (t >= 0.55)] = "crest_blue"
    # mane tier behind the cheek fluff: cool pale shade, so it separates from the white cheeks
    roles[head & np.array([b.startswith("mane") for b in base]) & ~on_blaze] = "fur_shade"

    # cool shade under the chin / belly (reads as soft occlusion in the flat preview)
    belly = np.array([b in ("chest", "belly", "haunch", "ruff_pad") for b in base])
    roles[belly & (n[:, 2] < -0.6)] = "fur_shade"
    # undersides of the sculpted ruff / skirt tufts: the same cool shade, so the tiers read
    fluff = np.array([b in ("ruff_c", "ruff_s", "skirt", "elbow_fluff") for b in base])
    roles[fluff & (n[:, 2] < -0.5)] = "fur_shade"
    return list(roles)


# ---------------------------------------------------------------------------
# paw pads (shell decals under the paws)
# ---------------------------------------------------------------------------

def _pad_parts(bp, sc: sdf.Scene) -> list[Part]:
    """Blue paw pads: one main pad and four toe beans under each paw."""
    pads = bp.PAW_PADS
    mw, ml = pads["main_pad_size"]
    bw, bl_ = pads["toe_bean_size"]
    parts: list[Part] = []
    down = (0.0, 0.0, -1.0)
    fwd = (0.0, -1.0, 0.0)          # decal "up" = toward the toes
    for paw, anchor, scale in (("forepaw", "forepaw_L", 1.0), ("hindpaw", "hindpaw_L", 1.08)):
        cx, cy, cz = bp.ANCHORS[anchor]
        items = [("main", (0.0, -0.0030 * scale), common.ellipse_outline(0.5 * mw * scale, 0.5 * ml * scale, 14))]
        for i, ang in enumerate((-47.0, -16.0, 16.0, 47.0)):
            a = np.radians(ang)
            pos = (0.0128 * scale * np.sin(a), (-0.0020 + 0.0124 * np.cos(a)) * scale)
            items.append((f"toe{i}", pos, common.ellipse_outline(0.5 * bw * scale, 0.5 * bl_ * scale, 10,
                                                                  rot_deg=-ang)))
        meshes = []
        for _name, (px, py), outline in items:
            # decal plane seen from below: u = viewer-right = creature's left (+X), v = toward toes
            center = (cx + px, cy - py, cz)
            meshes.append(common.decal(sc, center, down, fwd, outline, rings=2, offset=0.0005,
                                       dome=0.0008, standoff=0.02))
        from petforge.mesh import merge_meshes, mirror_mesh_x
        left = merge_meshes(meshes)
        left.compute_normals()
        right = mirror_mesh_x(left)
        for side, mesh in (("L", left), ("R", right)):
            parts.append(Part(name=f"pad_{paw}_{side}", group="pad", mesh=mesh, kind="shell",
                              color_role="pad_blue", bone=f"{paw}.{side}"))
    return parts


def build(bp, lod: int = 0) -> list[Part]:
    """Base body part (group ``body``) and paw-pad shells (group ``pad``)."""
    mesh = base_mesh(bp, lod)
    body = Part(name="body", group="body", mesh=mesh, kind="body", color_role="fur_white", bone="root")
    body.quad_roles = _body_face_roles(bp, mesh, mesh.quads)
    body.tri_roles = _body_face_roles(bp, mesh, mesh.tris)
    parts = [body]
    if lod <= 1:
        parts.extend(_pad_parts(bp, field(bp)))
    return parts
