"""petforge.bl - Blender (bpy) helpers.

Thin, predictable wrappers around the Blender 5.x Python API: scene reset,
numpy <-> mesh conversion with attributes, joining, preview materials,
collections and saving.  ``bpy`` is imported inside the functions, so the
module itself imports without Blender.

Run every Blender job in its own ``python3`` process and start it with
:func:`reset_scene`.

Example
-------
>>> from petforge import bl, locks                      # doctest: +SKIP
>>> bl.reset_scene()                                    # doctest: +SKIP
>>> mesh = locks.build_lock(spec)                       # doctest: +SKIP
>>> obj = bl.mesh_object("tail_01", mesh, collection="tail",
...                      material=bl.flat_material("white", (0.9, 0.93, 1.0)))  # doctest: +SKIP
>>> bl.save_blend("build/tail.blend")                   # doctest: +SKIP
"""
from __future__ import annotations

import os
from typing import Iterable, Mapping, Sequence

import numpy as np

from .mesh import MeshData

__all__ = [
    "reset_scene",
    "ensure_collection",
    "link_to_collection",
    "mesh_object",
    "update_mesh_vertices",
    "read_mesh",
    "join_objects",
    "duplicate_object",
    "delete_objects",
    "flat_material",
    "attribute_material",
    "assign_material",
    "set_object_color",
    "save_blend",
    "objects_bounds",
    "mesh_objects",
]

Color = Sequence[float]


def reset_scene(unit_scale: float = 1.0):
    """Start from an empty factory scene (no cube, camera or light).

    Sets metric units (1 unit = 1 m) and returns the active scene.
    """
    import bpy

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = float(unit_scale)
    return scene


def ensure_collection(name: str, parent=None):
    """Get or create a collection linked under ``parent`` (default: scene root)."""
    import bpy

    coll = bpy.data.collections.get(name)
    if coll is None:
        coll = bpy.data.collections.new(name)
    root = bpy.context.scene.collection if parent is None else parent
    if coll.name not in root.children:
        try:
            root.children.link(coll)
        except RuntimeError:
            pass  # already linked elsewhere in the hierarchy
    return coll


def link_to_collection(obj, collection=None):
    """Link ``obj`` to exactly one collection (name, collection or ``None`` =
    scene root), unlinking it from all others."""
    import bpy

    if isinstance(collection, str):
        collection = ensure_collection(collection)
    target = bpy.context.scene.collection if collection is None else collection
    for coll in list(obj.users_collection):
        if coll != target:
            coll.objects.unlink(obj)
    if obj.name not in target.objects:
        target.objects.link(obj)
    return obj


def _split_faces(faces) -> tuple[np.ndarray, np.ndarray]:
    """Split a faces argument into (quads, tris) index arrays."""
    if faces is None:
        return np.zeros((0, 4), np.int32), np.zeros((0, 3), np.int32)
    if isinstance(faces, np.ndarray) and faces.ndim == 2:
        if faces.shape[1] == 3:
            return np.zeros((0, 4), np.int32), faces.astype(np.int32)
        if faces.shape[1] == 4:
            return faces.astype(np.int32), np.zeros((0, 3), np.int32)
    quads = [f for f in faces if len(f) == 4]
    tris = [f for f in faces if len(f) == 3]
    if len(quads) + len(tris) != len(faces):
        raise ValueError("only triangles and quads are supported")
    return (
        np.asarray(quads, dtype=np.int32).reshape(-1, 4),
        np.asarray(tris, dtype=np.int32).reshape(-1, 3),
    )


