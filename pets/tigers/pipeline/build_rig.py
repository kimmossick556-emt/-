"""Blender: armature from <name>_bones.json + weights from <name>_weights.npz on the baked low-poly."""
import sys, os, json, colorsys, math
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")))
import bpy, numpy as np, mathutils
from petforge import render, bl

def build(name, work):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(work, f"{name}_lo_baked.blend"))
    hi = bpy.data.objects.get(name + "_hi")
    if hi:
        me = hi.data; bpy.data.objects.remove(hi); bpy.data.meshes.remove(me)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    mesh = bpy.data.objects[name]
    bones = json.load(open(os.path.join(work, f"{name}_bones.json")))
    arm_data = bpy.data.armatures.new(name + "_rig")
    arm = bpy.data.objects.new(name + "_rig", arm_data)
    bpy.context.scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    for o in bpy.context.scene.objects: o.select_set(o == arm)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones
    for n, (hd, tl, parent, conn) in bones.items():
        b = eb.new(n); b.head = hd; b.tail = tl
    for n, (hd, tl, parent, conn) in bones.items():
        b = eb[n]
        if parent:
            b.parent = eb[parent]; b.use_connect = bool(conn)
        d = (b.tail - b.head).normalized()
        if n == "root":
            b.align_roll(mathutils.Vector((0, 0, 1)))
        elif abs(d.z) > 0.7:                   # limb pointing down/up: Z axis forward
            b.align_roll(mathutils.Vector((0, -1, 0)))
        else:                                  # spine / tail / paws: Z axis up
            b.align_roll(mathutils.Vector((0, 0, 1)))
        b.use_deform = n != "root"
    bpy.ops.object.mode_set(mode="OBJECT")
    W = np.load(os.path.join(work, f"{name}_weights.npz"))
    w, names = W["W"], [str(s) for s in W["names"]]
    mesh.vertex_groups.clear()
    for k, n in enumerate(names):
        vg = mesh.vertex_groups.new(name=n)
        nz = np.nonzero(w[:, k])[0]
        for i in nz:
            vg.add([int(i)], float(w[i, k]), "REPLACE")
    mod = mesh.modifiers.new("Armature", "ARMATURE"); mod.object = arm
    arm_data.display_type = "OCTAHEDRAL"; arm.show_in_front = True
    return mesh, arm, w, names

def weight_colors(mesh, w, names):
    cols = {}
    for k, n in enumerate(names):
        hue = (k * 0.618034) % 1.0
        cols[n] = colorsys.hsv_to_rgb(hue, 0.85, 0.95)
    C = np.array([cols[n] for n in names])
    vc = w @ C
    me = mesh.data
    attr = me.color_attributes.new("bone_w", "FLOAT_COLOR", "POINT")
    rgba = np.concatenate([vc, np.ones((len(vc), 1))], 1).astype(np.float32)
    attr.data.foreach_set("color", rgba.ravel())
    mat = bpy.data.materials.new("weightviz"); mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    a = nt.nodes.new("ShaderNodeAttribute"); a.attribute_name = "bone_w"
    bs = nt.nodes.new("ShaderNodeBsdfDiffuse"); out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(a.outputs["Color"], bs.inputs["Color"]); nt.links.new(bs.outputs[0], out.inputs[0])
    return mat

def set_pose(arm, pose):
    for pb in arm.pose.bones:
        pb.rotation_mode = "XYZ"; pb.rotation_euler = (0, 0, 0); pb.location = (0, 0, 0)
    for n, rot in pose.items():
        arm.pose.bones[n].rotation_euler = [math.radians(a) for a in rot]
    bpy.context.view_layer.update()

POSES = {
  "rest": {},
  "action": {
    "neck_01": (-12, 0, 8), "neck_02": (-10, 0, 10), "head": (15, 0, 12), "jaw": (-22, 0, 0),
    "spine_01": (6, 0, -4), "spine_02": (8, 0, -5), "spine_03": (6, 0, -4),
    "upper_arm.L": (45, 0, 0), "forearm.L": (-55, 0, 0), "hand.L": (-35, 0, 0), "fingers.L": (20, 0, 0),
    "scapula.L": (12, 0, 0),
    "thigh.R": (25, 0, 0), "shin.R": (-35, 0, 0), "foot.R": (30, 0, 0),
    "thigh.L": (-15, 0, 0),
    "tail_01": (15, 0, 10), "tail_02": (12, 0, 12), "tail_03": (10, 0, 12), "tail_04": (10, 0, 10),
    "tail_05": (8, 0, 8), "ear.L": (-30, 0, 0), "ear.R": (-25, 0, 0),
  },
}

