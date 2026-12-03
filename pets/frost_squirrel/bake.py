"""Step 2b - new UVs for the low-poly mesh and texture transfer from the sculpt.

* UV atlas: xatlas.
* Tangents: MikkTSpace from Blender (`Mesh.calc_tangents`), the same ones the glTF
  exporter writes, so the baked normal map decodes exactly in engines.
* Transfer: every texel of the new atlas looks up the closest point of the sculpt
  (same-side check for thin ribbons) and copies base colour, roughness / metallic
  and the sculpt's shading normal (its vertex normals plus its own normal map),
  re-expressed in the low-poly tangent frame.

Usage:  python3 -m pets.frost_squirrel.bake <high.glb> <low_mesh.npz> <out_dir> [--size 4096]
"""
from __future__ import annotations

import argparse
import io
import json
import os

import numpy as np
import scipy.ndimage as ndi
from PIL import Image

from . import common as cm
from .glbio import mesh_arrays, read_glb


def unwrap(positions: np.ndarray, faces: np.ndarray, normals: np.ndarray, size: int, padding: int = 6):
    """xatlas unwrap.  Returns (vmapping, faces, uv) of the split mesh."""
    import xatlas

    atlas = xatlas.Atlas()
    atlas.add_mesh(positions.astype(np.float32), faces.astype(np.uint32), normals.astype(np.float32))
    co = xatlas.ChartOptions()
    co.max_iterations = 4
    co.normal_deviation_weight = 2.0
    co.normal_seam_weight = 4.0
    co.straightness_weight = 6.0
    co.roundness_weight = 0.01
    co.max_cost = 4.0
    po = xatlas.PackOptions()
    po.resolution = size
    po.padding = padding
    po.bilinear = True
    po.blockAlign = False
    po.bruteForce = True
    atlas.generate(co, po)
    vmapping, indices, uvs = atlas[0]
    return vmapping.astype(np.int64), indices.astype(np.int64), uvs.astype(np.float64), atlas.chart_count


def mikk_tangents(positions, faces, normals, uvs):
    """Per-corner MikkTSpace tangents (xyz, sign) computed by Blender."""
    import bpy

    mesh = bpy.data.meshes.new("tangent_tmp")
    mesh.from_pydata(positions.tolist(), [], faces.tolist())
    mesh.update()
    uv_layer = mesh.uv_layers.new(name="UVMap")
    loop_vert = np.empty(len(mesh.loops), np.int64)
    mesh.loops.foreach_get("vertex_index", loop_vert)
    uv_layer.data.foreach_set("uv", uvs[loop_vert].astype(np.float32).ravel())
    mesh.polygons.foreach_set("use_smooth", np.ones(len(mesh.polygons), bool))
    mesh.normals_split_custom_set_from_vertices(normals.tolist())
    mesh.update()
    mesh.calc_tangents(uvmap="UVMap")
    tan = np.empty(len(mesh.loops) * 3, np.float32)
    sign = np.empty(len(mesh.loops), np.float32)
    mesh.loops.foreach_get("tangent", tan)
    mesh.loops.foreach_get("bitangent_sign", sign)
    # loops are stored face by face in from_pydata order
    assert np.array_equal(loop_vert.reshape(-1, 3), faces)
    bpy.data.meshes.remove(mesh)
    return tan.reshape(-1, 3, 3).astype(np.float64), sign.reshape(-1, 3).astype(np.float64)


def rasterize(uv_tri: np.ndarray, size: int):
    """Texel centres covered by each UV triangle.  Returns (py, px, face, bary)."""
    pix = uv_tri * size                      # (F, 3, 2) in texel units; v up -> row = size - v
    out_py, out_px, out_f, out_b = [], [], [], []
    x, y = pix[..., 0], size - pix[..., 1]
    x0 = np.floor(x.min(1) - 0.5).astype(int)
    x1 = np.ceil(x.max(1) + 0.5).astype(int)
    y0 = np.floor(y.min(1) - 0.5).astype(int)
    y1 = np.ceil(y.max(1) + 0.5).astype(int)
    for f in range(len(pix)):
        xs = np.arange(max(x0[f], 0), min(x1[f], size - 1) + 1)
        ys = np.arange(max(y0[f], 0), min(y1[f], size - 1) + 1)
        if not len(xs) or not len(ys):
            continue
        gx, gy = np.meshgrid(xs + 0.5, ys + 0.5)
        ax, ay, bx, by, cx, cy = x[f, 0], y[f, 0], x[f, 1], y[f, 1], x[f, 2], y[f, 2]
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-12:
            continue
        u = ((by - cy) * (gx - cx) + (cx - bx) * (gy - cy)) / den
        v = ((cy - ay) * (gx - cx) + (ax - cx) * (gy - cy)) / den
        w = 1.0 - u - v
        # half-texel conservative margin so chart borders are covered
        eps = 0.75 / max(np.sqrt(abs(den)), 1e-6)
        inside = (u >= -eps) & (v >= -eps) & (w >= -eps)
        if not inside.any():
            continue
        out_py.append(gy[inside].astype(int))
        out_px.append(gx[inside].astype(int))
        out_f.append(np.full(int(inside.sum()), f))
        out_b.append(np.stack([u[inside], v[inside], w[inside]], 1))
    return np.concatenate(out_py), np.concatenate(out_px), np.concatenate(out_f), np.concatenate(out_b)