def mesh_object(
    name: str,
    mesh: MeshData | np.ndarray,
    faces=None,
    *,
    attrs: Mapping[str, np.ndarray] | None = None,
    smooth: bool = True,
    custom_normals: bool = False,
    collection=None,
    material=None,
    color: Color | None = None,
    uv_name: str = "UVMap",
):
    """Create a mesh object from numpy data and link it to the scene.

    Parameters
    ----------
    name : object and mesh datablock name.
    mesh : a :class:`MeshData`, or an ``(V, 3)`` vertex array together with
        ``faces`` (``(F, 3)`` / ``(F, 4)`` array or a list of 3/4-tuples).
    attrs : extra per-vertex attributes (merged over ``mesh.attrs``).  Float
        arrays become FLOAT, integer arrays INT, ``(V, 3)`` FLOAT_VECTOR and
        ``(V, 4)`` FLOAT_COLOR point attributes.
    smooth : shade smooth (default) or flat.
    custom_normals : write ``mesh.normals`` as custom split normals (exact
        normals survive export); otherwise Blender computes smooth normals.
    collection : collection or collection name to link into (created on demand).
    material : material appended to the object (optional).
    color : RGBA or RGB object colour (used by "flat" preview renders).
    uv_name : name of the UV layer created from per-corner UVs, if present.

    Face order in Blender is quads first, then triangles (as in ``MeshData``).
    """
    import bpy

    if isinstance(mesh, MeshData):
        data = mesh
    else:
        quads, tris = _split_faces(faces)
        data = MeshData(vertices=np.asarray(mesh, dtype=np.float64), quads=quads, tris=tris)
    data.validate()
    v = data.vertices
    quads, tris = data.quads, data.tris
    nq, nt = len(quads), len(tris)

    me = bpy.data.meshes.new(name)
    me.vertices.add(len(v))
    me.vertices.foreach_set("co", v.astype(np.float32).ravel())
    loops = np.concatenate([quads.ravel(), tris.ravel()]).astype(np.int32)
    starts = np.concatenate([np.arange(nq) * 4, nq * 4 + np.arange(nt) * 3]).astype(np.int32)
    totals = np.concatenate([np.full(nq, 4), np.full(nt, 3)]).astype(np.int32)
    if len(loops):
        me.loops.add(len(loops))
        me.loops.foreach_set("vertex_index", loops)
        me.polygons.add(nq + nt)
        me.polygons.foreach_set("loop_start", starts)
        me.polygons.foreach_set("loop_total", totals)
    me.update(calc_edges=True)
    if me.validate(verbose=False):
        me.update(calc_edges=True)
    if len(me.polygons) != nq + nt:
        raise ValueError(
            f"mesh {name!r}: Blender removed {nq + nt - len(me.polygons)} invalid faces "
            "(duplicate or degenerate polygons in the input)"
        )

    if len(me.polygons):
        me.polygons.foreach_set("use_smooth", np.full(len(me.polygons), bool(smooth)))

    all_attrs = dict(data.attrs)
    if attrs:
        all_attrs.update(attrs)
    for key, arr in all_attrs.items():
        arr = np.asarray(arr)
        if len(arr) != len(v):
            raise ValueError(f"attribute {key!r} has {len(arr)} rows, expected {len(v)}")
        if arr.ndim == 1 and np.issubdtype(arr.dtype, np.integer):
            a = me.attributes.new(key, "INT", "POINT")
            a.data.foreach_set("value", arr.astype(np.int32))
        elif arr.ndim == 1:
            a = me.attributes.new(key, "FLOAT", "POINT")
            a.data.foreach_set("value", arr.astype(np.float32))
        elif arr.ndim == 2 and arr.shape[1] == 3:
            a = me.attributes.new(key, "FLOAT_VECTOR", "POINT")
            a.data.foreach_set("vector", arr.astype(np.float32).ravel())
        elif arr.ndim == 2 and arr.shape[1] == 4:
            a = me.attributes.new(key, "FLOAT_COLOR", "POINT")
            a.data.foreach_set("color", arr.astype(np.float32).ravel())
        else:
            raise ValueError(f"attribute {key!r}: unsupported shape {arr.shape}")

    if (nq == 0 or data.quad_uv is not None) and (nt == 0 or data.tri_uv is not None) and (
        data.quad_uv is not None or data.tri_uv is not None
    ):
        parts = []
        if nq:
            parts.append(data.quad_uv.reshape(-1, 2))
        if nt:
            parts.append(data.tri_uv.reshape(-1, 2))
        uv = me.uv_layers.new(name=uv_name)
        uv.data.foreach_set("uv", np.concatenate(parts).astype(np.float32).ravel())

    if custom_normals and data.normals is not None and len(me.polygons):
        me.normals_split_custom_set_from_vertices(data.normals.astype(np.float32).tolist())

    obj = bpy.data.objects.new(name, me)
    link_to_collection(obj, collection)
    if material is not None:
        me.materials.append(material)
    if color is not None:
        set_object_color(obj, color)
    return obj


