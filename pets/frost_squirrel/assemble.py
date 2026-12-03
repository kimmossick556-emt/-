"""Step 3/4 - build the rigged (and animated) frost squirrel in Blender and export a GLB.

Usage:  python3 -m pets.frost_squirrel.assemble <bake_dir> <rig_prefix> <out.glb> [--blend out.blend]
                                                  [--no-animation] [--no-fx]
"""
from __future__ import annotations

import argparse
import json
import os

import numpy as np
from PIL import Image

from .static_glb import load_split

Image.MAX_IMAGE_PIXELS = None


def to_bl(v: np.ndarray) -> np.ndarray:
    """glTF (Y up) -> Blender (Z up)."""
    v = np.asarray(v, float)
    return np.stack([v[..., 0], -v[..., 2], v[..., 1]], -1)


def export_textures(bake_dir: str, tex_dir: str) -> dict:
    os.makedirs(tex_dir, exist_ok=True)
    out = {}
    # full quality: file size is not a constraint for this asset
    jobs = {"basecolor": ("basecolor.png", 93, None), "normal": ("normal.png", 96, None), "orm": ("orm.png", 92, 1024)}
    for key, (src, quality, size) in jobs.items():
        dst = os.path.join(tex_dir, f"frost_squirrel_{key}.jpg")
        srcp = os.path.join(bake_dir, src)
        stamp = dst + f".q{quality}"
        if not os.path.exists(dst) or not os.path.exists(stamp) or os.path.getmtime(dst) < os.path.getmtime(srcp):
            img = Image.open(srcp).convert("RGB")
            if size and img.width != size:
                img = img.resize((size, size), Image.LANCZOS)
            img.save(dst, "JPEG", quality=quality, subsampling=0, optimize=True)
            for old in [f for f in os.listdir(tex_dir) if f.startswith(os.path.basename(dst) + ".q")]:
                os.remove(os.path.join(tex_dir, old))
            open(stamp, "w").close()
        out[key] = os.path.abspath(dst)
    return out


def body_material(textures: dict):
    import bpy

    mat = bpy.data.materials.new("frost_squirrel")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")

    def tex(key, colorspace, x, y):
        node = nt.nodes.new("ShaderNodeTexImage")
        node.image = bpy.data.images.load(textures[key])
        node.image.colorspace_settings.name = colorspace
        node.location = (x, y)
        return node

    base = tex("basecolor", "sRGB", -700, 300)
    nt.links.new(base.outputs["Color"], bsdf.inputs["Base Color"])
    orm = tex("orm", "Non-Color", -700, 0)
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    sep.location = (-400, 0)
    nt.links.new(orm.outputs["Color"], sep.inputs["Color"])
    nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
    nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])
    nrm = tex("normal", "Non-Color", -700, -300)
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.location = (-400, -300)
    nt.links.new(nrm.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def build_mesh(name: str, mesh_data: dict, material):
    import bpy

    pos = to_bl(mesh_data["positions"])
    faces = mesh_data["faces"]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(pos.tolist(), [], faces.tolist())
    mesh.update()
    loop_vert = np.empty(len(mesh.loops), np.int64)
    mesh.loops.foreach_get("vertex_index", loop_vert)
    uv = mesh_data["uv"]
    uv_bl = np.stack([uv[:, 0], 1.0 - uv[:, 1]], 1)
    mesh.uv_layers.new(name="UVMap").data.foreach_set("uv", uv_bl[loop_vert].astype(np.float32).ravel())
    mesh.polygons.foreach_set("use_smooth", np.ones(len(mesh.polygons), bool))
    mesh.normals_split_custom_set_from_vertices(to_bl(mesh_data["normals"]).tolist())
    mesh.materials.append(material)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def build_armature(name: str, bones: list):
    import bpy
    from mathutils import Vector

    arm = bpy.data.armatures.new(name)
    obj = bpy.data.objects.new(name, arm)
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode="EDIT")
    for b in bones:
        eb = arm.edit_bones.new(b["name"])
        head, tail = to_bl(np.array(b["head"])), to_bl(np.array(b["tail"]))
        if np.linalg.norm(tail - head) < 0.01:
            tail = head + np.array([0.0, 0.0, 0.02])
        eb.head, eb.tail = Vector(head), Vector(tail)
        if b.get("parent"):
            eb.parent = arm.edit_bones[b["parent"]]
            eb.use_connect = False
        if b.get("roll_axis") is not None:
            eb.align_roll(Vector(to_bl(np.array(b["roll_axis"]))))
    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in obj.pose.bones:
        pb.rotation_mode = "QUATERNION"
    return obj


