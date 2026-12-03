"""Rotate the object-space normal map with the pose field: n' = normalize(J^-T n) per texel.
usage: normalmap.py <scriptsdir> <dumpdir> <out.webp> [quality]"""
import sys, time, numpy as np
from PIL import Image
sys.path.insert(0, sys.argv[1]); import posefield as pf
d, out = sys.argv[2], sys.argv[3]
quality = int(sys.argv[4]) if len(sys.argv) > 4 else 92
img = Image.open(f'{d}/inshin_objspace_normal.webp').convert('RGB')
A = np.asarray(img).astype(np.float64)
H, W = A.shape[:2]
NRM = A / 255 * 2 - 1
owner = np.full((H, W), -1, np.int8)          # which mesh wrote the texel
POS = np.zeros((H, W, 3)); WSUM = np.zeros((H, W))
t0 = time.time()
for mi, name in enumerate(['InshinBody', 'InshinVeils']):
    P = np.fromfile(f'{d}/{name}.pos.bin', np.float32).reshape(-1, 3).astype(np.float64)
    UV = np.fromfile(f'{d}/{name}.uv.bin', np.float32).reshape(-1, 2).astype(np.float64)
    I = np.fromfile(f'{d}/{name}.idx.bin', np.uint32).reshape(-1, 3)
    px = UV * [W, H] - 0.5                    # texel-centre coordinates
    overlap = 0
    for tri in I:
        a, b, c = px[tri]
        x0, y0 = np.floor(np.minimum(np.minimum(a, b), c) - 1).astype(int)
        x1, y1 = np.ceil(np.maximum(np.maximum(a, b), c) + 1).astype(int)
        x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, W - 1), min(y1, H - 1)
        if x1 < x0 or y1 < y0: continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
        v0, v1 = b - a, c - a
        den = v0[0] * v1[1] - v1[0] * v0[1]
        if abs(den) < 1e-12: continue
        qx, qy = gx - a[0], gy - a[1]
        l1 = (qx * v1[1] - v1[0] * qy) / den
        l2 = (v0[0] * qy - qx * v0[1]) / den
        l0 = 1 - l1 - l2
        # conservative: accept texels whose centre is within ~0.7 px outside the triangle
        tol = 0.7 / max(np.sqrt(abs(den)), 1e-6)
        m = (l0 > -tol) & (l1 > -tol) & (l2 > -tol)
        if not m.any(): continue
        L0, L1, L2 = [np.clip(l, 0, 1) for l in (l0[m], l1[m], l2[m])]
        s = L0 + L1 + L2; L0, L1, L2 = L0 / s, L1 / s, L2 / s
        p = L0[:, None] * P[tri[0]] + L1[:, None] * P[tri[1]] + L2[:, None] * P[tri[2]]
        yy, xx = gy[m], gx[m]
        other = (owner[yy, xx] >= 0) & (owner[yy, xx] != mi)
        overlap += other.sum()
        owner[yy, xx] = mi
        POS[yy, xx] = p
    print(name, 'rasterized', f'{time.time()-t0:.1f}s', 'overlap texels with other mesh:', overlap)
cov = owner >= 0
print('coverage', cov.mean().round(3))
M = np.tile(np.eye(3), (H, W, 1, 1))
for mi, kind in [(0, 'body'), (1, 'veils')]:
    sel = (owner == mi) & (POS[..., 1] > 0.95)
    X = POS[sel]
    print(kind, 'texels to transform', len(X))
    for k0 in range(0, len(X), 400000):
        Xc = X[k0:k0 + 400000]
        J = pf.jacobian(Xc, kind)
        Mi = np.linalg.inv(J).transpose(0, 2, 1)
        idx = np.nonzero(sel)
        M[idx[0][k0:k0 + 400000], idx[1][k0:k0 + 400000]] = Mi
print('jacobians', f'{time.time()-t0:.1f}s')
# dilate the matrix field into the gutters (8 px) so mip levels / bilinear taps at seams stay consistent
filled = cov.copy(); Mf = M.copy()
for it in range(8):
    acc = np.zeros_like(Mf); cnt = np.zeros((H, W))
    for dy, dx in [(-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)]:
        sh = np.roll(np.roll(filled, dy, 0), dx, 1)
        acc += np.roll(np.roll(Mf, dy, 0), dx, 1) * sh[..., None, None]; cnt += sh
    grow = (~filled) & (cnt > 0)
    Mf[grow] = acc[grow] / cnt[grow][:, None, None]
    filled |= grow
NEW = np.einsum('hwij,hwj->hwi', Mf, NRM)
nn = np.linalg.norm(NEW, axis=-1, keepdims=True)
NEW = np.where(nn > 1e-6, NEW / np.maximum(nn, 1e-6), NRM)
changed = filled & (np.abs(Mf - np.eye(3)).sum((-1, -2)) > 1e-6)
OUT = A.copy()
OUT[changed] = np.clip(np.round((NEW[changed] + 1) / 2 * 255), 0, 255)
ang = np.degrees(np.arccos(np.clip((NEW * NRM).sum(-1) / np.maximum(np.linalg.norm(NRM, axis=-1), 1e-6), -1, 1)))
print('changed texels', changed.sum(), 'max angle', ang[changed].max().round(2), 'p99', np.percentile(ang[changed], 99).round(2))
Image.fromarray(OUT.astype(np.uint8)).save(out, 'WEBP', quality=quality, method=6)
Image.fromarray(OUT.astype(np.uint8)).save(out.replace('.webp', '.png'))
vis = np.clip(ang * 20, 0, 255).astype(np.uint8)
Image.fromarray(vis).resize((1024, 1024)).save(out.replace('.webp', '_angle.png'))
print('done', f'{time.time()-t0:.1f}s')