def update_mesh_vertices(obj, vertices: np.ndarray) -> None:
    """Overwrite the vertex positions of an existing mesh object."""
    v = np.asarray(vertices, dtype=np.float32)
    if len(v) != len(obj.data.vertices):
        raise ValueError("vertex count does not match the mesh")
    obj.data.vertices.foreach_set("co", v.ravel())
    obj.data.update()


def read_mesh(obj, *, evaluated: bool = False, world_space: bool = True, attributes: bool = True) -> MeshData:
    """Read a Blender mesh object back into a :class:`MeshData`.

    Parameters
    ----------
    evaluated : read the mesh with modifiers applied.
    world_space : apply the object's world matrix to the vertices.
    attributes : copy FLOAT / INT / FLOAT_VECTOR point attributes.

    N-gons are fan-triangulated; per-corner UVs of the active layer are kept
    when the mesh has only triangles and quads.
    """
    import bpy

    if evaluated:
        dg = bpy.context.evaluated_depsgraph_get()
        eval_obj = obj.evaluated_get(dg)
        me = eval_obj.to_mesh()
    else:
        eval_obj = None
        me = obj.data
    try:
        nv = len(me.vertices)
        co = np.empty(nv * 3, dtype=np.float32)
        me.vertices.foreach_get("co", co)
        v = co.reshape(-1, 3).astype(np.float64)
        if world_space:
            m = np.array(obj.matrix_world, dtype=np.float64)
            v = v @ m[:3, :3].T + m[:3, 3]
        npoly = len(me.polygons)
        starts = np.empty(npoly, dtype=np.int32)
        totals = np.empty(npoly, dtype=np.int32)
        me.polygons.foreach_get("loop_start", starts)
        me.polygons.foreach_get("loop_total", totals)
        loops = np.empty(len(me.loops), dtype=np.int32)
        me.loops.foreach_get("vertex_index", loops)
        qsel = np.flatnonzero(totals == 4)
        tsel = np.flatnonzero(totals == 3)
        quads = loops[starts[qsel][:, None] + np.arange(4)[None, :]] if len(qsel) else np.zeros((0, 4), np.int32)
        tris = loops[starts[tsel][:, None] + np.arange(3)[None, :]] if len(tsel) else np.zeros((0, 3), np.int32)
        ngons = np.flatnonzero(totals > 4)
        extra = []
        for pi in ngons:
            idx = loops[starts[pi]: starts[pi] + totals[pi]]
            for k in range(1, len(idx) - 1):
                extra.append((idx[0], idx[k], idx[k + 1]))
        if extra:
            tris = np.concatenate([tris, np.asarray(extra, dtype=np.int32)], axis=0)

        out = MeshData(vertices=v, quads=quads, tris=tris)
        if attributes:
            for a in me.attributes:
                if a.domain != "POINT" or a.name.startswith(".") or a.name == "position":
                    continue
                if a.data_type == "FLOAT":
                    buf = np.empty(nv, dtype=np.float32)
                    a.data.foreach_get("value", buf)
                elif a.data_type == "INT":
                    buf = np.empty(nv, dtype=np.int32)
                    a.data.foreach_get("value", buf)
                elif a.data_type == "FLOAT_VECTOR":
                    buf = np.empty(nv * 3, dtype=np.float32)
                    a.data.foreach_get("vector", buf)
                    buf = buf.reshape(-1, 3)
                else:
                    continue
                out.attrs[a.name] = buf
        uv = me.uv_layers.active
        if uv is not None and len(ngons) == 0 and len(loops):
            buf = np.empty(len(loops) * 2, dtype=np.float32)
            uv.data.foreach_get("uv", buf)
            buf = buf.reshape(-1, 2).astype(np.float64)
            out.quad_uv = buf[starts[qsel][:, None] + np.arange(4)[None, :]] if len(qsel) else np.zeros((0, 4, 2))
            out.tri_uv = buf[starts[tsel][:, None] + np.arange(3)[None, :]] if len(tsel) else np.zeros((0, 3, 2))
        out.compute_normals()
        return out
    finally:
        if eval_obj is not None:
            eval_obj.to_mesh_clear()


