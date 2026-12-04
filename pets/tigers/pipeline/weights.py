"""Geodesic voxel binding: per-bone interior geodesic distance -> smooth skin weights."""
import os, sys, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy import ndimage, sparse
from scipy.spatial import cKDTree
from skimage.graph import MCP_Geometric
import vox

def vertex_normals(v, f):
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    n = np.zeros_like(v)
    for k in range(3):
        np.add.at(n, f[:, k], fn)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)

def adjacency(f, nv):
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    A = sparse.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(nv, nv)).tocsr()
    A = ((A + A.T) > 0).astype(float)
    return A

def compute(name, work, h=0.003, power=4.0, smooth_iters=4, max_inf=4, prune=0.015, deform_skip=("root",)):
    t0 = time.time()
    m = np.load(os.path.join(work, f"{name}_lo.npz")); v, f = m["v"], m["f"]
    bones = json.load(open(os.path.join(work, f"{name}_bones.json")))
    names = [b for b in bones if b not in deform_skip]
    occ, lo, h = vox.voxelize(v, f, h)
    occ = ndimage.binary_fill_holes(occ)
    print("vox", occ.shape, occ.sum(), f"{time.time() - t0:.1f}s", flush=True)
    idx = np.argwhere(occ)
    centers = vox.to_world(idx, lo, h)
    tree = cKDTree(centers)
    n = vertex_normals(v, f)
    probe = v - n * 0.7 * h
    dprobe, vi = tree.query(probe)
    vox_of_v = idx[vi]
    off = np.linalg.norm(v - centers[vi], axis=1)
    cost = np.where(occ, 1.0, np.inf)
    D = np.zeros((len(v), len(names)))
    for k, b in enumerate(names):
        hd, tl = np.array(bones[b][0]), np.array(bones[b][1])
        L = np.linalg.norm(tl - hd)
        s = np.linspace(0, 1, max(int(L / (0.5 * h)), 2))
        pts = hd + s[:, None] * (tl - hd)
        ii = vox.to_index(pts, lo, h)
        ii = ii[(ii >= 0).all(1) & (ii < np.array(occ.shape)).all(1)]
        ii = ii[occ[tuple(ii.T)]]
        if not len(ii):       # bone entirely outside: seed nearest interior voxels
            _, j = tree.query(pts)
            ii = idx[j]
        ii = np.unique(ii, axis=0)
        mcp = MCP_Geometric(cost, fully_connected=True)
        G, _ = mcp.find_costs([tuple(q) for q in ii])
        D[:, k] = G[tuple(vox_of_v.T)] * h + off
    D[~np.isfinite(D)] = 10.0
    print("geodesic done", f"{time.time() - t0:.1f}s", flush=True)
    W = 1.0 / np.maximum(D, 0.25 * h) ** power
    W /= W.sum(1, keepdims=True)
    # surface smoothing (uniform Laplacian), keeps weights partition-of-unity
    A = adjacency(f, len(v))
    deg = np.asarray(A.sum(1)).ravel()
    for _ in range(smooth_iters):
        W = 0.5 * W + 0.5 * (A @ W) / deg[:, None]
    # keep max_inf largest, prune, normalize
    order = np.argsort(-W, axis=1)
    keep = np.zeros_like(W, dtype=bool)
    np.put_along_axis(keep, order[:, :max_inf], True, axis=1)
    W = np.where(keep & (W >= prune), W, 0.0)
    W /= W.sum(1, keepdims=True)
    np.savez(os.path.join(work, f"{name}_weights.npz"), W=W, names=np.array(names), D=D.astype(np.float32))
    dom = np.array(names)[W.argmax(1)]
    u, c = np.unique(dom, return_counts=True)
    print("dominant vertex counts:", dict(zip(u.tolist(), c.tolist())))
    print("influences hist", np.bincount((W > 0).sum(1)))
    print("done", f"{time.time() - t0:.1f}s")
    return W, names

if __name__ == "__main__":
    compute(sys.argv[1], sys.argv[2])
