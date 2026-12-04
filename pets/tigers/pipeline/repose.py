"""Re-pose the rigged tiger into a natural standing stance and make that the bind pose."""
import sys, os, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")))
import bpy, numpy as np, mathutils
from build_rig import build
from petforge import render

name, work = sys.argv[1], sys.argv[2]
CFG = json.loads(sys.argv[3]) if len(sys.argv) > 3 else {}
NECK_PITCH = CFG.get("neck_pitch", 14.0)      # + = neck tilts forward/down
SKULL_PITCH = CFG.get("skull_pitch", -4.0)    # + = nose down (relative)
FORE = dict(a_r=3.0, a_m=22.0)                # forearm lean fwd, metacarpus (pastern) angle fwd, deg from vertical
HIND = dict(a_f=35.0, a_mt=10.0)              # femur fwd, metatarsus fwd
BALL_Z, TOE_Z = 0.032, 0.016

mesh, arm, w, names = build(name, work)
B = {b.name: (np.array(b.head_local), np.array(b.tail_local)) for b in arm.data.bones}
R_rest = {b.name: np.array(b.matrix_local)[:3, :3] for b in arm.data.bones}
V = lambda *a: np.array(a, float)
nrm = lambda v: v / np.linalg.norm(v)

def frame(Y, ref, ref_is="Z"):
    Y = nrm(Y); r = ref - (ref @ Y) * Y; r = nrm(r)
    if ref_is == "Z":
        Z = r; X = np.cross(Y, Z)
    else:
        X = r; Z = np.cross(X, Y)
    return np.stack([X, Y, Z], 1)

targets = {}   # bone -> (head, tail, Q)
def target(bn, hd, tl, ref_rest, ref_t, ref_is):
    h0, t0 = B[bn]
    Fr = frame(t0 - h0, ref_rest, ref_is); Ft = frame(tl - hd, ref_t, ref_is)
    targets[bn] = (np.asarray(hd, float), np.asarray(tl, float), Ft @ Fr.T)

def horiz(v):
    v = np.array(v, float); v[2] = 0; return nrm(v)

# ---------------- front legs ----------------
SL, SR = B["scapula.L"][1], B["scapula.R"][1]
TL, TR = B["scapula.L"][0], B["scapula.R"][0]
S_avg = V((abs(SL[0]) + abs(SR[0])) / 2, (SL[1] + SR[1]) / 2, (SL[2] + SR[2]) / 2)
T_avg = V((abs(TL[0]) + abs(TR[0])) / 2, (TL[1] + TR[1]) / 2, (TL[2] + TR[2]) / 2)
for s, sg in (("L", 1), ("R", -1)):
    S = S_avg * V(sg, 1, 1); top = T_avg * V(sg, 1, 1)
    lat = V(sg, 0, 0)
    target(f"scapula.{s}", top, S, lat, lat, "X")
    Lh = np.linalg.norm(B[f"humerus.{s}"][1] - B[f"humerus.{s}"][0])
    Lr = np.linalg.norm(B[f"radius_ulna.{s}"][1] - B[f"radius_ulna.{s}"][0])
    Lm = np.linalg.norm(B[f"metacarpus.{s}"][1] - B[f"metacarpus.{s}"][0])
    Lp = np.linalg.norm(B[f"phalanges_fore.{s}"][1] - B[f"phalanges_fore.{s}"][0])
    a_r, a_m = math.radians(FORE["a_r"]), math.radians(FORE["a_m"])
    c = (S[2] - BALL_Z - Lr * math.cos(a_r) - Lm * math.cos(a_m)) / Lh
    a_h = math.acos(np.clip(c, math.cos(math.radians(55)), math.cos(math.radians(12))))
    # if the humerus angle hit a limit, let the pastern absorb the rest
    rem = S[2] - BALL_Z - Lh * math.cos(a_h) - Lr * math.cos(a_r)
    a_m = math.acos(np.clip(rem / Lm, 0.2, 1.0))
    E = S + Lh * V(0, math.sin(a_h), -math.cos(a_h))
    Wr = E + Lr * V(0, -math.sin(a_r), -math.cos(a_r))
    ball = Wr + Lm * V(0, -math.sin(a_m), -math.cos(a_m))
    b = math.asin(np.clip((ball[2] - TOE_Z) / Lp, -0.5, 0.5))
    toe = ball + Lp * V(0, -math.cos(b), -math.sin(b))
    print(f"fore.{s}: humerus {math.degrees(a_h):.1f}  pastern {math.degrees(a_m):.1f}  ball z {ball[2]:.3f}")
    h0, e0, w0 = B[f"humerus.{s}"][0], B[f"humerus.{s}"][1], B[f"radius_ulna.{s}"][1]
    n_r = np.cross(e0 - h0, w0 - e0); n_t = np.cross(E - S, Wr - E)
    if np.linalg.norm(n_r) < 0.25 * np.linalg.norm(e0 - h0) * np.linalg.norm(w0 - e0):
        n_r = lat * np.sign(n_t[0])
    target(f"humerus.{s}", S, E, n_r, n_t, "X")
    target(f"radius_ulna.{s}", E, Wr, n_r, n_t, "X")
    f_r = horiz(B[f"phalanges_fore.{s}"][1] - B[f"phalanges_fore.{s}"][0]); f_t = V(0, -1, 0)
    target(f"metacarpus.{s}", Wr, ball, f_r, f_t, "Z")
    target(f"phalanges_fore.{s}", ball, toe, V(0, 0, 1), V(0, 0, 1), "Z")