def _override(objs, active):
    import bpy

    return bpy.context.temp_override(
        active_object=active,
        object=active,
        selected_objects=list(objs),
        selected_editable_objects=list(objs),
    )


def join_objects(objects: Iterable, name: str | None = None):
    """Join mesh objects into the first one (attributes and UVs are merged).

    Returns the joined object; the others are removed.
    """
    import bpy

    objs = [o for o in objects if o is not None]
    if not objs:
        raise ValueError("join_objects needs at least one object")
    target = objs[0]
    if len(objs) > 1:
        bpy.ops.object.select_all(action="DESELECT")
        for o in objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = target
        with _override(objs, target):
            bpy.ops.object.join()
    if name:
        target.name = name
        target.data.name = name
    return target


def duplicate_object(obj, name: str | None = None, collection=None):
    """Deep copy of an object and its mesh data."""
    new = obj.copy()
    new.data = obj.data.copy()
    if name:
        new.name = name
        new.data.name = name
    target = collection
    if target is None and obj.users_collection:
        target = obj.users_collection[0]
    link_to_collection(new, target)
    return new


def delete_objects(objects: Iterable) -> None:
    """Remove objects and their orphaned mesh data."""
    import bpy

    for o in list(objects):
        data = o.data if getattr(o, "type", "") == "MESH" else None
        bpy.data.objects.remove(o, do_unlink=True)
        if data is not None and data.users == 0:
            bpy.data.meshes.remove(data)


def _rgba(color: Color) -> tuple[float, float, float, float]:
    c = tuple(float(x) for x in color)
    if len(c) == 3:
        return (c[0], c[1], c[2], 1.0)
    if len(c) == 4:
        return c  # type: ignore[return-value]
    raise ValueError("colour must be RGB or RGBA")


def _new_material(name: str):
    """New node material with an empty tree (works across Blender 4.x / 5.x)."""
    import bpy

    mat = bpy.data.materials.get(name)
    if mat is not None:
        bpy.data.materials.remove(mat)
    mat = bpy.data.materials.new(name)
    if mat.node_tree is None:  # Blender < 5 creates trees lazily
        mat.use_nodes = True
    mat.node_tree.nodes.clear()
    return mat


