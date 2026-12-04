"""Fit a quadruped deform skeleton to a voxelized creature.  Units: m, Z up, faces -Y, left = +X."""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy import ndimage
import vox

PARAMS = {
  "tiger": dict(
    tail_base_y=0.118, lumbar_y=0.035, spine_ys=[0.035, -0.075, -0.240], spine_alpha=0.40,
    head_joint=(0.008, -0.368, 0.552), neck_mid_alpha=0.15,
    jaw=((0.012, -0.408, 0.546), (0.030, -0.482, 0.522)),
    ear_tips={"L": (0.060, -0.361, 0.624), "R": (-0.048, -0.390, 0.631)},
    front=dict(z_shoulder=0.315, z_elbow=0.215, z_wrist=0.078),
    hind=dict(hip=(0.082, 0.085, 0.315), z_knee=0.215, z_hock=0.118),
  ),
  "white_tiger": dict(
    tail_base_y=0.118, lumbar_y=0.035, spine_ys=[0.035, -0.075, -0.240], spine_alpha=0.40,
    head_joint=(0.030, -0.368, 0.556), neck_mid_alpha=0.15,
    jaw=((0.034, -0.405, 0.552), (0.055, -0.482, 0.528)),
    ear_tips={"L": (0.100, -0.368, 0.630), "R": (-0.030, -0.405, 0.632)},
    front=dict(z_shoulder=0.315, z_elbow=0.215, z_wrist=0.078),
    hind=dict(hip=(0.082, 0.085, 0.315), z_knee=0.215, z_hock=0.118),
  ),
}

def arclen(p):
    return np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]

def resample(p, s_new):
    s = arclen(p)
    return np.stack([np.interp(s_new, s, p[:, k]) for k in range(3)], 1)

def at_z(path, z):
    """first point of an upward path (paw -> body) reaching height z (interpolated)."""
    zz = path[:, 2]
    i = int(np.argmax(zz >= z))
    if i == 0:
        return path[0].copy()
    t = (z - zz[i - 1]) / max(zz[i] - zz[i - 1], 1e-9)
    return path[i - 1] + t * (path[i] - path[i - 1])

