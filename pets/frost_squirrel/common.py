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


def vertex_face_table(n_vertices: int, faces: np.ndarray, width: int = 12) -> np.ndarray:
    """(V, width) table of incident face indices (padded by repeating the first one)."""
    order = np.argsort(faces.ravel(), kind="stable")
    vert = faces.ravel()[order]
    face = order // 3
    start = np.searchsorted(vert, np.arange(n_vertices))
    count = np.bincount(vert, minlength=n_vertices)
    table = np.empty((n_vertices, width), np.int64)
    for k in range(width):
        idx = start + np.minimum(k, np.maximum(count - 1, 0))
        table[:, k] = face[np.minimum(idx, len(face) - 1)]
    return table


def closest_on_triangles(p: np.ndarray, a: np.ndarray, b: np.ndarray, c: np.ndarray):
    """Closest point on triangles (broadcast).  Returns (barycentric (...,3), squared distance)."""
    ab, ac, ap = b - a, c - a, p - a
    d1 = np.einsum("...i,...i->...", ab, ap)
    d2 = np.einsum("...i,...i->...", ac, ap)
    bp = p - b
    d3 = np.einsum("...i,...i->...", ab, bp)
    d4 = np.einsum("...i,...i->...", ac, bp)
    cp = p - c
    d5 = np.einsum("...i,...i->...", ab, cp)
    d6 = np.einsum("...i,...i->...", ac, cp)
    va = d3 * d6 - d5 * d4
    vb = d5 * d2 - d1 * d6
    vc = d1 * d4 - d3 * d2
    eps = 1e-30
    # interior
    denom = 1.0 / np.maximum(va + vb + vc, eps)
    v = vb * denom
    w = vc * denom
    u = 1.0 - v - w
    # edge / vertex regions (later assignments override earlier ones)
    def setr(mask, uu, vv, ww):
        nonlocal u, v, w
        u = np.where(mask, uu, u)
        v = np.where(mask, vv, v)
        w = np.where(mask, ww, w)
    zero = np.zeros_like(u)
    one = np.ones_like(u)
    t_bc = np.clip((d4 - d3) / np.maximum((d4 - d3) + (d5 - d6), eps), 0, 1)
    setr((va <= 0) & ((d4 - d3) >= 0) & ((d5 - d6) >= 0), zero, 1 - t_bc, t_bc)
    t_ac = np.clip(d2 / np.maximum(d2 - d6, eps), 0, 1)
    setr((vb <= 0) & (d2 >= 0) & (d6 <= 0), 1 - t_ac, zero, t_ac)
    t_ab = np.clip(d1 / np.maximum(d1 - d3, eps), 0, 1)
    setr((vc <= 0) & (d1 >= 0) & (d3 <= 0), 1 - t_ab, t_ab, zero)
    setr((d6 >= 0) & (d5 <= d6), zero, zero, one)
    setr((d3 >= 0) & (d4 <= d3), zero, one, zero)
    setr((d1 <= 0) & (d2 <= 0), one, zero, zero)
    q = a * u[..., None] + b * v[..., None] + c * w[..., None]
    d = p - q
    return np.stack([u, v, w], -1), np.einsum("...i,...i->...", d, d)


class SurfaceLookup:
    """Closest point queries against a triangle mesh via the nearest vertices' incident faces."""

    def __init__(self, positions: np.ndarray, faces: np.ndarray, normals: np.ndarray | None = None, width: int = 12):
        from scipy.spatial import cKDTree
        self.pos = np.asarray(positions, np.float64)
        self.faces = faces
        self.normals = normals if normals is not None else vertex_normals(self.pos, faces)
        self.tree = cKDTree(self.pos)
        self.table = vertex_face_table(len(self.pos), faces, width)

    def query(self, points: np.ndarray, normals: np.ndarray | None = None, k: int = 6, chunk: int = 150000):
        """Returns (face index, barycentric, distance) per point.

        With `normals`, vertices whose normal opposes the query normal are skipped, so
        the two sides of thin ribbons are not mixed up."""
        n = len(points)
        out_f = np.empty(n, np.int64)
        out_b = np.empty((n, 3))
        out_d = np.empty(n)
        for s in range(0, n, chunk):
            p = points[s:s + chunk]
            _, nn = self.tree.query(p, k=k, workers=-1)
            nn = nn.reshape(len(p), -1)
            if normals is not None:
                agree = np.einsum("nki,ni->nk", self.normals[nn], normals[s:s + chunk]) > 0.15
                first = np.where(agree.any(1), agree.argmax(1), 0)
                near = nn[np.arange(len(p)), first]
            else:
                near = nn[:, 0]
            cand = self.table[near]                         # (n, width)
            tri = self.pos[self.faces[cand]]                # (n, width, 3, 3)
            bary, d2 = closest_on_triangles(p[:, None, :], tri[:, :, 0], tri[:, :, 1], tri[:, :, 2])
            best = d2.argmin(1)
            ar = np.arange(len(p))
            out_f[s:s + chunk] = cand[ar, best]
            out_b[s:s + chunk] = bary[ar, best]
            out_d[s:s + chunk] = np.sqrt(d2[ar, best])
        return out_f, out_b, out_d


def ray_thickness(positions: np.ndarray, faces: np.ndarray, normals: np.ndarray, max_dist: float = 0.25,
                  chunk: int = 400) -> np.ndarray:
    """Distance from every vertex to the opposite wall along the inward normal (Moller-Trumbore)."""
    tri = positions[faces]
    a = tri[:, 0]
    e1 = tri[:, 1] - a
    e2 = tri[:, 2] - a
    out = np.full(len(positions), max_dist)
    for s in range(0, len(positions), chunk):
        o = positions[s:s + chunk] - normals[s:s + chunk] * 1e-4
        d = -normals[s:s + chunk]
        pvec = np.cross(d[:, None, :], e2[None])                 # (n, F, 3)
        det = np.einsum("fi,nfi->nf", e1, pvec)
        inv = 1.0 / np.where(np.abs(det) < 1e-14, 1e-14, det)
        tvec = o[:, None, :] - a[None]
        u = np.einsum("nfi,nfi->nf", tvec, pvec) * inv
        qvec = np.cross(tvec, e1[None])
        v = np.einsum("ni,nfi->nf", d, qvec) * inv
        t = np.einsum("fi,nfi->nf", e2, qvec) * inv
        hit = (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & (t > 1e-4) & (np.abs(det) > 1e-14)
        t = np.where(hit, t, max_dist)
        out[s:s + chunk] = t.min(1)
    return out


def geodesic(n: int, faces: np.ndarray, positions: np.ndarray, sources, mask: np.ndarray | None = None) -> np.ndarray:
    """Dijkstra distance along mesh edges from a set of source vertices."""
    import scipy.sparse.csgraph as csg
    e = np.unique(np.sort(edges_of(faces), axis=1), axis=0)
    if mask is not None:
        e = e[mask[e[:, 0]] & mask[e[:, 1]]]
    w = np.linalg.norm(positions[e[:, 0]] - positions[e[:, 1]], axis=1)
    g = sp.coo_matrix((w, (e[:, 0], e[:, 1])), shape=(n, n)).tocsr()
    d = csg.dijkstra(g, directed=False, indices=np.atleast_1d(sources), min_only=True)
    return d
