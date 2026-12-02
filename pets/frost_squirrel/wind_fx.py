"""Wind idle effect for the frost squirrel: swirling wind streaks and drifting frost glints.

The effect lives in the same armature as the animal, so one glTF animation drives
everything and it plays in any viewer / engine without shaders or particle systems:

* streaks - comet shaped, outlined white ribbons bent around the animal (unlit, no glow).  Each one hangs on a bone at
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
    ("fx_streak_01", 0.12, 0.56, 170.0, 8.0, 20.0, 0.10, 0.0),
    ("fx_streak_02", 0.24, 0.50, 150.0, -18.0, 140.0, 0.14, 110.0),
    ("fx_streak_03", 0.36, 0.58, 160.0, 14.0, 260.0, 0.12, 215.0),
    ("fx_streak_04", 0.48, 0.52, 145.0, -12.0, 70.0, 0.14, 320.0),
    ("fx_streak_05", 0.60, 0.46, 150.0, 20.0, 200.0, 0.10, 60.0),
    ("fx_streak_06", 0.72, 0.38, 140.0, -8.0, 310.0, 0.08, 170.0),
    ("fx_streak_07", 0.30, 0.64, 130.0, 24.0, 110.0, 0.16, 270.0),
    ("fx_streak_08", 0.06, 0.62, 150.0, 4.0, 0.0, 0.05, 140.0),
]
STREAK_SEGMENTS = 26
STREAK_WIDTH = 0.15            # widest point of a streak (m); the texture puts two strands inside it
GLINT_GROUPS = 6
GLINTS_PER_GROUP = 4
TRIANGLES = len(STREAKS) * STREAK_SEGMENTS * 2 + GLINT_GROUPS * GLINTS_PER_GROUP * 4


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
    width = STREAK_WIDTH * np.sin(np.pi * np.clip(t, 0, 1) ** 0.55) ** 1.1 + 0.002     # comet: fat head, long tail
    outward = centre - head - up * ((centre - head) @ up)[:, None]
    outward /= np.linalg.norm(outward, axis=1, keepdims=True)
    # one banked ribbon: leaning between upright and flat, so it shows its face from the side and from above.
    # The bank is constant along the streak - a ribbon that rolls over looks kinked where it turns edge-on.
    index = int(name[-2:]) - 1
    bank = np.radians((32.0, -38.0, 44.0, -30.0)[index % 4])
    across = np.cos(bank) * up[None] + np.sin(bank) * outward
    verts = list(centre - across * width[:, None] * 0.5) + list(centre + across * width[:, None] * 0.5)
    uvs = [(ti, 0.0) for ti in t] + [(ti, 1.0) for ti in t]
    faces = []
    for i in range(n):
        a, b, c, d = i, i + 1, n + 1 + i, n + 2 + i
        faces += [(a, b, d), (a, d, c)]
    return {"name": name, "head": head, "tail": head + up * 0.12, "verts": np.array(verts),
            "uvs": np.array(uvs), "faces": np.array(faces)}


def _glints(index: int, rng):
    name = f"fx_glint_{index + 1:02d}"
    head = CENTRE + np.array([0.0, 0.40, 0.0])               # rest pose in the middle; the animation carries it
    verts, uvs, faces = [], [], []
    for _ in range(GLINTS_PER_GROUP):
        centre = head + rng.normal(0.0, 0.055, 3)
        size = rng.uniform(0.030, 0.052)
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
    """RGBA sprite.  No glow: opaque white strands with an ice-blue rim, readable on light fur and on any backdrop."""
    from PIL import Image

    def sstep(x):
        x = np.clip(x, 0.0, 1.0)
        return x * x * (3 - 2 * x)

    white = np.array([255.0, 255.0, 255.0])
    rim = np.array([104.0, 166.0, 240.0])
    if kind == "streak":
        w, h = 512, 128
        u = ((np.arange(w) + 0.5) / w)[None, :]
        v = ((np.arange(h) + 0.5) / h)[:, None]
        cover = np.zeros((h, w))            # how solid the strand is
        core = np.zeros((h, w))             # 1 = white middle, 0 = blue rim
        # (centre line, half width, start, end): one bold strand and a fine companion that joins it at the tail
        for centre, half, start, end, drift in ((0.56, 0.200, 0.00, 1.00, 0.0), (0.17, 0.050, 0.12, 0.86, 0.10)):
            line = centre + drift * sstep((u - 0.45) / 0.5)
            taper = sstep((u - start) / 0.07) * (1.0 - sstep((u - (end - 0.50)) / 0.50)) ** 0.9
            hw = half * (0.35 + 0.65 * taper)
            d = np.abs(v - line) / hw
            strand = (1.0 - sstep((d - 0.80) / 0.20)) * sstep(taper / 0.05)
            cover = np.maximum(cover, strand)
            core = np.maximum(core, (1.0 - sstep((d - 0.50) / 0.30)) * strand)
        alpha = cover * (0.55 + 0.45 * core)
    else:
        w = h = 128
        x = (np.arange(w) + 0.5) / w * 2 - 1
        xx, yy = np.meshgrid(x, x)
        r = np.sqrt(xx ** 2 + yy ** 2)
        star = np.maximum(np.abs(xx) * 5.5 + np.abs(yy) * 1.05, np.abs(yy) * 5.5 + np.abs(xx) * 1.05)   # four points
        cover = np.maximum(1.0 - sstep((star - 0.86) / 0.14), 1.0 - sstep((r - 0.20) / 0.08))
        core = np.maximum(1.0 - sstep((star - 0.50) / 0.25), 1.0 - sstep((r - 0.12) / 0.07))
        alpha = cover * (0.6 + 0.4 * core)
    rgb = rim[None, None, :] + (white - rim)[None, None, :] * core[..., None]
    rgba = np.dstack([rgb, alpha * 255.0])
    Image.fromarray(np.clip(rgba, 0, 255).astype(np.uint8), "RGBA").save(path)
    return os.path.abspath(path)


FX_MATERIALS = ("frost_wind_streak", "frost_wind_glint")


def _material(name: str, image_path: str):
    """Alpha blended flat colour.  `mark_unlit` turns it into KHR_materials_unlit after the export:
    no lighting, no emission, no glow - the sprite colours are shown as painted."""
    import bpy

    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(image_path)
    tex.location = (-500, 100)
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    bsdf.inputs["Roughness"].default_value = 1.0
    bsdf.inputs["Metallic"].default_value = 0.0
    mat.blend_method = "BLEND"
    mat.use_backface_culling = False
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    return mat


def mark_unlit(glb_path: str) -> int:
    """Flag the effect materials as unlit in an exported GLB (the Blender exporter cannot be told to)."""
    from .glbio import read_glb, write_glb

    glb = read_glb(glb_path)
    count = 0
    for mat in glb.json.get("materials", []):
        if mat.get("name") in FX_MATERIALS:
            mat.setdefault("extensions", {})["KHR_materials_unlit"] = {}
            mat.pop("emissiveFactor", None)
            mat.pop("emissiveTexture", None)
            mat["alphaMode"] = "BLEND"
            mat["doubleSided"] = True
            count += 1
    if count:
        used = glb.json.setdefault("extensionsUsed", [])
        if "KHR_materials_unlit" not in used:
            used.append("KHR_materials_unlit")
        write_glb(glb_path, glb)
    return count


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
