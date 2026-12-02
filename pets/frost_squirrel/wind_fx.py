"""Wind idle effect for the frost squirrel: swirling wind streaks and drifting frost glints.

The effect lives in the same armature as the animal, so one glTF animation drives
everything and it plays in any viewer / engine without shaders or particle systems:

* streaks - comet shaped ribbons bent around the animal.  Each one hangs on a bone at
  the animal's centre; spinning the bone makes it circle, scaling the bone's up axis
  makes it swell in and thin out to nothing.
* glints  - clusters of small four-point stars on bones that ride a rising spiral.

All geometry is in glTF space (Y up).  Triangle budget: see `TRIANGLES`.
"""
from __future__ import annotations

import os

import numpy as np

CENTRE = np.array([-0.02, 0.0, -0.03])       # axis of the swirl (through the middle of the animal)

# name, height, radius, arc (deg), tilt (deg), tilt heading (deg), rise, start angle (deg)
STREAKS = [
    ("fx_streak_01", 0.20, 0.50, 165.0, 12.0, 20.0, 0.12, 0.0),
    ("fx_streak_02", 0.36, 0.56, 140.0, -16.0, 140.0, 0.10, 115.0),
    ("fx_streak_03", 0.50, 0.52, 155.0, 14.0, 260.0, 0.14, 230.0),
    ("fx_streak_04", 0.64, 0.44, 130.0, -11.0, 70.0, 0.12, 320.0),
    ("fx_streak_05", 0.10, 0.60, 125.0, 7.0, 200.0, 0.07, 60.0),
]
STREAK_SEGMENTS = 20
GLINT_GROUPS = 6
GLINTS_PER_GROUP = 4
TRIANGLES = len(STREAKS) * STREAK_SEGMENTS * 4 + GLINT_GROUPS * GLINTS_PER_GROUP * 4


def _rot(axis, deg):
    a = np.asarray(axis, float)
    a = a / np.linalg.norm(a)
    t = np.radians(deg)
    k = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + np.sin(t) * k + (1 - np.cos(t)) * k @ k


def _streak(spec):
    name, height, radius, arc, tilt, heading, rise, start = spec
    head = CENTRE + np.array([0.0, height, 0.0])
    # bone up axis: vertical, tilted by `tilt` around a horizontal axis with the given heading
    h = np.radians(heading)
    up = _rot([np.cos(h), 0.0, np.sin(h)], tilt) @ np.array([0.0, 1.0, 0.0])
    ref = np.cross(up, [0.0, 0.0, 1.0])
    ref /= np.linalg.norm(ref)
    side = np.cross(up, ref)
    n = STREAK_SEGMENTS
    t = np.linspace(0.0, 1.0, n + 1)
    ang = np.radians(start + arc * t)                        # t = 0 is the leading tip
    rad = radius * (1.0 + 0.10 * t)                          # the tail trails slightly outwards
    centre = head + (np.cos(ang)[:, None] * ref + np.sin(ang)[:, None] * side) * rad[:, None] \
        + up * (rise * (0.5 - t))[:, None]
    width = 0.095 * np.sin(np.pi * np.clip(t, 0, 1) ** 0.55) ** 1.2 + 0.0015     # comet: fat head, long tail
    outward = centre - head - up * ((centre - head) @ up)[:, None]
    outward /= np.linalg.norm(outward, axis=1, keepdims=True)
    verts, uvs, faces = [], [], []
    for blade, direction in enumerate((up[None].repeat(n + 1, 0), outward)):      # two crossed blades
        base = len(verts)
        w = width * (1.0 if blade == 0 else 0.55)
        verts += list(centre - direction * w[:, None] * 0.5) + list(centre + direction * w[:, None] * 0.5)
        uvs += [(ti, 0.0) for ti in t] + [(ti, 1.0) for ti in t]
        for i in range(n):
            a, b, c, d = base + i, base + i + 1, base + n + 1 + i, base + n + 2 + i
            faces += [(a, b, d), (a, d, c)]
    return {"name": name, "head": head, "tail": head + up * 0.12, "verts": np.array(verts),
            "uvs": np.array(uvs), "faces": np.array(faces)}


def _glints(index: int, rng):
    name = f"fx_glint_{index + 1:02d}"
    head = CENTRE + np.array([0.0, 0.40, 0.0])               # rest pose in the middle; the animation carries it
    verts, uvs, faces = [], [], []
    for _ in range(GLINTS_PER_GROUP):
        centre = head + rng.normal(0.0, 0.055, 3)
        size = rng.uniform(0.020, 0.036)
        spin = _rot(rng.normal(size=3), rng.uniform(0, 180))
        for plane in range(2):                               # two crossed quads = a little star from any side
            ax = spin @ np.array([1.0, 0.0, 0.0])
            ay = spin @ (np.array([0.0, 1.0, 0.0]) if plane == 0 else np.array([0.0, 0.0, 1.0]))
            base = len(verts)
            verts += [centre - ax * size, centre + ay * size, centre + ax * size, centre - ay * size]
            uvs += [(0.0, 0.5), (0.5, 1.0), (1.0, 0.5), (0.5, 0.0)]
            faces += [(base, base + 1, base + 2), (base, base + 2, base + 3)]
    return {"name": name, "head": head, "tail": head + np.array([0.0, 0.08, 0.0]), "verts": np.array(verts),
            "uvs": np.array(uvs), "faces": np.array(faces)}


