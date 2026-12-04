"""Final assembly: rigged mesh -> GLB (4K, 2K) + FBX exports, then IK controls -> .blend."""
import sys, os, math, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")))
import bpy, numpy as np, mathutils
from petforge import render

name, work, out = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(out, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=os.path.join(work, f"{name}_natural.blend"))
mesh = [o for o in bpy.data.objects if o.type == "MESH"][0]
arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
arm.data.bones["root"].use_deform = True
# one roll convention for every bone: local X = world +X (the flexion axis of a quadruped),
# so a positive X rotation flexes the same way on both sides and along the whole spine/tail
for o in bpy.context.scene.objects: o.select_set(o == arm)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT")
for b in arm.data.edit_bones:
    d = (b.tail - b.head).normalized()
    z = mathutils.Vector((1, 0, 0)).cross(d)
    b.align_roll(z if z.length > 0.2 else mathutils.Vector((0, -1, 0)))
bpy.ops.object.mode_set(mode="OBJECT")
xs = {b.name: round(b.matrix_local.col[0].x, 2) for b in arm.data.bones}
print("bone X·worldX min", min(xs.values()), "worst", min(xs, key=xs.get))
# mesh hygiene: loose vertices out, collapsed UV triangles opened so MikkTSpace tangents exist everywhere
import bmesh
bm = bmesh.new(); bm.from_mesh(mesh.data)
loose = [v for v in bm.verts if not v.link_faces]
bmesh.ops.delete(bm, geom=loose, context="VERTS")
uvl = bm.loops.layers.uv.active
fixed = 0
for f in bm.faces:
    a_, b_, c_ = [l[uvl].uv for l in f.loops]
    if abs((b_ - a_).cross(c_ - a_)) < 1e-10:
        e = (b_ - a_) if (b_ - a_).length > 1e-9 else mathutils.Vector((1.0, 0.0))
        perp = mathutils.Vector((-e.y, e.x)).normalized()
        f.loops[2][uvl].uv = c_ + perp * 1e-4 + (mathutils.Vector((1e-4, 0)) if (b_ - a_).length < 1e-9 else mathutils.Vector((0, 0)))
        fixed += 1
bm.to_mesh(mesh.data); bm.free(); mesh.data.update()
print("removed loose verts", len(loose), "opened degenerate UV faces", fixed)          # keep root in game skeletons (root motion)
mat = mesh.data.materials[0]
# optimized PNG for the baked normal map, packed
nimg = [n.image for n in mat.node_tree.nodes if n.type == "TEX_IMAGE" and n.image and "normal" in n.image.name][0]
from PIL import Image
opt = os.path.join(work, f"{name}_normal_4k.png")
Image.open(bpy.path.abspath(nimg.filepath_raw)).save(opt, optimize=True)
nimg.filepath = opt; nimg.reload(); nimg.name = f"{name}_normal"
# give every texture a clean name and a real file (with extension) so FBX embeds it correctly
texdir = os.path.join(work, "tex"); os.makedirs(texdir, exist_ok=True)
for img in list(bpy.data.images):
    if not img.users or img.source != "FILE":
        continue
    low = img.name.lower()
    role = "normal" if "normal" in low else "metal_rough" if "_rm" in low else "basecolor"
    ext = ".jpg" if img.file_format == "JPEG" else ".png"
    p = os.path.join(texdir, f"{name}_{role}{ext}")
    if img.packed_file:
        open(p, "wb").write(img.packed_file.data)
        img.filepath = p
        img.unpack(method="REMOVE")
    else:
        import shutil; shutil.copyfile(bpy.path.abspath(img.filepath), p); img.filepath = p
    img.name = f"{name}_{role}"
    img.reload()
mat.name = f"{name}_material"
mesh.name = f"{name}_mesh"; mesh.data.name = f"{name}_mesh"
arm.name = f"{name}_rig"; arm.data.name = f"{name}_rig"
bpy.ops.outliner.orphans_purge(do_recursive=True)
tris = sum(len(p.vertices) - 2 for p in mesh.data.polygons)
print("triangles", tris)
assert tris <= 20000

def select_only(objs):
    for o in bpy.context.scene.objects: o.select_set(o in objs)
    bpy.context.view_layer.objects.active = objs[0]

