"""Step 3 - skeleton and skin weights for the low-poly frost squirrel.

Everything is computed in glTF space (metres, Y up) on the welded low-poly mesh:

* structural bones (body, head, ears, legs, tail chain and tail lobes) are placed by
  hand from measured landmarks; their weights come from part masks (harmonic fields
  on the surface, so parts only blend where they are really attached) and smooth
  distance falloff inside each part,
* every loose wind ribbon and every long thin wisp of the main shell gets its own
  bone chain along its geodesic centre line, with hat-function weights.

Output: <out>.npz (weights per render vertex) + <out>.json (bones).

Usage:  python3 -m pets.frost_squirrel.rig <bake_dir> <low_mesh.npz> <fluff_debug.npz> <lowpoly_debug.npz> <out_prefix>
"""
from __future__ import annotations

import argparse
import json

import numpy as np
from scipy.spatial import cKDTree

from . import common as cm

# ---- animal frame ------------------------------------------------------------------------
S_AXIS = np.array([0.766, 0.0, 0.643])     # animal's left
F_AXIS = np.array([-0.643, 0.0, 0.766])    # animal's forward
MID = -0.14                                # s coordinate of the sagittal plane
WIND = np.array([0.94, 0.0, -0.34])        # wind blows from the face towards the tail
WIND /= np.linalg.norm(WIND)


def A(s: float, y: float, f: float) -> np.ndarray:
    """Animal coordinates (s = left of the midline, y = up, f = forward) -> world."""
    return (MID + s) * S_AXIS + f * F_AXIS + np.array([0.0, y, 0.0])


def W(x: float, y: float, z: float) -> np.ndarray:
    return np.array([x, y, z], float)


# name, parent, head, tail, part, influence radius
TZ = -0.085   # mid plane of the fluffed tail
STRUCTURE = [
    ("root",          None,        A(0, 0.00, 0.10),      A(0, 0.06, 0.10),      "none", 0.0),
    ("hips",          "root",      A(0, 0.13, 0.03),      A(0, 0.16, 0.11),      "body", 0.150),
    ("spine",         "hips",      A(0, 0.16, 0.11),      A(0, 0.21, 0.18),      "body", 0.150),
    ("chest",         "spine",     A(0, 0.21, 0.18),      A(0, 0.29, 0.21),      "body", 0.140),
    ("neck",          "chest",     A(0, 0.29, 0.21),      A(0, 0.36, 0.23),      "body", 0.100),
    ("head",          "neck",      A(0, 0.36, 0.23),      A(0, 0.50, 0.25),      "head", 0.150),
    # feathered ears: an upright spike (two bones) and a fan of side feathers each
    ("ear.L",         "head",      A(0.09, 0.50, 0.23),   A(0.125, 0.57, 0.21),  "head", 0.075),
    ("ear_tip.L",     "ear.L",     A(0.125, 0.57, 0.21),  A(0.15, 0.645, 0.165), "head", 0.075),
    ("ear_fan.L",     "head",      A(0.13, 0.46, 0.25),   A(0.29, 0.50, 0.24),   "head", 0.065),
    ("ear.R",         "head",      A(-0.09, 0.50, 0.23),  A(-0.125, 0.57, 0.21), "head", 0.075),
    ("ear_tip.R",     "ear.R",     A(-0.125, 0.57, 0.21), A(-0.15, 0.645, 0.165), "head", 0.075),
    ("ear_fan.R",     "head",      A(-0.13, 0.46, 0.25),  A(-0.29, 0.50, 0.24),  "head", 0.065),
    ("cheek.L",       "head",      A(0.09, 0.39, 0.27),   A(0.19, 0.37, 0.24),   "head", 0.050),
    ("cheek.R",       "head",      A(-0.09, 0.39, 0.27),  A(-0.19, 0.37, 0.24),  "head", 0.050),
    ("chest_fluff",   "chest",     A(0, 0.28, 0.27),      A(0, 0.22, 0.33),      "body", 0.070),
    # the animal sits: paws measured on the mesh (left front reaches forward, right front is tucked)
    ("leg_front.L",   "chest",     A(0.11, 0.12, 0.22),   A(0.10, 0.045, 0.232), "body", 0.050),
    ("paw_front.L",   "leg_front.L", A(0.10, 0.045, 0.232), A(0.10, 0.01, 0.275), "body", 0.040),
    ("leg_front.R",   "chest",     A(-0.10, 0.12, 0.13),  A(-0.10, 0.045, 0.135), "body", 0.050),
    ("paw_front.R",   "leg_front.R", A(-0.10, 0.045, 0.135), A(-0.10, 0.01, 0.18), "body", 0.040),
    ("leg_hind.L",    "hips",      A(0.13, 0.11, 0.10),   A(0.12, 0.055, 0.15),  "body", 0.055),
    ("paw_hind.L",    "leg_hind.L", A(0.12, 0.055, 0.15), A(0.12, 0.035, 0.19),  "body", 0.035),
    ("leg_hind.R",    "hips",      A(-0.10, 0.11, 0.04),  A(-0.06, 0.055, 0.06), "body", 0.055),
    ("paw_hind.R",    "leg_hind.R", A(-0.06, 0.055, 0.06), A(-0.05, 0.035, 0.10), "body", 0.035),
    # tail: a chain up through the middle of the cloud, lobes fan out from it
    ("tail_01",       "hips",      W(-0.03, 0.20, -0.05), W(0.08, 0.24, TZ),     "tail", 0.120),
    ("tail_02",       "tail_01",   W(0.08, 0.24, TZ),     W(0.17, 0.38, TZ),     "tail", 0.150),
    ("tail_03",       "tail_02",   W(0.17, 0.38, TZ),     W(0.20, 0.52, TZ),     "tail", 0.150),
    ("tail_04",       "tail_03",   W(0.20, 0.52, TZ),     W(0.19, 0.66, TZ),     "tail", 0.140),
    ("tail_05",       "tail_04",   W(0.19, 0.66, TZ),     W(0.15, 0.78, TZ),     "tail", 0.110),
    ("tail_low_a",    "tail_01",   W(0.10, 0.17, TZ),     W(0.20, 0.08, TZ),     "tail", 0.100),
    ("tail_low_b",    "tail_low_a", W(0.20, 0.08, TZ),    W(0.34, 0.06, TZ),     "tail", 0.090),
    ("tail_back_a",   "tail_02",   W(0.25, 0.30, TZ),     W(0.36, 0.25, TZ),     "tail", 0.100),
    ("tail_back_b",   "tail_back_a", W(0.36, 0.25, TZ),   W(0.45, 0.19, TZ),     "tail", 0.080),
    ("tail_mid_a",    "tail_03",   W(0.29, 0.45, TZ),     W(0.40, 0.42, TZ),     "tail", 0.100),
    ("tail_mid_b",    "tail_mid_a", W(0.40, 0.42, TZ),    W(0.49, 0.37, TZ),     "tail", 0.080),
    ("tail_top_a",    "tail_04",   W(0.28, 0.62, TZ),     W(0.40, 0.62, TZ),     "tail", 0.100),
    ("tail_top_b",    "tail_top_a", W(0.40, 0.62, TZ),    W(0.49, 0.55, TZ),     "tail", 0.080),
    ("tail_front_a",  "tail_04",   W(0.10, 0.60, -0.10),  W(0.02, 0.67, -0.12),  "tail", 0.090),
    ("tail_front_b",  "tail_front_a", W(0.02, 0.67, -0.12), W(-0.05, 0.73, -0.13), "tail", 0.080),
]

