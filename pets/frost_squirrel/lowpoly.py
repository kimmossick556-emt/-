"""Step 2a - region-adaptive reduction of the frost squirrel to a triangle budget.

The 1.9 M triangle sculpt is reduced with a weighted quadric edge collapse.
The per-vertex weight ("importance") says how expensive an error is there:

* how visible the surface is (hidden creases, hole walls, undersides are cheap),
* which part it is (face > head > body / tail > loose wind ribbons).

Usage:  python3 -m pets.frost_squirrel.lowpoly <high.glb> <out.npz> --triangles 19200
"""
from __future__ import annotations

import argparse
import json

import numpy as np
import scipy.ndimage as ndi

from . import common as cm
from .glbio import mesh_arrays, read_glb

# landmarks of this model (glTF axes: Y up; the animal looks towards -X / +Z)
HEAD_CENTRE = np.array([-0.290, 0.430, 0.040])
HEAD_RADIUS = 0.215
FACE_FORWARD = np.array([-0.643, 0.0, 0.766])


def fibonacci_sphere(n: int) -> np.ndarray:
    i = np.arange(n) + 0.5
    phi = np.arccos(1 - 2 * i / n)
    theta = np.pi * (1 + 5 ** 0.5) * i
    return np.stack([np.cos(theta) * np.sin(phi), np.cos(phi), np.sin(theta) * np.sin(phi)], 1)


def exposure(pos: np.ndarray, normals: np.ndarray, directions: int = 96, res: float = 0.0016) -> np.ndarray:
    """Fraction of (weighted) view directions from which each vertex is visible."""
    dirs = fibonacci_sphere(directions)
    # a pet is looked at from the side and from above, hardly ever from below
    dir_w = np.clip(0.25 + 0.75 * cm.smoothstep((dirs[:, 1] + 0.45) / 0.5), 0.0, 1.0)
    seen = np.zeros(len(pos))
    for d, w in zip(dirs, dir_w):
        a = np.cross(d, [0.0, 1.0, 0.0] if abs(d[1]) < 0.9 else [1.0, 0.0, 0.0])
        a /= np.linalg.norm(a)
        b = np.cross(d, a)
        u, v, depth = pos @ a, pos @ b, -(pos @ d)          # depth: small = near the eye
        iu = ((u - u.min()) / res).astype(np.int64) + 2
        iv = ((v - v.min()) / res).astype(np.int64) + 2
        buf = np.full((iv.max() + 3, iu.max() + 3), np.inf)
        np.minimum.at(buf, (iv, iu), depth)
        buf = ndi.minimum_filter(buf, size=3)
        vis = (depth <= buf[iv, iu] + 0.003) & ((normals @ d) > -0.05)
        seen += w * vis
    return seen / dir_w.sum()


def importance(pos, normals, lab, main, expo) -> np.ndarray:
    """Per-vertex error weight for the quadric collapse."""
    rel = pos - HEAD_CENTRE
    dist = np.linalg.norm(rel, axis=1)
    head = cm.smoothstep((HEAD_RADIUS - dist) / 0.05) * (lab == main)
    fwd = rel @ FACE_FORWARD
    # the face: front cap of the head sphere between brow and chin
    face = head * cm.smoothstep((fwd - 0.03) / 0.06) * cm.smoothstep((0.56 - pos[:, 1]) / 0.04) \
        * cm.smoothstep((pos[:, 1] - 0.30) / 0.04)
    q = np.ones(len(pos))
    q *= 1.0 + 2.0 * head + 6.0 * face
    q[lab != main] *= 0.7                        # loose wind ribbons: silhouette only
    vis = 0.02 + 0.98 * np.clip(expo / 0.35, 0.0, 1.0) ** 1.5
    return q * vis


def decimate(pos, faces, quality, target: int):
    import pymeshlab

    ms = pymeshlab.MeshSet()
    ms.add_mesh(pymeshlab.Mesh(vertex_matrix=pos, face_matrix=faces.astype(np.int32),
                               v_scalar_array=quality.astype(np.float64)))
    ms.meshing_decimation_quadric_edge_collapse(
        targetfacenum=int(target), qualitythr=0.3, preserveboundary=True, preservenormal=True,
        preservetopology=True, optimalplacement=True, planarquadric=False,   # planar quadrics shrink thin ribbons
        qualityweight=True, autoclean=True)
    ms.meshing_remove_duplicate_faces()
    ms.meshing_remove_unreferenced_vertices()
    m = ms.current_mesh()
    return m.vertex_matrix().copy(), m.face_matrix().astype(np.int64).copy()


def build(high_path: str, out_path: str, triangles: int, debug: str | None = None) -> dict:
    glb = read_glb(high_path)
    arr = mesh_arrays(glb)
    upos, inv, wf = cm.weld(arr["POSITION"], arr["indices"])
    nrm = cm.vertex_normals(upos, wf)
    lab = cm.components(len(upos), wf)
    main = int(np.argmax(np.bincount(lab)))
    expo = exposure(upos, nrm)
    q = importance(upos, nrm, lab, main, expo)
    lp, lf = decimate(upos, wf, q, triangles)
    lab_low = cm.components(len(lp), lf)
    np.savez(out_path, positions=lp, faces=lf)
    stats = {
        "high_triangles": int(len(wf)), "low_triangles": int(len(lf)), "low_vertices": int(len(lp)),
        "low_components": int(lab_low.max() + 1),
        "exposure_pct": {p: float(np.percentile(expo, p)) for p in (5, 25, 50, 75, 95)},
    }
    if debug:
        np.savez(debug, expo=expo, quality=q, lab=lab, inv=inv)
    return stats


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("input")
    ap.add_argument("output")
    ap.add_argument("--triangles", type=int, default=19200)
    ap.add_argument("--debug")
    a = ap.parse_args()
    print(json.dumps(build(a.input, a.output, a.triangles, a.debug), indent=1))


if __name__ == "__main__":
    main()
