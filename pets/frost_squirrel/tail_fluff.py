"""Step 1 - make the flat tail of the frost squirrel full.

The Tripo model has a tail that is a ~0.11 m thick slab standing in the X/Y
plane (it was generated from a 3/4 picture).  This script moves the two big
side faces of that slab apart along Z with a dome-shaped amplitude, so the tail
becomes a round volume while

* every vertex that is not tail (head, body, legs, ears, body ribbons) stays
  bit-identical,
* the relief on the tail faces (swirls, locks) is translated, not scaled,
* UVs, indices and textures are written back untouched.

Usage:  python3 -m pets.frost_squirrel.tail_fluff <in.glb> <out.glb> [--debug dir]
"""
from __future__ import annotations

import argparse
import json
import os

import numpy as np
import scipy.ndimage as ndi
from scipy.spatial import cKDTree

from . import common as cm
from .glbio import mesh_arrays, read_glb, write_glb

# ---- tunables ---------------------------------------------------------------------------
RES = 0.003            # raster cell of the tail maps (m)
X0, Y0 = -0.30, -0.02  # raster origin
GW, GH = 280, 280      # raster size  -> covers x -0.30..0.54, y -0.02..0.82
BULGE_FRONT = 0.080    # how far the +Z face moves at the dome centre (m)
BULGE_BACK = 0.096     # how far the -Z face moves at the dome centre (m)
DOME_RADIUS = 0.150    # distance from the silhouette at which the dome is fully out (m)
DOME_POWER = 1.6       # > 1: the dome leaves the silhouette without a crease
CORE_FRACTION = 0.60   # part of the local half thickness that is stretched (rest moves rigidly)
CORE_MIN = 0.018       # minimum half width of the stretched core (m)
CORE_EASE = 0.25       # rounding of the ramp ends, in core half widths
MAX_STRETCH = 3.6      # cap for the stretch of walls that cross the core
PHI_LO, PHI_HI = 0.30, 0.92   # harmonic field -> tail weight ramp


def segment_tail(pos: np.ndarray, faces: np.ndarray):
    """Return (labels, main, phi): phi = 1 on the tail, 0 on body, harmonic in the root."""
    n = len(pos)
    lab = cm.components(n, faces)
    main = int(np.argmax(np.bincount(lab)))
    ismain = lab == main
    x, y, z = pos.T
    # above the rump the tail and the head are separate pieces of the main shell
    upper = ismain & (y > 0.33)
    lu = cm.components(n, faces, upper)
    tail_l = np.bincount(lu[upper & (x > 0.3)]).argmax()
    head_l = np.bincount(lu[upper & (x < -0.3)]).argmax()
    tail_seed = (upper & (lu == tail_l)) | (ismain & (x > 0.17))
    body_seed = ((upper & (lu == head_l)) | (ismain & ((x < -0.14) | ((z > 0.03) & (x < -0.02) & (y < 0.5))))) & ~tail_seed
    phi = cm.harmonic(cm.adjacency(n, faces), tail_seed, body_seed, ismain)
    return lab, main, phi


def _splat(shape, ix, iy, values, mode):
    grid = np.full(shape, -np.inf if mode == "max" else np.inf)
    ok = (ix >= 0) & (ix < shape[1]) & (iy >= 0) & (iy < shape[0])
    (np.maximum if mode == "max" else np.minimum).at(grid, (iy[ok], ix[ok]), values[ok])
    return grid


def _fill_smooth(grid: np.ndarray, valid: np.ndarray, sigma: float) -> np.ndarray:
    """Normalised gaussian smoothing that ignores invalid cells and extrapolates into them."""
    v = np.where(valid, grid, 0.0)
    num = ndi.gaussian_filter(v, sigma, mode="nearest")
    den = ndi.gaussian_filter(valid.astype(np.float64), sigma, mode="nearest")
    out = num / np.maximum(den, 1e-6)
    # far from any data: nearest valid value
    far = den < 1e-3
    if far.any():
        idx = ndi.distance_transform_edt(~valid, return_distances=False, return_indices=True)
        out[far] = grid[idx[0][far], idx[1][far]]
    return out


