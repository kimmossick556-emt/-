"""Shared mesh helpers for the frost squirrel (서리다람쥐) pipeline."""
from __future__ import annotations

import numpy as np
import scipy.sparse as sp
import scipy.sparse.csgraph as csgraph
import scipy.sparse.linalg as spl


def weld(positions: np.ndarray, faces: np.ndarray):
    """Merge vertices with identical positions.  Returns (unique_pos, inverse, welded_faces)."""
    uniq, inverse = np.unique(positions, axis=0, return_inverse=True)
    inverse = inverse.reshape(-1)
    return uniq.astype(np.float64), inverse, inverse[faces]


def edges_of(faces: np.ndarray) -> np.ndarray:
    return np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])


def adjacency(n: int, faces: np.ndarray) -> sp.csr_matrix:
    e = edges_of(faces)
    a = sp.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)).tocsr()
    return ((a + a.T) > 0).astype(np.float64)


def components(n: int, faces: np.ndarray, keep: np.ndarray | None = None) -> np.ndarray:
    """Connected component label per vertex (optionally only through `keep` vertices)."""
    e = edges_of(faces)
    if keep is not None:
        e = e[keep[e[:, 0]] & keep[e[:, 1]]]
    a = sp.coo_matrix((np.ones(len(e), bool), (e[:, 0], e[:, 1])), shape=(n, n)).tocsr()
    return csgraph.connected_components(a, directed=False)[1]


def harmonic(adj: sp.csr_matrix, one: np.ndarray, zero: np.ndarray, domain: np.ndarray) -> np.ndarray:
    """Solve the graph Laplace equation on `domain` with Dirichlet seeds (one -> 1, zero -> 0)."""
    n = adj.shape[0]
    free = domain & ~one & ~zero
    fi = np.where(free)[0]
    lap = sp.diags(np.asarray(adj.sum(1)).ravel()) - adj
    lff = lap[fi][:, fi].tocsr()
    rhs = np.asarray(adj[fi][:, np.where(one)[0]].sum(1)).ravel()
    sol, info = spl.cg(lff, rhs, rtol=1e-9, maxiter=50000, M=sp.diags(1.0 / lff.diagonal()))
    if info != 0:
        raise RuntimeError(f"harmonic solve did not converge ({info})")
    out = np.zeros(n)
    out[one] = 1.0
    out[fi] = sol
    return out


def vertex_normals(positions: np.ndarray, faces: np.ndarray) -> np.ndarray:
    """Angle-weighted vertex normals."""
    tri = positions[faces]
    e0 = tri[:, 1] - tri[:, 0]
    e1 = tri[:, 2] - tri[:, 1]
    e2 = tri[:, 0] - tri[:, 2]
    fn = np.cross(e0, -e2)
    fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-20)

    def ang(a, b):
        c = np.einsum("ij,ij->i", a, b) / np.maximum(np.linalg.norm(a, axis=1) * np.linalg.norm(b, axis=1), 1e-20)
        return np.arccos(np.clip(c, -1.0, 1.0))

    angles = np.stack([ang(e0, -e2), ang(e1, -e0), ang(e2, -e1)], 1)
    out = np.zeros_like(positions)
    for k in range(3):
        np.add.at(out, faces[:, k], fn * angles[:, k:k + 1])
    out /= np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-20)
    return out


def smoothstep(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def bilinear(grid: np.ndarray, x: np.ndarray, y: np.ndarray, x0: float, y0: float, res: float) -> np.ndarray:
    """Sample grid[iy, ix] (cell centres at x0 + (ix + 0.5) * res) with bilinear interpolation."""
    h, w = grid.shape
    fx = np.clip((x - x0) / res - 0.5, 0, w - 1.001)
    fy = np.clip((y - y0) / res - 0.5, 0, h - 1.001)
    ix = fx.astype(np.int64)
    iy = fy.astype(np.int64)
    tx = fx - ix
    ty = fy - iy
    return (grid[iy, ix] * (1 - tx) * (1 - ty) + grid[iy, ix + 1] * tx * (1 - ty)
            + grid[iy + 1, ix] * (1 - tx) * ty + grid[iy + 1, ix + 1] * tx * ty)