def sample_bilinear(img: np.ndarray, uv: np.ndarray) -> np.ndarray:
    """glTF convention: uv (0,0) = top-left of the image."""
    h, w = img.shape[:2]
    x = np.clip(uv[:, 0] * w - 0.5, 0, w - 1.001)
    y = np.clip(uv[:, 1] * h - 0.5, 0, h - 1.001)
    ix, iy = x.astype(np.int64), y.astype(np.int64)
    tx, ty = (x - ix)[:, None], (y - iy)[:, None]
    return (img[iy, ix] * (1 - tx) * (1 - ty) + img[iy, ix + 1] * tx * (1 - ty)
            + img[iy + 1, ix] * (1 - tx) * ty + img[iy + 1, ix + 1] * tx * ty)


def dilate(img: np.ndarray, valid: np.ndarray) -> np.ndarray:
    """Fill invalid texels with the nearest valid one (edge padding for mip-mapping)."""
    idx = ndi.distance_transform_edt(~valid, return_distances=False, return_indices=True)
    return img[idx[0], idx[1]]


def bake(high_path: str, low_path: str, out_dir: str, size: int = 4096) -> dict:
    os.makedirs(out_dir, exist_ok=True)
    glb = read_glb(high_path)
    arr = mesh_arrays(glb)
    hp32, hn, huv, hf = arr["POSITION"], arr["NORMAL"].astype(np.float64), arr["TEXCOORD_0"].astype(np.float64), arr["indices"]
    hpos, inv, hwf = cm.weld(hp32, hf)
    tex = [np.asarray(Image.open(io.BytesIO(glb.image_bytes(i))).convert("RGB"), np.float64) for i in range(3)]
    mat = glb.json["materials"][0]
    t_base = tex[glb.json["textures"][mat["pbrMetallicRoughness"]["baseColorTexture"]["index"]]["source"]]
    t_rm = tex[glb.json["textures"][mat["pbrMetallicRoughness"]["metallicRoughnessTexture"]["index"]]["source"]]
    t_nrm = tex[glb.json["textures"][mat["normalTexture"]["index"]]["source"]]

    low = np.load(low_path)
    lp, lf = low["positions"], low["faces"]
    ln = cm.vertex_normals(lp, lf)
    vmap, faces, uv, charts = unwrap(lp, lf, ln, size)
    pos, nrm = lp[vmap], ln[vmap]
    uv_bl = np.stack([uv[:, 0], 1.0 - uv[:, 1]], 1)       # Blender: v up
    tan, sign = mikk_tangents(pos, faces, nrm, uv_bl)

    py, px, fidx, bary = rasterize(uv_bl[faces], size)
    # one sample per texel: keep the one that is most inside its triangle
    key = py * size + px
    order = np.lexsort((-bary.min(1), key))
    key_s = key[order]
    first = np.concatenate([[True], key_s[1:] != key_s[:-1]])
    sel = order[first]
    py, px, fidx, bary = py[sel], px[sel], fidx[sel], bary[sel]
    bary_c = np.clip(bary, 0.0, None)
    bary_c /= bary_c.sum(1, keepdims=True)

    tri = faces[fidx]
    p = np.einsum("nk,nki->ni", bary_c, pos[tri])
    n_low = np.einsum("nk,nki->ni", bary, nrm[tri])
    n_low /= np.linalg.norm(n_low, axis=1, keepdims=True)
    t_low = np.einsum("nk,nki->ni", bary, tan[fidx])
    t_low /= np.maximum(np.linalg.norm(t_low, axis=1, keepdims=True), 1e-12)
    b_corner = np.cross(nrm[faces], tan) * sign[..., None]
    b_corner /= np.maximum(np.linalg.norm(b_corner, axis=2, keepdims=True), 1e-12)
    b_low = np.einsum("nk,nki->ni", bary, b_corner[fidx])
    b_low /= np.maximum(np.linalg.norm(b_low, axis=1, keepdims=True), 1e-12)

    # closest point on the sculpt
    hn_w = np.zeros_like(hpos)
    np.add.at(hn_w, inv, hn)
    hn_w /= np.maximum(np.linalg.norm(hn_w, axis=1, keepdims=True), 1e-12)
    look = cm.SurfaceLookup(hpos, hwf, hn_w)
    hface, hb, dist = look.query(p, n_low, k=8)

    corners = hf[hface]                                  # original (unwelded) vertex ids
    h_uv = np.einsum("nk,nki->ni", hb, huv[corners])
    h_n = np.einsum("nk,nki->ni", hb, hn[corners])
    h_n /= np.maximum(np.linalg.norm(h_n, axis=1, keepdims=True), 1e-12)
    # tangent frame of the sculpt triangle from its UVs (for its own normal map)
    hp = hp32[corners].astype(np.float64)
    e1, e2 = hp[:, 1] - hp[:, 0], hp[:, 2] - hp[:, 0]
    du1, du2 = huv[corners[:, 1]] - huv[corners[:, 0]], huv[corners[:, 2]] - huv[corners[:, 0]]
    det = du1[:, 0] * du2[:, 1] - du2[:, 0] * du1[:, 1]
    det = np.where(np.abs(det) < 1e-20, 1e-20, det)
    h_t = (e1 * du2[:, 1:2] - e2 * du1[:, 1:2]) / det[:, None]
    h_b = (e2 * du1[:, 0:1] - e1 * du2[:, 0:1]) / det[:, None]
    h_t -= h_n * np.einsum("ni,ni->n", h_t, h_n)[:, None]
    h_t /= np.maximum(np.linalg.norm(h_t, axis=1, keepdims=True), 1e-12)
    h_bs = np.sign(np.einsum("ni,ni->n", np.cross(h_n, h_t), h_b))
    h_b = np.cross(h_n, h_t) * np.where(h_bs == 0, 1.0, h_bs)[:, None]
    m = sample_bilinear(t_nrm, h_uv) / 255.0 * 2.0 - 1.0
    n_world = h_t * m[:, 0:1] + h_b * m[:, 1:2] + h_n * m[:, 2:3]
    n_world /= np.maximum(np.linalg.norm(n_world, axis=1, keepdims=True), 1e-12)

    # express in the low-poly tangent frame exactly as a glTF shader decodes it
    tbn = np.stack([t_low, b_low, n_low], 2)             # columns T, B, N
    local = np.linalg.solve(tbn, n_world[..., None])[..., 0]
    bad = ~np.isfinite(local).all(1) | (local[:, 2] <= 0.02)
    local[bad] = [0.0, 0.0, 1.0]
    local /= np.linalg.norm(local, axis=1, keepdims=True)

    base = sample_bilinear(t_base, h_uv)
    rm = sample_bilinear(t_rm, h_uv)

    valid = np.zeros((size, size), bool)
    valid[py, px] = True
    rng = np.random.default_rng(7)

    def image(values, dither=False):
        img = np.zeros((size, size, 3))
        img[py, px] = values
        img = dilate(img, valid)
        if dither:
            img = img + rng.uniform(-0.5, 0.5, img.shape)
        return Image.fromarray(np.clip(np.rint(img), 0, 255).astype(np.uint8))

    image(base).save(os.path.join(out_dir, "basecolor.png"))
    image(rm).resize((size // 2, size // 2), Image.LANCZOS).save(os.path.join(out_dir, "orm.png"))
    image((local * 0.5 + 0.5) * 255.0, dither=True).save(os.path.join(out_dir, "normal.png"))

    np.savez(os.path.join(out_dir, "low_uv.npz"), positions=pos, normals=nrm, uv=uv, faces=faces, vmap=vmap,
             tangents=tan, tangent_sign=sign)
    stats = {
        "atlas": size, "charts": int(charts), "vertices": int(len(pos)), "triangles": int(len(faces)),
        "texels": int(valid.sum()), "fill": float(valid.mean()),
        "transfer_distance_mm": {q: float(np.percentile(dist, q) * 1000) for q in (50, 90, 99, 100)},
        "normal_fallback_texels": int(bad.sum()),
        "roughness_mean": float(rm[:, 1].mean() / 255), "metallic_mean": float(rm[:, 2].mean() / 255),
    }
    with open(os.path.join(out_dir, "bake_stats.json"), "w") as fh:
        json.dump(stats, fh, indent=1)
    return stats


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("high")
    ap.add_argument("low")
    ap.add_argument("out_dir")
    ap.add_argument("--size", type=int, default=4096)
    a = ap.parse_args()
    print(json.dumps(bake(a.high, a.low, a.out_dir, a.size), indent=1))


if __name__ == "__main__":
    main()