# ---------------- hind legs ----------------
for s, sg in (("L", 1), ("R", -1)):
    H = B[f"femur.{s}"][0]
    Lf = np.linalg.norm(B[f"femur.{s}"][1] - H)
    Lt = np.linalg.norm(B[f"tibia_fibula.{s}"][1] - B[f"tibia_fibula.{s}"][0])
    Lmt = np.linalg.norm(B[f"metatarsus.{s}"][1] - B[f"metatarsus.{s}"][0])
    Lp = np.linalg.norm(B[f"phalanges_hind.{s}"][1] - B[f"phalanges_hind.{s}"][0])
    a_f, a_mt = math.radians(HIND["a_f"]), math.radians(HIND["a_mt"])
    c = (H[2] - BALL_Z - Lf * math.cos(a_f) - Lmt * math.cos(a_mt)) / Lt
    a_t = math.acos(np.clip(c, math.cos(math.radians(62)), math.cos(math.radians(25))))
    rem = H[2] - BALL_Z - Lt * math.cos(a_t) - Lmt * math.cos(a_mt)
    a_f = math.acos(np.clip(rem / Lf, 0.2, 1.0))
    K = H + Lf * V(0, -math.sin(a_f), -math.cos(a_f))
    A = K + Lt * V(0, math.sin(a_t), -math.cos(a_t))
    ball = A + Lmt * V(0, -math.sin(a_mt), -math.cos(a_mt))
    b = math.asin(np.clip((ball[2] - TOE_Z) / Lp, -0.5, 0.5))
    toe = ball + Lp * V(0, -math.cos(b), -math.sin(b))
    print(f"hind.{s}: femur {math.degrees(a_f):.1f}  tibia {math.degrees(a_t):.1f}  ball z {ball[2]:.3f}  paw y {ball[1]:+.3f} (hip y {H[1]:+.3f})")
    k0, a0 = B[f"femur.{s}"][1], B[f"tibia_fibula.{s}"][1]
    n_r = np.cross(k0 - H, a0 - k0); n_t = np.cross(K - H, A - K)
    if np.linalg.norm(n_r) < 0.25 * np.linalg.norm(k0 - H) * np.linalg.norm(a0 - k0):
        n_r = V(sg, 0, 0) * np.sign(n_t[0])
    target(f"femur.{s}", H, K, n_r, n_t, "X")
    target(f"tibia_fibula.{s}", K, A, n_r, n_t, "X")
    f_r = horiz(B[f"phalanges_hind.{s}"][1] - B[f"phalanges_hind.{s}"][0]); f_t = V(0, -1, 0)
    target(f"metatarsus.{s}", A, ball, f_r, f_t, "Z")
    target(f"phalanges_hind.{s}", ball, toe, V(0, 0, 1), V(0, 0, 1), "Z")