HEAD_CENTRE = A(0, 0.44, 0.24)


def seg_distance(p: np.ndarray, a: np.ndarray, b: np.ndarray) -> np.ndarray:
    ab = b - a
    t = np.clip(((p - a) @ ab) / max(float(ab @ ab), 1e-12), 0.0, 1.0)
    return np.linalg.norm(p - (a + t[:, None] * ab), axis=1)


def chain_from_geodesic(pos, idx, dist, n_bones):
    """Joints at equal geodesic parameter; returns (joints (n+1,3), param per vertex 0..n)."""
    t = dist[idx] / max(float(dist[idx].max()), 1e-9)
    joints = []
    for j in range(n_bones + 1):
        c = j / n_bones
        win = 0.5 / n_bones if 0 < j < n_bones else 0.25 / n_bones
        sel = np.abs(t - c) <= win
        if sel.sum() < 2:
            sel = np.argsort(np.abs(t - c))[:3]
        joints.append(pos[idx][sel].mean(0))
    return np.array(joints), t * n_bones


def hat_weights(s: np.ndarray, n_bones: int) -> np.ndarray:
    centres = np.arange(n_bones) + 0.5
    w = np.clip(1.0 - np.abs(s[:, None] - centres[None]), 0.0, None)
    w[s <= 0.5, 0] = 1.0
    w[s >= n_bones - 0.5, -1] = 1.0
    return w / w.sum(1, keepdims=True)


def bones_for_length(length: float) -> int:
    return 2 if length < 0.20 else 3 if length < 0.36 else 4 if length < 0.62 else 5