def flat_material(
    name: str,
    color: Color = (0.8, 0.8, 0.8),
    *,
    roughness: float = 0.6,
    alpha: float = 1.0,
    emission: float = 0.0,
    use_object_color: bool = False,
):
    """Simple preview material: one Principled BSDF with a flat colour.

    Colours are linear RGB.  ``alpha`` < 1 makes it translucent (blended).
    ``emission`` > 0 adds self-illumination of the same colour.
    ``use_object_color=True`` takes the colour from each object's
    ``obj.color`` instead (one shared material, many colours).
    An existing material of the same name is replaced.
    """
    mat = _new_material(name)
    nt = mat.node_tree
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    rgba = _rgba(color)
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = float(roughness)
    bsdf.inputs["Alpha"].default_value = float(alpha) * rgba[3]
    if use_object_color:
        info = nt.nodes.new("ShaderNodeObjectInfo")
        nt.links.new(info.outputs["Color"], bsdf.inputs["Base Color"])
    if emission > 0.0:
        bsdf.inputs["Emission Color"].default_value = rgba
        bsdf.inputs["Emission Strength"].default_value = float(emission)
        if use_object_color:
            nt.links.new(info.outputs["Color"], bsdf.inputs["Emission Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mat.diffuse_color = rgba
    if alpha < 1.0 and hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    return mat


def attribute_material(
    name: str,
    attribute: str,
    stops: Sequence[tuple[float, Color]] = ((0.0, (0.25, 0.45, 0.9)), (1.0, (0.95, 0.96, 1.0))),
    *,
    vmin: float = 0.0,
    vmax: float = 1.0,
    roughness: float = 0.6,
):
    """Preview material coloured by a per-vertex float attribute.

    The attribute value is mapped from ``[vmin, vmax]`` to 0..1 and pushed
    through a colour ramp with the given ``stops`` ((position, RGB) pairs).
    Example: ``attribute_material("side", "side", vmin=-1, vmax=1)`` shows lock
    undersides blue and top faces white.
    """
    mat = _new_material(name)
    nt = mat.node_tree
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = attribute
    rng = nt.nodes.new("ShaderNodeMapRange")
    rng.inputs["From Min"].default_value = float(vmin)
    rng.inputs["From Max"].default_value = float(vmax)
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    elems = ramp.color_ramp.elements
    stops = sorted(stops, key=lambda s: s[0])
    while len(elems) < len(stops):
        elems.new(0.5)
    while len(elems) > len(stops):
        elems.remove(elems[-1])
    for el, (pos, col) in zip(elems, stops):
        el.position = float(pos)
        el.color = _rgba(col)
    bsdf.inputs["Roughness"].default_value = float(roughness)
    nt.links.new(attr.outputs["Fac"], rng.inputs["Value"])
    nt.links.new(rng.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def assign_material(obj, material, replace: bool = True) -> None:
    """Assign ``material`` to the whole object (replacing existing slots)."""
    if replace:
        obj.data.materials.clear()
    obj.data.materials.append(material)


def set_object_color(obj, color: Color) -> None:
    """Set the object colour (linear RGBA) used by flat preview renders."""
    obj.color = _rgba(color)


def save_blend(path: str, compress: bool = True) -> str:
    """Save the current file to ``path`` (directories are created)."""
    import bpy

    path = os.path.abspath(path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=path, compress=compress, check_existing=False)
    return path


def mesh_objects(objects: Iterable | None = None) -> list:
    """Mesh objects among ``objects`` (default: every mesh object in the scene)."""
    import bpy

    pool = bpy.context.scene.objects if objects is None else objects
    return [o for o in pool if o is not None and o.type == "MESH"]


def objects_bounds(objects: Iterable | None = None) -> tuple[np.ndarray, np.ndarray]:
    """World-space bounds ``(lo, hi)`` of mesh objects (default: all in the scene)."""
    objs = mesh_objects(objects)
    if not objs:
        raise ValueError("no mesh objects to measure")
    los, his = [], []
    for o in objs:
        n = len(o.data.vertices)
        if n == 0:
            continue
        co = np.empty(n * 3, dtype=np.float32)
        o.data.vertices.foreach_get("co", co)
        m = np.array(o.matrix_world, dtype=np.float64)
        w = co.reshape(-1, 3).astype(np.float64) @ m[:3, :3].T + m[:3, 3]
        los.append(w.min(axis=0))
        his.append(w.max(axis=0))
    if not los:
        raise ValueError("mesh objects have no vertices")
    return np.min(los, axis=0), np.max(his, axis=0)