def build_maps(pos, faces, lab, main, phi, w, moved_comp):
    """Raster maps over (x, y) that define the warp."""
    x, y, z = pos.T
    ix = np.floor((x - X0) / RES).astype(np.int64)
    iy = np.floor((y - Y0) / RES).astype(np.int64)
    shape = (GH, GW)

    core = (lab == main) & (phi > 0.5)
    fixed = ~core & ~np.isin(lab, moved_comp) & (w < 0.02)
    zmax = _splat(shape, ix[core], iy[core], z[core], "max")
    zmin = _splat(shape, ix[core], iy[core], z[core], "min")
    occ = np.isfinite(zmax)
    occ = ndi.binary_closing(occ, iterations=1)

    # silhouette of the tail mass: fill through-holes, drop thin wisps
    mass = ndi.binary_fill_holes(occ)
    mass = ndi.binary_opening(mass, structure=ndi.generate_binary_structure(2, 1), iterations=5)
    edge = ndi.distance_transform_edt(mass) * RES
    edge = ndi.gaussian_filter(edge, 2.0)
    dome = np.sin(0.5 * np.pi * np.clip(edge / DOME_RADIUS, 0.0, 1.0)) ** DOME_POWER

    # smooth face levels (robust against floating wisps and big overlapping locks: median first)
    valid = np.isfinite(zmax)
    zf = np.where(valid, zmax, np.nan)
    zb = np.where(valid, zmin, np.nan)
    with np.errstate(all="ignore"):
        zf_med = ndi.generic_filter(zf, np.nanmedian, size=15, mode="nearest")
        zb_med = ndi.generic_filter(zb, np.nanmedian, size=15, mode="nearest")
    vmed = np.isfinite(zf_med)
    zf_s = _fill_smooth(np.nan_to_num(zf_med), vmed, 7.0)
    zb_s = _fill_smooth(np.nan_to_num(zb_med), vmed, 7.0)
    mid = 0.5 * (zf_s + zb_s)
    half = np.maximum(0.5 * (zf_s - zb_s), 0.0)
    core_half = np.clip(CORE_FRACTION * half, CORE_MIN, 0.06)
    core_half = ndi.gaussian_filter(core_half, 4.0, mode="nearest")

    # clearance towards geometry that does not move (body in front, anything behind)
    hfix = z[fixed] - cm.bilinear(mid, x[fixed], y[fixed], X0, Y0, RES)
    fx, fy = ix[fixed], iy[fixed]
    front_obst = _splat(shape, fx[hfix > 0], fy[hfix > 0], z[fixed][hfix > 0], "min")
    back_obst = _splat(shape, fx[hfix < 0], fy[hfix < 0], z[fixed][hfix < 0], "max")
    clear_f = np.where(np.isfinite(front_obst), front_obst - zf_s, 1.0)
    clear_b = np.where(np.isfinite(back_obst), zb_s - back_obst, 1.0)

    def limit(clear):
        lim = np.clip(0.75 * (clear - 0.012), 0.0, 1.0)
        lim = ndi.minimum_filter(lim, size=11, mode="nearest")
        return ndi.gaussian_filter(lim, 4.0, mode="nearest")

    def softmin(a, b, k=0.006):
        m = np.minimum(a, b)
        return m - k * np.log(np.exp(-(a - m) / k) + np.exp(-(b - m) / k)) + k * np.log(2.0) * np.exp(-np.abs(a - b) / k)

    stretch_cap = (MAX_STRETCH - 1.0) * core_half
    amp_f = softmin(softmin(BULGE_FRONT * dome, limit(clear_f)), stretch_cap * BULGE_FRONT / BULGE_BACK)
    amp_b = softmin(softmin(BULGE_BACK * dome, limit(clear_b)), stretch_cap)
    amp_f = np.clip(ndi.gaussian_filter(amp_f, 3.0), 0.0, None) * (dome > 0)
    amp_b = np.clip(ndi.gaussian_filter(amp_b, 3.0), 0.0, None) * (dome > 0)
    return {"mid": mid, "core_half": core_half, "amp_f": amp_f, "amp_b": amp_b,
            "dome": dome, "half": half, "mass": mass.astype(np.float64)}


def _ramp(u: np.ndarray) -> np.ndarray:
    """Odd ramp -1..1: slope 1 through the core, quadratic ease-out over +-CORE_EASE at the ends."""
    a = CORE_EASE
    v = np.abs(u)
    lin = np.minimum(v, 1.0 - a)
    t = np.clip((v - (1.0 - a)) / (2.0 * a), 0.0, 1.0)
    return np.sign(u) * (lin + 2.0 * a * (t - 0.5 * t * t))


def warp_dz(pos: np.ndarray, maps: dict) -> np.ndarray:
    """Z displacement of the space warp at arbitrary points."""
    x, y, z = pos.T
    s = lambda g: cm.bilinear(maps[g], x, y, X0, Y0, RES)
    u = (z - s("mid")) / s("core_half")
    bf, bb = s("amp_f"), s("amp_b")
    both = np.minimum(bf, bb)
    step = cm.smoothstep(np.abs(u) / (1.0 + CORE_EASE))   # one-sided remainder, zero slope at the mid surface
    # every term is non-decreasing in z, so the warp can never fold
    return both * _ramp(u) + np.where(u > 0, (bf - both) * step, -(bb - both) * step)