# ---------------- neck / head: centre the gaze, carry the head a little lower ----------------
P = B["cervical_lower"][0]
nose = B["skull"][1]
yaw = -math.atan2(nose[0] - P[0], -(nose[1] - P[1]))          # turn the nose onto the midline
def rot_about(Rm, c):
    M = np.eye(4); M[:3, :3] = Rm; M[:3, 3] = c - Rm @ c; return M
Rz = np.array(mathutils.Matrix.Rotation(yaw, 3, "Z")); Rx = np.array(mathutils.Matrix.Rotation(math.radians(NECK_PITCH), 3, "X"))
G_neck = rot_about(Rx @ Rz, P)
print(f"neck yaw {math.degrees(yaw):.1f}  pitch {NECK_PITCH}  skull pitch {SKULL_PITCH}")

def set_matrix(bn, M):
    arm.pose.bones[bn].matrix = mathutils.Matrix(M.tolist())
    bpy.context.view_layer.update()

bpy.context.view_layer.objects.active = arm
order = [b.name for b in arm.data.bones]  # parents come before children
for bn in order:
    if bn in targets:
        hd, tl, Q = targets[bn]
        M = np.eye(4); M[:3, :3] = Q @ R_rest[bn]; M[:3, 3] = hd
        set_matrix(bn, M)
    elif bn == "cervical_lower":
        set_matrix(bn, G_neck @ np.array(arm.data.bones[bn].matrix_local))
    elif bn == "skull":
        cur = np.array(arm.pose.bones[bn].matrix)
        Hh = cur[:3, 3]
        lat = cur[:3, 0] if abs(cur[0, 0]) > 0.5 else np.array([1.0, 0, 0])
        Rs = np.array(mathutils.Matrix.Rotation(math.radians(SKULL_PITCH), 3, mathutils.Vector(np.array([1.0, 0, 0]))))
        set_matrix(bn, rot_about(Rs, Hh) @ cur)

# report residual placement error
err = max(np.linalg.norm(np.array(arm.pose.bones[b].tail) - targets[b][1]) for b in targets)
print(f"max target error {err * 1000:.2f} mm")

out = os.path.join(work, "viz"); os.makedirs(out, exist_ok=True)
def sheet(tag):
    shots = []
    for v in ("hero_34", "front", "left", "bottom"):
        r = render.render_view([mesh], v, os.path.join(out, f"{name}_{tag}_{v}.png"), mode="material", resolution=600, samples=8)
        shots.append((f"{tag} {v}", r["path"]))
    return shots
mod = mesh.modifiers["Armature"]
mod.use_deform_preserve_volume = CFG.get("dqs", True)
shots = sheet("natural")
# bake: deformed mesh becomes the new rest mesh, current pose becomes the rest pose
bpy.context.view_layer.objects.active = mesh
with bpy.context.temp_override(object=mesh, active_object=mesh):
    bpy.ops.object.modifier_apply(modifier="Armature")
bpy.context.view_layer.objects.active = arm
for o in bpy.context.scene.objects: o.select_set(o == arm)
bpy.ops.object.mode_set(mode="POSE")
bpy.ops.pose.armature_apply(selected=False)
bpy.ops.object.mode_set(mode="EDIT")
for b in arm.data.edit_bones:          # consistent bone axes in the new rest pose
    d = (b.tail - b.head).normalized()
    if b.name == "root":
        b.align_roll(mathutils.Vector((0, 0, 1)))
    elif abs(d.z) > 0.7:
        b.align_roll(mathutils.Vector((0, -1, 0)))
    else:
        b.align_roll(mathutils.Vector((0, 0, 1)))
bpy.ops.object.mode_set(mode="OBJECT")
mod = mesh.modifiers.new("Armature", "ARMATURE"); mod.object = arm
co = np.empty(len(mesh.data.vertices) * 3); mesh.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
print("new bbox", co.min(0).round(3), co.max(0).round(3))
json.dump({b.name: [list(b.head_local), list(b.tail_local)] for b in arm.data.bones}, open(os.path.join(work, f"{name}_bones_natural.json"), "w"), indent=1)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(work, f"{name}_natural.blend"), compress=True)
# original pose for comparison
render.contact_sheet(shots, os.path.join(work, f"{name}_natural_sheet.png"), title=f"{name}: natural stance", columns=4)