def export_glb(path, quality=95):
    arm.data.pose_position = "REST"
    select_only([arm, mesh])
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True,
        export_skins=True, export_def_bones=True, export_animations=False, export_morph=False,
        export_tangents=True, export_apply=False, export_yup=True,
        export_image_format="AUTO", export_jpeg_quality=quality, export_extras=False)
    arm.data.pose_position = "POSE"
    print("wrote", path, os.path.getsize(path) // 1024, "KB")

def export_fbx(path):
    arm.data.pose_position = "REST"
    select_only([arm, mesh])
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"ARMATURE", "MESH"},
        use_armature_deform_only=True, add_leaf_bones=False, bake_anim=False,
        primary_bone_axis="Y", secondary_bone_axis="X", axis_forward="-Z", axis_up="Y",
        apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL", mesh_smooth_type="FACE",
        use_tspace=True, path_mode="COPY", embed_textures=True)
    arm.data.pose_position = "POSE"
    print("wrote", path, os.path.getsize(path) // 1024, "KB")

export_glb(os.path.join(out, f"{name}_rigged.glb"))
export_fbx(os.path.join(out, f"{name}_rigged.fbx"))

# ---------------- IK controls (Blender only; non-deform, not in the exports) ----------------
select_only([arm])
bpy.ops.object.mode_set(mode="EDIT")
eb = arm.data.edit_bones
V = mathutils.Vector
legs = []
for s in ("L", "R"):
    legs.append(("front", s, "humerus", "radius_ulna", "metacarpus", "phalanges_fore", V((0, 0.22, 0))))
    legs.append(("hind", s, "femur", "tibia_fibula", "metatarsus", "phalanges_hind", V((0, -0.22, 0))))
ctrl = []
for kind, s, up, lo_, pw, tip, pole_off in legs:
    mid, ball_b = eb[f"{lo_}.{s}"], eb[f"{pw}.{s}"]
    toe = eb[f"{tip}.{s}"]
    joint = eb[f"{up}.{s}"].tail.copy()                     # elbow / knee
    wrist, ball = mid.tail.copy(), ball_b.tail.copy()
    fwd = toe.tail - toe.head; fwd.z = 0; fwd.normalize()
    c = eb.new(f"CTRL_{'paw' if kind == 'front' else 'foot'}.{s}")
    c.head = V((ball.x, ball.y, 0.0)); c.tail = c.head + fwd * 0.07; c.parent = eb["root"]; c.use_deform = False
    m = eb.new(f"MCH_{'wrist' if kind == 'front' else 'hock'}.{s}")
    m.head = wrist; m.tail = wrist + V((0, 0, 0.025)); m.parent = c; m.use_deform = False
    t = eb.new(f"MCH_ball.{kind}.{s}")
    t.head = ball; t.tail = ball + V((0, 0, 0.02)); t.parent = c; t.use_deform = False
    p = eb.new(f"POLE_{'elbow' if kind == 'front' else 'knee'}.{s}")
    p.head = joint + pole_off; p.tail = p.head + V((0, 0, 0.03)); p.parent = eb["root"]; p.use_deform = False
    ctrl.append((kind, s, c.name, m.name, t.name, p.name, lo_, pw))
bpy.ops.object.mode_set(mode="POSE")
pb = arm.pose.bones
rest = {b.name: (b.head.copy(), b.tail.copy()) for b in arm.pose.bones}
def chain_err(names_):
    bpy.context.view_layer.update()
    return max(max((pb[n].head - rest[n][0]).length, (pb[n].tail - rest[n][1]).length) for n in names_)
for kind, s, c, m, t, p, lo_, pw in ctrl:
    ik = pb[f"{lo_}.{s}"].constraints.new("IK")
    ik.target = arm; ik.subtarget = m; ik.pole_target = arm; ik.pole_subtarget = p
    ik.chain_count = 2; ik.use_stretch = False
    dt = pb[f"{pw}.{s}"].constraints.new("DAMPED_TRACK"); dt.target = arm; dt.subtarget = t
    up = "humerus" if kind == "front" else "femur"
    chain = [f"{up}.{s}", f"{lo_}.{s}", f"{pw}.{s}"]
    best = min(((chain_err(chain), a) for a in [math.radians(d) for d in range(-180, 180, 3)] if not setattr(ik, "pole_angle", a)), key=lambda x: x[0])
    a0 = best[1]
    best = min(((chain_err(chain), a) for a in [a0 + math.radians(d / 10) for d in range(-30, 31)] if not setattr(ik, "pole_angle", a)), key=lambda x: x[0])
    ik.pole_angle = best[1]
    print("IK", lo_, s, "pole", round(math.degrees(best[1]), 1), "rest error", f"{best[0] * 1000:.3f} mm")
# bone collections + colours
dc = arm.data.collections.new("Deform"); cc = arm.data.collections.new("Controls"); mc = arm.data.collections.new("Mechanism")
for b in arm.data.bones:
    if b.name.startswith("CTRL_") or b.name.startswith("POLE_"):
        cc.assign(b); b.color.palette = "THEME09" if b.name.endswith(".L") else "THEME01"
    elif b.name.startswith("MCH_"):
        mc.assign(b)
    else:
        dc.assign(b)
mc.is_visible = False
bpy.ops.object.mode_set(mode="OBJECT")
# IK check: lift the left front paw and the right hind foot
for cname, off in (("CTRL_paw.L", (0, -0.06, 0.10)), ("CTRL_foot.R", (0, 0.04, 0.07))):
    pb[cname].location = (0, 0, 0)
    pb[cname].matrix = mathutils.Matrix.Translation(off) @ pb[cname].matrix
bpy.context.view_layer.update()
shots = [(v, render.render_view([mesh], v, os.path.join(work, f"ik_{v}.png"), mode="material", resolution=700, samples=10)["path"]) for v in ("hero_34", "front_34_r")]
for cname in ("CTRL_paw.L", "CTRL_foot.R"):
    pb[cname].location = (0, 0, 0); pb[cname].rotation_quaternion = (1, 0, 0, 0)
bpy.context.view_layer.update()
render.contact_sheet(shots, os.path.join(work, f"{name}_ik_test.png"), title=name + " IK test (paw.L / foot.R lifted)")
arm.data.pose_position = "POSE"
for img in bpy.data.images:
    if img.users and img.source == "FILE" and not img.packed_file:
        img.pack()
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, f"{name}_rigged.blend"), compress=True)
print("wrote blend", os.path.getsize(os.path.join(out, f"{name}_rigged.blend")) // 1024, "KB")

# ---------------- 2K variant ----------------
for img in list(bpy.data.images):
    if img.users and img.size[0] > 2048:
        img.scale(2048, 2048)
export_glb(os.path.join(out, f"{name}_rigged_2k.glb"), quality=92)