def ribbon_weights(pos, faces, lab, main, w_main, comps):
    """Weights for separate ribbon shells: follow the tail where they hug it."""
    n = len(pos)
    w = np.zeros(n)
    tree = cKDTree(pos[lab == main])
    wm = w_main[lab == main]
    adj = cm.adjacency(n, faces)
    for c in comps:
        idx = np.where(lab == c)[0]
        dist, near = tree.query(pos[idx], k=1)
        wc = wm[near]
        sub = adj[idx][:, idx]
        deg = np.maximum(np.asarray(sub.sum(1)).ravel(), 1.0)
        for _ in range(200):                   # diffuse along the ribbon
            wc = 0.5 * wc + 0.5 * (sub @ wc) / deg
        w[idx] = cm.smoothstep((wc - 0.15) / 0.7)
    return w


def fluff(in_path: str, out_path: str, debug: str | None = None) -> dict:
    glb = read_glb(in_path)
    prim = glb.json["meshes"][0]["primitives"][0]
    arr = mesh_arrays(glb)
    pos32, nrm32, faces = arr["POSITION"], arr["NORMAL"], arr["indices"]
    upos, inv, wf = cm.weld(pos32, faces)
    n = len(upos)

    lab, main, phi = segment_tail(upos, wf)
    w = np.where(lab == main, cm.smoothstep((phi - PHI_LO) / (PHI_HI - PHI_LO)), 0.0)

    # ribbons: every separate shell gets proximity weights; ones that stay ~0 are untouched
    others = [c for c in np.unique(lab) if c != main]
    w_r = ribbon_weights(upos, wf, lab, main, w, others)
    moved_comp = [c for c in others if w_r[lab == c].max() > 0.5]
    for c in others:
        if c not in moved_comp:
            w_r[lab == c] = 0.0
    w = w + w_r

    maps = build_maps(upos, wf, lab, main, phi, w, moved_comp)
    dz = w * warp_dz(upos, maps)
    dz[np.abs(dz) < 2e-5] = 0.0
    new = upos.copy()
    new[:, 2] += dz
    moved = dz != 0.0

    n_old = cm.vertex_normals(upos, wf)
    n_new = cm.vertex_normals(new, wf)
    stored = nrm32.astype(np.float64)
    upd = stored + (n_new - n_old)[inv]
    upd /= np.maximum(np.linalg.norm(upd, axis=1, keepdims=True), 1e-20)

    mv = moved[inv]
    out_pos = pos32.copy()
    out_pos[mv, 2] = (pos32[mv, 2].astype(np.float64) + dz[inv][mv]).astype(np.float32)
    out_nrm = nrm32.copy()
    out_nrm[mv] = upd[mv].astype(np.float32)

    glb.write_accessor(prim["attributes"]["POSITION"], out_pos)
    glb.write_accessor(prim["attributes"]["NORMAL"], out_nrm)
    write_glb(out_path, glb)

    # stretch statistics of moved triangles
    def area(p):
        t = p[wf]
        return 0.5 * np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1)
    a0, a1 = area(upos), area(new)
    tm = moved[wf].any(1)
    ratio = a1[tm] / np.maximum(a0[tm], 1e-16)
    stats = {
        "vertices": int(len(pos32)), "moved_vertices": int(mv.sum()),
        "moved_components": {int(c): [upos[lab == c].min(0).round(3).tolist(), upos[lab == c].max(0).round(3).tolist()]
                             for c in moved_comp},
        "fixed_components": {int(c): [upos[lab == c].min(0).round(3).tolist(), upos[lab == c].max(0).round(3).tolist()]
                             for c in others if c not in moved_comp},
        "max_dz": float(dz.max()), "min_dz": float(dz.min()),
        "area_ratio_pct": {p: float(np.percentile(ratio, p)) for p in (50, 90, 99, 99.9)},
        "area_weighted_ratio": float(a1[tm].sum() / a0[tm].sum()),
        "flipped_triangles": int((np.einsum("ij,ij->i", np.cross(new[wf][:, 1] - new[wf][:, 0], new[wf][:, 2] - new[wf][:, 0]),
                                             np.cross(upos[wf][:, 1] - upos[wf][:, 0], upos[wf][:, 2] - upos[wf][:, 0])) < 0).sum()),
    }
    if debug:
        os.makedirs(debug, exist_ok=True)
        np.savez(os.path.join(debug, "tail_fluff_debug.npz"), w=w, phi=phi, lab=lab, dz=dz, inv=inv,
                 **{f"map_{k}": v for k, v in maps.items()})
        with open(os.path.join(debug, "tail_fluff_stats.json"), "w") as fh:
            json.dump(stats, fh, indent=1)
    return stats


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("input")
    ap.add_argument("output")
    ap.add_argument("--debug")
    a = ap.parse_args()
    print(json.dumps(fluff(a.input, a.output, a.debug), indent=1))


if __name__ == "__main__":
    main()