if __name__ == "__main__":
    name, work, mode = sys.argv[1], sys.argv[2], sys.argv[3]
    mesh, arm, w, names = build(name, work)
    out = os.path.join(work, "viz"); os.makedirs(out, exist_ok=True)
    if mode == "weights":
        mat = weight_colors(mesh, w, names)
        mesh.data.materials[0] = mat
        shots = render.render_views([mesh], ["left", "right", "front", "back", "top", "bottom"], out, prefix=name + "_w", mode="material", resolution=900, samples=6, ground=False)
        for v, c, s in [("left", (0, -0.40, 0.52), 0.32), ("front", (0, -0.40, 0.52), 0.32)]:
            r = render.render_view([mesh], v, os.path.join(out, f"{name}_w_head_{v}.png"), mode="material", resolution=900, samples=6, ground=False, ortho_scale=s, center=c)
            shots["head_" + v] = r["path"]
        render.contact_sheet(list(shots.items()), os.path.join(work, f"{name}_weights_sheet.png"), title=name + " skin weights")
    elif mode == "poses":
        shots = []
        for pn, pose in POSES.items():
            set_pose(arm, pose)
            for v in ["hero_34", "front_34_r", "left"]:
                for m in (["material", "wire"] if pn == "action" else ["material"]):
                    r = render.render_view([mesh], v, os.path.join(out, f"{name}_{pn}_{v}_{m}.png"), mode=m, resolution=800, samples=8)
                    shots.append((f"{pn} {v} {m}", r["path"]))
        render.contact_sheet(shots, os.path.join(work, f"{name}_poses_sheet.png"), title=name + " pose test", columns=4)

CLOSE = [
  ("jaw_open", {"jaw": (-24, 0, 0), "head": (8, 0, 10), "neck_02": (0, 0, 8), "ear.L": (-35, 0, 0), "ear.R": (-35, 0, 0)},
   [("head_l", render.camera_preset("hl", 70, 5, ortho=True), (0, -0.42, 0.53), 0.26),
    ("head_f", render.camera_preset("hf", -20, 5, ortho=True), (0.02, -0.42, 0.53), 0.26)]),
  ("paw_lift", {"scapula.L": (10, 0, 0), "upper_arm.L": (40, 0, 0), "forearm.L": (-75, 0, 0), "hand.L": (-35, 0, 0), "fingers.L": (25, 0, 0)},
   [("frontleg_l", render.camera_preset("fl", 90, 0, ortho=True), (0.1, -0.28, 0.25), 0.5),
    ("frontleg_f", render.camera_preset("ff", 25, 5, ortho=True), (0.1, -0.28, 0.25), 0.5)]),
  ("hind_flex", {"thigh.L": (35, 0, 0), "shin.L": (-55, 0, 0), "foot.L": (45, 0, 0), "toes.L": (-20, 0, 0)},
   [("hind_l", render.camera_preset("hl2", 90, 0, ortho=True), (0.1, 0.12, 0.22), 0.5),
    ("hind_b", render.camera_preset("hb", 150, 10, ortho=True), (0.1, 0.12, 0.22), 0.5)]),
  ("body_twist", {"spine_01": (0, 0, 8), "spine_02": (0, 0, 10), "spine_03": (0, 0, 8), "neck_01": (0, 0, 12), "neck_02": (0, 0, 10),
                  **{f"tail_{k:02d}": (6, 0, 14) for k in range(1, 9)}},
   [("top", "top", None, None), ("hero", "hero_34", None, None)]),
]

def closeups(name, work, mesh, arm, out):
    shots = []
    for pn, pose, views in CLOSE:
        set_pose(arm, pose)
        for vn, cam, c, s in views:
            kw = dict(mode="material", resolution=700, samples=10, ground=False)
            if c is not None:
                kw.update(center=c, ortho_scale=s)
            r = render.render_view([mesh], cam, os.path.join(out, f"{name}_{pn}_{vn}.png"), **kw)
            shots.append((f"{pn} {vn}", r["path"]))
            kw["mode"] = "clay"
            r = render.render_view([mesh], cam, os.path.join(out, f"{name}_{pn}_{vn}_clay.png"), **kw)
            shots.append((f"{pn} {vn} clay", r["path"]))
    render.contact_sheet(shots, os.path.join(work, f"{name}_closeups.png"), title=name + " deformation close-ups", columns=4)

if __name__ == "__main__" and sys.argv[3] == "close":
    closeups(name, work, mesh, arm, out)