def fit(name, work):
    P = PARAMS[name]
    d = np.load(os.path.join(work, f"{name}_vox.npz")); occ, lo, h, dt = d["occ"], d["lo"], float(d["h"]), d["dt"]
    paths = json.load(open(os.path.join(work, f"{name}_paths.json")))
    verts = np.load(os.path.join(work, f"{name}_lo.npz"))["v"]
    bones = {}  # name -> (head, tail, parent, connected)
    def add(n, hd, tl, parent=None, conn=False):
        bones[n] = [np.asarray(hd, float).tolist(), np.asarray(tl, float).tolist(), parent, conn]

    # ---- solid dorsal / ventral profile of the torso along y (ignores thin fur spikes)
    solid = occ & (dt >= 0.012)
    def column_top(x, y):
        i, j = vox.to_index((x, y, 0), lo, h)[:2]
        col = solid[max(i - 2, 0):i + 3, j].any(0)
        ks = np.nonzero(col)[0]
        return lo[2] + (ks.max() + 0.5) * h + 0.012 if len(ks) else None

    sp = np.array(paths["spine"]["pts"])          # tail tip -> nose
    # ---- tail
    ib = int(np.argmax(sp[:, 1] <= P["tail_base_y"]))
    tail = sp[: ib + 1][::-1]                       # base -> tip
    s = arclen(tail); n_tail = 6
    # slightly shorter segments toward the tip (better curl)
    u = np.linspace(0, 1, n_tail + 1); u = (u + 0.35 * u ** 2) / 1.35
    tp = resample(tail, u * s[-1])
    tp[-1] = tail[-1] + (tail[-1] - tail[-4]) / max(np.linalg.norm(tail[-1] - tail[-4]), 1e-9) * 0.004
    # ---- torso spine: medial path lifted toward the back
    body = sp[ib:]
    def spine_pt(y, alpha):
        k = int(np.argmin(np.abs(body[:, 1] - y)))
        m = body[k].copy()
        top = column_top(m[0], y)
        if top is not None and top > m[2]:
            m[2] += alpha * (top - m[2])
        return np.array([0.5 * m[0], y, m[2]])
    sy = P["spine_ys"]
    S = [spine_pt(y, P["spine_alpha"]) for y in sy]
    tb = tp[0].copy(); tb[0] *= 0.5
    tp[0] = tb
    pelvis_head = S[0]
    add("root", (0, pelvis_head[1], 0), (0, pelvis_head[1] - 0.12, 0))
    add("pelvis", pelvis_head, tb, "root")
    add("lumbar", S[0], S[1], "pelvis")
    add("thorax", S[1], S[2], "lumbar", True)
    for k in range(n_tail):
        add(f"caudal_{k + 1:02d}", tp[k], tp[k + 1], "pelvis" if k == 0 else f"caudal_{k:02d}", k > 0)
    # ---- neck & head
    H = np.array(P["head_joint"])
    # neck follows the medial path between S[3] and H, lifted slightly
    kb = int(np.argmin(np.linalg.norm(body - S[2], axis=1)))
    kh = int(np.argmin(np.linalg.norm(body - H, axis=1)))
    neck = body[kb:kh + 1] if kh > kb else np.stack([S[2], H])
    sn = arclen(neck)
    nm = resample(neck, [0.5 * sn[-1]])[0] if len(neck) > 2 else 0.5 * (S[2] + H)
    nm = nm + P["neck_mid_alpha"] * (0.5 * (S[2] + H) - nm)
    nm[0] = 0.5 * (S[2][0] + H[0])
    add("cervical_lower", S[2], nm, "thorax", True)
    add("cervical_upper", nm, H, "cervical_lower", True)
    hv = verts[verts[:, 2] > 0.45]
    nose = hv[np.argmin(hv[:, 1])]
    nose_c = hv[hv[:, 1] < nose[1] + 0.012].mean(0)
    head_tail = H + 0.72 * (nose_c - H)
    add("skull", H, head_tail, "cervical_upper", True)
    jh, jt = map(np.array, P["jaw"])
    add("mandible", jh, jt, "skull")
    # ---- legs
    for sd, sgn in (("L", 1), ("R", -1)):
        fp = np.array(paths[f"front.{sd}"]["pts"]); hp = np.array(paths[f"hind.{sd}"]["pts"])
        for kind, lp in (("front", fp), ("hind", hp)):
            Q = P[kind]
            # paw: footprint of this leg near the ground
            col = at_z(lp, 0.075)
            pts = np.argwhere(occ[:, :, : int(0.03 / h)])
            pw = vox.to_world(pts, lo, h)
            near = pw[np.linalg.norm(pw[:, :2] - col[:2], axis=1) < 0.13]
            # keep the component under this leg
            dvec = near[:, :2] - col[:2]
            r = np.linalg.norm(dvec, axis=1)
            far = near[r > 0.6 * r.max()]
            tdir = (far[:, :2] - col[:2]).mean(0); tdir /= np.linalg.norm(tdir)
            proj = dvec @ tdir
            toe_len = np.percentile(proj, 98)
            ball = np.array([*(col[:2] + tdir * 0.42 * toe_len), 0.032])
            toe = np.array([*(col[:2] + tdir * (toe_len - 0.008)), 0.016])
            if kind == "front":
                Sj = at_z(lp, Q["z_shoulder"]); E = at_z(lp, Q["z_elbow"]); W = at_z(lp, Q["z_wrist"])
                E = E + np.array([0, 0.012, 0])          # elbow sits at the back of the leg
                W = W + np.array([0, 0.004, 0])
                top = Sj + np.array([-0.35 * Sj[0], 0.065, 0.105])
                add(f"scapula.{sd}", top, Sj, "thorax")
                add(f"humerus.{sd}", Sj, E, f"scapula.{sd}", True)
                add(f"radius_ulna.{sd}", E, W, f"humerus.{sd}", True)
                add(f"metacarpus.{sd}", W, ball, f"radius_ulna.{sd}", True)
                add(f"phalanges_fore.{sd}", ball, toe, f"metacarpus.{sd}", True)
            else:
                Hj = np.array(Q["hip"]) * np.array([sgn, 1, 1])
                K = at_z(lp, Q["z_knee"]) + np.array([0, -0.012, 0])   # knee forward
                A = at_z(lp, Q["z_hock"]) + np.array([0, 0.010, 0])    # hock back
                add(f"femur.{sd}", Hj, K, "pelvis")
                add(f"tibia_fibula.{sd}", K, A, f"femur.{sd}", True)
                add(f"metatarsus.{sd}", A, ball, f"tibia_fibula.{sd}", True)
                add(f"phalanges_hind.{sd}", ball, toe, f"metatarsus.{sd}", True)
    return bones

if __name__ == "__main__":
    name, work = sys.argv[1], sys.argv[2]
    b = fit(name, work)
    json.dump(b, open(os.path.join(work, f"{name}_bones.json"), "w"), indent=1)
    from overlay import draw, sheet
    bb = {k: (v[0], v[1]) for k, v in b.items() if k != "root"}
    ims = [draw(work, v, bb) for v in ("left", "right", "front", "top")]
    sheet(ims, os.path.join(work, f"{name}_skel.png"))
    sheet([draw(work, "head_left", bb, grid=0.02), draw(work, "head_front", bb, grid=0.02)], os.path.join(work, f"{name}_skel_head.png"))
    print(len(b), "bones")