def build(bake_dir, low_path, fluff_debug, lowpoly_debug, out_prefix) -> dict:
    low = np.load(low_path)
    pos, faces = low["positions"], low["faces"]
    n = len(pos)
    nrm = cm.vertex_normals(pos, faces)
    lab = cm.components(n, faces)
    main = int(np.argmax(np.bincount(lab)))
    ismain = lab == main
    adj = cm.adjacency(n, faces)
    deg = np.asarray(adj.sum(1)).ravel()

    # --- tail mask from the sculpt's harmonic field -------------------------------------
    fd = np.load(fluff_debug)
    ld = np.load(lowpoly_debug)
    phi_orig = fd["phi"][fd["inv"]]                       # per original sculpt vertex
    phi_weld = np.zeros(ld["inv"].max() + 1)
    phi_weld[ld["inv"]] = phi_orig
    import io
    from .glbio import mesh_arrays, read_glb
    hp = mesh_arrays(read_glb("build/frost/tail.glb"))["POSITION"]
    hpos = np.zeros((ld["inv"].max() + 1, 3))
    hpos[ld["inv"]] = hp
    hl = ld["lab"]
    hmain = hl == np.bincount(hl).argmax()
    _, near = cKDTree(hpos[hmain]).query(pos, k=1)
    tail_m = np.where(ismain, cm.smoothstep((phi_weld[hmain][near] - 0.30) / 0.62), 0.0)
    for _ in range(4):
        tail_m = np.where(ismain, 0.5 * tail_m + 0.5 * (adj @ tail_m) / deg, 0.0)

    # --- wisps: long thin parts of the main shell that stick out of its thick core ----------
    thick = cm.ray_thickness(pos, faces, nrm)
    core = (thick > 0.05) & ismain
    core = ((adj @ core.astype(float)) / deg > 0.5) & ismain
    d_core = cm.geodesic(n, faces, pos, np.where(core)[0], ismain)
    prot = ismain & (d_core > 0.03)
    pl = cm.components(n, faces, prot)
    wisps = []
    for c in np.unique(pl[prot]):
        idx = np.where(prot & (pl == c))[0]
        if d_core[idx].max() < 0.20:
            continue                                   # feather / lock tips stay with their part
        mask = np.zeros(n, bool)
        mask[idx] = True
        base = idx[d_core[idx] < 0.045]
        bmask = np.zeros(n, bool)
        bmask[base] = True
        bl = cm.components(n, faces, bmask)
        root_set = base[bl[base] == np.bincount(bl[base]).argmax()]
        d = cm.geodesic(n, faces, pos, root_set, mask)
        ok = np.isfinite(d[idx])
        idx = idx[ok]
        wisps.append({"idx": idx, "dist": d, "length": float(d[idx].max())})
    wisps.sort(key=lambda w: -w["length"])
    thin = prot

    # --- head / body split of the remaining main shell (harmonic, wisps stay free) ------
    wisp_mask = np.zeros(n, bool)
    for w in wisps:
        wisp_mask[w["idx"]] = True
    solid = ismain & ~wisp_mask & ~thin
    rel = np.linalg.norm(pos - HEAD_CENTRE, axis=1)
    head_seed = solid & (tail_m < 0.01) & (pos[:, 1] > 0.405) & (rel < 0.21)
    body_seed = (solid & (tail_m < 0.5) & (pos[:, 1] < 0.27)) | (ismain & (tail_m >= 0.5))
    head_m = cm.harmonic(adj, head_seed, body_seed & ~head_seed, ismain)

    # --- structural weights ----------------------------------------------------------------
    names = [b[0] for b in STRUCTURE]
    parts = {"body": (1.0 - tail_m) * (1.0 - head_m), "head": (1.0 - tail_m) * head_m, "tail": tail_m}
    weights = np.zeros((n, len(STRUCTURE)))
    for part, mask in parts.items():
        ids = [i for i, b in enumerate(STRUCTURE) if b[4] == part]
        u = np.stack([seg_distance(pos, STRUCTURE[i][2], STRUCTURE[i][3]) / STRUCTURE[i][5] for i in ids], 1)
        u = u - u.min(1, keepdims=True)
        local = np.exp(-(u / 0.22) ** 2)
        local /= local.sum(1, keepdims=True)
        weights[:, ids] += local * mask[:, None]
    weights[~ismain] = 0.0
    for _ in range(1):                                   # relax along the surface
        sm = (adj @ weights) / deg[:, None]
        weights = np.where(ismain[:, None], 0.5 * weights + 0.5 * sm, 0.0)

    bones = [{"name": b[0], "parent": b[1], "head": b[2].tolist(), "tail": b[3].tolist(), "kind": "structure"}
             for b in STRUCTURE]

    def nearest_structure(p: np.ndarray, allowed) -> str:
        best = min(allowed, key=lambda i: seg_distance(p[None], STRUCTURE[i][2], STRUCTURE[i][3])[0])
        return STRUCTURE[best][0]

    def add_chain(prefix, joints, parent):
        cols = []
        for i in range(len(joints) - 1):
            name = f"{prefix}_{chr(ord('a') + i)}"
            bones.append({"name": name, "parent": parent if i == 0 else bones[-1]["name"],
                          "head": joints[i].tolist(), "tail": joints[i + 1].tolist(), "kind": "chain"})
            cols.append(len(bones) - 1)
        return cols

    extra_cols: list[np.ndarray] = []
    chain_info = []

    # --- wisps of the main shell ------------------------------------------------------------
    for k, w in enumerate(wisps):
        idx = w["idx"]
        nb = bones_for_length(w["length"])
        joints, s = chain_from_geodesic(pos, idx, w["dist"], nb)
        dominant = np.argmax(weights[idx[np.argsort(w["dist"][idx])[:8]]].sum(0))
        cols = add_chain(f"wisp_{k + 1:02d}", joints, names[dominant])
        hw = hat_weights(s, nb)
        blend = cm.smoothstep((d_core[idx] - 0.03) / 0.05)
        block = np.zeros((n, nb))
        block[idx] = hw * blend[:, None]
        weights[idx] *= (1.0 - blend)[:, None]
        extra_cols.append(block)
        chain_info.append({"prefix": f"wisp_{k + 1:02d}", "bones": nb, "length": w["length"], "parent": names[dominant]})

    # --- loose ribbons ----------------------------------------------------------------------
    main_tree = cKDTree(pos[ismain])
    order = sorted([c for c in np.unique(lab) if c != main], key=lambda c: pos[lab == c][:, 0].mean())
    for k, c in enumerate(order):
        idx = np.where(lab == c)[0]
        mask = lab == c
        start = idx[np.argmax(np.linalg.norm(pos[idx] - pos[idx].mean(0), axis=1))]
        d0 = cm.geodesic(n, faces, pos, start, mask)
        a = idx[np.argmax(d0[idx])]
        da = cm.geodesic(n, faces, pos, a, mask)
        b = idx[np.argmax(da[idx])]
        # root = the end that is closer to the animal; ties go to the upwind end
        da_main = main_tree.query(pos[a])[0]
        db_main = main_tree.query(pos[b])[0]
        if abs(da_main - db_main) < 0.02:
            root = a if pos[a] @ WIND < pos[b] @ WIND else b
        else:
            root = a if da_main < db_main else b
        d = cm.geodesic(n, faces, pos, root, mask)
        length = float(d[idx].max())
        nb = bones_for_length(length)
        joints, s = chain_from_geodesic(pos, idx, d, nb)
        allowed = [i for i, bdef in enumerate(STRUCTURE) if bdef[0] in
                   ("head", "chest", "hips", "tail_01", "tail_02", "tail_03", "tail_04", "tail_05",
                    "tail_low_a", "tail_back_a", "tail_mid_a", "tail_top_a", "tail_front_a")]
        parent = nearest_structure(joints[0], allowed)
        add_chain(f"ribbon_{k + 1:02d}", joints, parent)
        block = np.zeros((n, nb))
        block[idx] = hat_weights(s, nb)
        extra_cols.append(block)
        chain_info.append({"prefix": f"ribbon_{k + 1:02d}", "bones": nb, "length": length, "parent": parent})

    weights = np.concatenate([weights] + extra_cols, 1)
    weights[:, 0] = np.where(weights.sum(1) < 1e-6, 1.0, weights[:, 0])    # safety: bind strays to root
    # at most four influences
    keep = np.argsort(-weights, axis=1)[:, :4]
    w4 = np.take_along_axis(weights, keep, 1)
    w4[w4 < 0.01] = 0.0
    w4 /= w4.sum(1, keepdims=True)

    render = np.load(f"{bake_dir}/low_uv.npz")
    np.savez(out_prefix + ".npz", joints=keep, weights=w4, welded_positions=pos,
             tail_mask=tail_m, head_mask=head_m, wisp_mask=wisp_mask)
    info = {"bones": bones, "chains": chain_info, "wind": WIND.tolist(),
            "frame": {"S": S_AXIS.tolist(), "F": F_AXIS.tolist(), "mid": MID}}
    with open(out_prefix + ".json", "w") as fh:
        json.dump(info, fh, indent=1)
    used = np.unique(keep[w4 > 0])
    return {"bones": len(bones), "structure": len(STRUCTURE), "wisps": len(wisps),
            "ribbons": len(order), "chains": chain_info,
            "unused_bones": [bones[i]["name"] for i in range(len(bones)) if i not in used],
            "influences_hist": np.bincount((w4 > 0).sum(1), minlength=5).tolist()}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("bake_dir")
    ap.add_argument("low")
    ap.add_argument("fluff_debug")
    ap.add_argument("lowpoly_debug")
    ap.add_argument("out_prefix")
    a = ap.parse_args()
    print(json.dumps(build(a.bake_dir, a.low, a.fluff_debug, a.lowpoly_debug, a.out_prefix), indent=1))


if __name__ == "__main__":
    main()
