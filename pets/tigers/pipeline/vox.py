"""Voxelize a watertight triangle mesh by z-ray parity + medial/geodesic helpers."""
import numpy as np
from scipy import ndimage

def voxelize(v, f, h, pad=3):
    lo = v.min(0) - pad * h
    hi = v.max(0) + pad * h
    shape = np.ceil((hi - lo) / h).astype(int) + 1
    # voxel centers: lo + (i + 0.5) h ; tiny jitter avoids edge/vertex hits
    jx, jy = 1.37e-4 * h, 2.91e-4 * h
    cx = lo[0] + (np.arange(shape[0]) + 0.5) * h + jx
    cy = lo[1] + (np.arange(shape[1]) + 0.5) * h + jy
    tri = v[f]
    a, b, c = tri[:, 0], tri[:, 1], tri[:, 2]
    hits_ij, hits_z = [], []
    xmin = np.floor((tri[:, :, 0].min(1) - lo[0]) / h - 0.5).astype(int)
    xmax = np.ceil((tri[:, :, 0].max(1) - lo[0]) / h - 0.5).astype(int)
    ymin = np.floor((tri[:, :, 1].min(1) - lo[1]) / h - 0.5).astype(int)
    ymax = np.ceil((tri[:, :, 1].max(1) - lo[1]) / h - 0.5).astype(int)
    for t in range(len(f)):
        ii = np.arange(max(xmin[t], 0), min(xmax[t], shape[0] - 1) + 1)
        jj = np.arange(max(ymin[t], 0), min(ymax[t], shape[1] - 1) + 1)
        if not len(ii) or not len(jj):
            continue
        I, J = np.meshgrid(ii, jj, indexing="ij")
        px, py = cx[I].ravel(), cy[J].ravel()
        A, B, C = a[t], b[t], c[t]
        d = (B[1] - C[1]) * (A[0] - C[0]) + (C[0] - B[0]) * (A[1] - C[1])
        if abs(d) < 1e-18:
            continue
        l1 = ((B[1] - C[1]) * (px - C[0]) + (C[0] - B[0]) * (py - C[1])) / d
        l2 = ((C[1] - A[1]) * (px - C[0]) + (A[0] - C[0]) * (py - C[1])) / d
        l3 = 1 - l1 - l2
        m = (l1 >= 0) & (l2 >= 0) & (l3 >= 0)
        if m.any():
            z = l1[m] * A[2] + l2[m] * B[2] + l3[m] * C[2]
            hits_ij.append(np.stack([I.ravel()[m], J.ravel()[m]], 1))
            hits_z.append(z)
    ij = np.concatenate(hits_ij)
    z = np.concatenate(hits_z)
    kz = (z - lo[2]) / h - 0.5           # continuous voxel index of the crossing
    occ = np.zeros(shape, dtype=np.int8)
    # parity toggle: voxel k is inside if odd number of crossings below its center
    flip = np.zeros(shape, dtype=np.int16)
    k = np.clip(np.ceil(kz).astype(int), 0, shape[2] - 1)
    np.add.at(flip, (ij[:, 0], ij[:, 1], k), 1)
    occ = (np.cumsum(flip, axis=2) % 2).astype(bool)
    return occ, lo, h

def to_world(idx, lo, h):
    return lo + (np.asarray(idx, float) + 0.5) * h

def to_index(p, lo, h):
    return np.round((np.asarray(p, float) - lo) / h - 0.5).astype(int)

def medial_cost(occ, h, power=2.0):
    dt = ndimage.distance_transform_edt(occ) * h
    cost = np.full(occ.shape, np.inf)
    cost[occ] = 1.0 / np.maximum(dt[occ], 0.5 * h) ** power
    return cost, dt

def path(cost, a, b):
    from skimage.graph import MCP_Geometric
    m = MCP_Geometric(cost, fully_connected=True)
    m.find_costs([tuple(a)], [tuple(b)])
    return np.array(m.traceback(tuple(b)))

def geodesic(occ, starts):
    from skimage.graph import MCP_Geometric
    cost = np.where(occ, 1.0, np.inf)
    m = MCP_Geometric(cost, fully_connected=True)
    d, _ = m.find_costs([tuple(s) for s in starts])
    return d