def build(rig: dict) -> dict:
    rng = np.random.default_rng(11)
    streaks = [_streak(s) for s in STREAKS]
    glints = [_glints(i, rng) for i in range(GLINT_GROUPS)]
    bones = [{"name": p["name"], "parent": "root", "head": p["head"].tolist(), "tail": p["tail"].tolist(), "kind": "fx"}
             for p in streaks + glints]
    return {"bones": bones, "streaks": streaks, "glints": glints}


def _texture(path: str, kind: str) -> str:
    """RGBA sprite: comet for the streaks, soft four-point star for the glints."""
    from PIL import Image

    if kind == "streak":
        w, h = 256, 64
        u = (np.arange(w) + 0.5) / w
        v = (np.arange(h) + 0.5) / h
        along = np.clip(u / 0.07, 0, 1) ** 1.5 * (1.0 - u) ** 1.6          # quick fade-in, long fade-out
        across = np.exp(-((v - 0.5) / 0.20) ** 2) * 0.80 + np.exp(-((v - 0.5) / 0.06) ** 2) * 0.5
        alpha = np.clip(along[None, :] * across[:, None] * 1.15, 0, 1)
        # a few finer wisps inside the streak
        wisps = 0.5 + 0.5 * np.sin(v[:, None] * 38.0 + u[None, :] * 9.0)
        alpha = alpha * (0.78 + 0.22 * wisps)
    else:
        w = h = 64
        x = (np.arange(w) + 0.5) / w * 2 - 1
        xx, yy = np.meshgrid(x, x)
        core = np.exp(-(xx ** 2 + yy ** 2) / 0.02)
        rays = np.exp(-np.abs(xx) / 0.035) * np.exp(-np.abs(yy) / 0.32) + np.exp(-np.abs(yy) / 0.035) * np.exp(-np.abs(xx) / 0.32)
        alpha = np.clip(core + 0.75 * rays, 0, 1) * np.clip(1.15 - np.sqrt(xx ** 2 + yy ** 2), 0, 1)
    rgba = np.zeros((h, w, 4), np.uint8)
    rgba[..., 0], rgba[..., 1], rgba[..., 2] = 226, 242, 255
    rgba[..., 3] = np.clip(alpha * 255, 0, 255).astype(np.uint8)
    Image.fromarray(rgba, "RGBA").save(path)
    return os.path.abspath(path)


def _material(name: str, image_path: str):
    import bpy

    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(image_path)
    tex.location = (-500, 100)
    bsdf.inputs["Base Color"].default_value = (0.0, 0.0, 0.0, 1.0)       # lit part off: the glow is all emission
    bsdf.inputs["Roughness"].default_value = 1.0
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 1.0
    nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    mat.blend_method = "BLEND"
    mat.use_backface_culling = False
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    return mat


def add_objects(fx: dict, arm_obj, bones: list, tex_dir: str):
    """Create the effect mesh (two materials) and bind every part rigidly to its bone."""
    import bpy
    from .assemble import to_bl

    mats = [_material("frost_wind_streak", _texture(os.path.join(tex_dir, "frost_wind_streak.png"), "streak")),
            _material("frost_wind_glint", _texture(os.path.join(tex_dir, "frost_wind_glint.png"), "glint"))]
    verts, uvs, faces, mat_index, groups = [], [], [], [], []
    for kind, parts in ((0, fx["streaks"]), (1, fx["glints"])):
        for part in parts:
            base = len(verts)
            verts += list(part["verts"])
            uvs += list(part["uvs"])
            faces += [tuple(int(i) + base for i in f) for f in part["faces"]]
            mat_index += [kind] * len(part["faces"])
            groups.append((part["name"], list(range(base, base + len(part["verts"])))))
    mesh = bpy.data.meshes.new("FrostSquirrel_wind_fx")
    mesh.from_pydata(to_bl(np.array(verts)).tolist(), [], faces)
    mesh.update()
    uv = np.array(uvs)
    loop_vert = np.empty(len(mesh.loops), np.int64)
    mesh.loops.foreach_get("vertex_index", loop_vert)
    mesh.uv_layers.new(name="UVMap").data.foreach_set("uv", np.stack([uv[:, 0], uv[:, 1]], 1)[loop_vert].astype(np.float32).ravel())
    for m in mats:
        mesh.materials.append(m)
    mesh.polygons.foreach_set("material_index", np.array(mat_index, np.int32))
    mesh.polygons.foreach_set("use_smooth", np.ones(len(mesh.polygons), bool))
    mesh.update()
    obj = bpy.data.objects.new("FrostSquirrel_wind_fx", mesh)
    bpy.context.scene.collection.objects.link(obj)
    for name, idx in groups:
        obj.vertex_groups.new(name=name).add(idx, 1.0, "REPLACE")
    mod = obj.modifiers.new("Armature", "ARMATURE")
    mod.object = arm_obj
    obj.parent = arm_obj
    return obj