def skin(obj, arm_obj, bones: list, joints: np.ndarray, weights: np.ndarray) -> None:
    for b in bones:
        obj.vertex_groups.new(name=b["name"])
    for v in range(len(joints)):
        for j, w in zip(joints[v], weights[v]):
            if w > 0:
                obj.vertex_groups[int(j)].add([v], float(w), "REPLACE")
    mod = obj.modifiers.new("Armature", "ARMATURE")
    mod.object = arm_obj
    obj.parent = arm_obj


def assemble(bake_dir: str, rig_prefix: str, out_glb: str, blend: str | None = None,
             animation: bool = True, fx: bool = True) -> dict:
    import bpy
    from petforge import bl

    bl.reset_scene()
    scene = bpy.context.scene
    scene.render.fps = 30
    textures = export_textures(bake_dir, os.path.join(os.path.dirname(out_glb) or ".", "tex"))
    mesh_data = load_split(bake_dir)
    rig = json.load(open(rig_prefix + ".json"))
    rw = np.load(rig_prefix + ".npz")
    bones = list(rig["bones"])

    fx_data = None
    if fx:
        from . import wind_fx
        fx_data = wind_fx.build(rig)
        bones += fx_data["bones"]

    arm = build_armature("FrostSquirrel", bones)
    body = build_mesh("FrostSquirrel_body", mesh_data, body_material(textures))
    sv = mesh_data["source_vertex"]
    skin(body, arm, bones, rw["joints"][sv], rw["weights"][sv])

    fx_objects = None
    if fx_data:
        from . import wind_fx
        fx_objects = wind_fx.add_objects(fx_data, arm, bones, os.path.dirname(textures["basecolor"]))

    clips = []
    if animation:
        from . import motion
        clips = motion.build_actions(arm, rig, fx_objects)

    if blend:
        bpy.ops.file.pack_all()          # one self-contained file: textures travel inside the .blend
        bl.save_blend(blend)

    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(
        filepath=out_glb, export_format="GLB", export_yup=True, export_apply=False,
        export_tangents=True, export_normals=True, export_texcoords=True, export_materials="EXPORT",
        export_image_format="AUTO", export_skins=True, export_all_influences=False,
        export_def_bones=False, export_animations=bool(clips), export_animation_mode="ACTIONS",
        export_force_sampling=True, export_frame_step=1, export_optimize_animation_size=True,
        export_optimize_animation_keep_anim_armature=False,
        export_anim_single_armature=True, export_reset_pose_bones=True, export_morph=True,
        export_morph_normal=False, export_morph_tangent=False, export_merge_animation="ACTION",
        export_cameras=False, export_lights=False, export_extras=False, use_selection=False)
    if fx_data:
        from . import wind_fx
        wind_fx.mark_unlit(out_glb)
    return {"bones": len(bones), "clips": clips, "glb_bytes": os.path.getsize(out_glb)}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("bake_dir")
    ap.add_argument("rig_prefix")
    ap.add_argument("output")
    ap.add_argument("--blend")
    ap.add_argument("--no-animation", action="store_true")
    ap.add_argument("--no-fx", action="store_true")
    a = ap.parse_args()
    print(json.dumps(assemble(a.bake_dir, a.rig_prefix, a.output, a.blend, not a.no_animation, not a.no_fx), indent=1))


if __name__ == "__main__":
    main()
