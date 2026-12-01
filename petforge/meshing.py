"""petforge.meshing - turn an SDF into meshes.

* :func:`mesh_sdf` - marching cubes on an auto-fitted grid (numpy +
  scikit-image, no Blender).  Narrow-band evaluation, exact X symmetry for
  symmetric scenes, vertices projected onto the true surface, welded and
  watertight.
* :func:`quad_remesh` - Blender side: QuadriFlow to a quad-dominant base mesh
  with a target face count (robust fallback: voxel remesh), reprojected onto
  the SDF.  Needs ``bpy``.
* :func:`reproject` - relax + project any mesh onto an SDF surface.

All functions return :class:`petforge.mesh.MeshData`; timings (seconds) and
grid statistics are stored in ``mesh.info`` and printed with ``verbose=True``.

Typical use
-----------
>>> from petforge import sdf, meshing                    # doctest: +SKIP
>>> hi = meshing.mesh_sdf(scene, cell=0.002)             # doctest: +SKIP
>>> base = meshing.quad_remesh(hi, target_faces=6000, field=scene)  # doctest: +SKIP
"""
from __future__ import annotations

import math
import time
import warnings
from typing import Sequence

import numpy as np

from . import curves as cv
from .mesh import MeshData, edge_report, signed_volume, vertex_normals, weld_vertices
from .sdf import SDF

__all__ = ["fit_grid", "sample_grid", "mesh_sdf", "reproject", "quad_remesh", "mesh_part_weights"]


def _log(verbose: bool, msg: str) -> None:
    if verbose:
        print(f"[petforge.meshing] {msg}", flush=True)


def fit_grid(
    lo: Sequence[float],
    hi: Sequence[float],
    cell: float,
    padding: int = 3,
    symmetric: bool = False,
    block: int = 4,
) -> tuple[np.ndarray, tuple[int, int, int]]:
    """Fit a regular node grid around bounds ``lo``..``hi``.

    Returns ``(origin, shape)``: world position of node (0, 0, 0) and the node
    counts.  Every axis has ``(n - 1)`` divisible by ``block`` (needed by the
    narrow-band sampler).  With ``symmetric=True`` the X nodes are placed at
    ``..., -cell, 0, +cell, ...`` so the grid is exactly mirror symmetric
    about X=0 and has a node plane on X=0.
    """
    lo = np.asarray(lo, dtype=np.float64) - padding * cell
    hi = np.asarray(hi, dtype=np.float64) + padding * cell
    origin = lo.copy()
    shape = []
    for ax in range(3):
        if ax == 0 and symmetric:
            half = int(math.ceil(max(abs(lo[0]), abs(hi[0])) / cell))
            half = int(math.ceil(half / block)) * block
            origin[0] = -half * cell
            shape.append(2 * half + 1)
        else:
            cells = int(math.ceil((hi[ax] - lo[ax]) / cell))
            cells = max(int(math.ceil(cells / block)) * block, block)
            shape.append(cells + 1)
    return origin, (shape[0], shape[1], shape[2])


def _eval_nodes(field, origin, cell, ix, iy, iz, chunk: int) -> np.ndarray:
    """Evaluate ``field`` at grid nodes given by index arrays (chunked)."""
    n = len(ix)
    out = np.empty(n, dtype=np.float32)
    for i in range(0, n, chunk):
        sl = slice(i, i + chunk)
        p = np.stack([ix[sl], iy[sl], iz[sl]], axis=1).astype(np.float64) * cell + origin
        out[sl] = field(p)
    return out


def sample_grid(
    field,
    origin: np.ndarray,
    shape: tuple[int, int, int],
    cell: float,
    *,
    narrow_band: bool = True,
    block: int = 4,
    lipschitz: float = 1.5,
    chunk: int = 1 << 18,
) -> tuple[np.ndarray, dict]:
    """Sample a distance field on a node grid -> float32 volume ``(nx, ny, nz)``.

    With ``narrow_band=True`` the field is first sampled on a coarse lattice
    (every ``block`` nodes); fine nodes are only evaluated inside blocks that
    can contain the surface (``|d| <= lipschitz * half block diagonal``).
    Other nodes get the nearest coarse value (correct sign, wrong magnitude),
    which is all marching cubes needs.  ``lipschitz`` is the assumed maximum
    gradient magnitude of the field (exact SDFs have 1; the default 1.5 is a
    safety factor for approximate distances - raise it if holes appear).

    Returns ``(volume, stats)``.
    """
    nx, ny, nz = shape
    stats = {"nodes": int(nx * ny * nz)}
    if not narrow_band or min(nx, ny, nz) <= 2 * block:
        ix, iy, iz = np.meshgrid(np.arange(nx), np.arange(ny), np.arange(nz), indexing="ij")
        vol = _eval_nodes(field, origin, cell, ix.ravel(), iy.ravel(), iz.ravel(), chunk)
        stats["evaluated"] = stats["nodes"]
        return vol.reshape(shape), stats
    for n in shape:
        if (n - 1) % block:
            raise ValueError("grid shape must satisfy (n - 1) % block == 0; use fit_grid()")
    cx = np.arange(0, nx, block)
    cy = np.arange(0, ny, block)
    cz = np.arange(0, nz, block)
    gx, gy, gz = np.meshgrid(cx, cy, cz, indexing="ij")
    coarse = _eval_nodes(field, origin, cell, gx.ravel(), gy.ravel(), gz.ravel(), chunk).reshape(
        len(cx), len(cy), len(cz)
    )
    # per block: smallest |d| over the 8 corners, and whether the sign changes
    absmin = np.full((len(cx) - 1, len(cy) - 1, len(cz) - 1), np.inf, dtype=np.float32)
    smin = np.full(absmin.shape, np.inf, dtype=np.float32)
    smax = np.full(absmin.shape, -np.inf, dtype=np.float32)
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                c = coarse[dx:dx + len(cx) - 1, dy:dy + len(cy) - 1, dz:dz + len(cz) - 1]
                np.minimum(absmin, np.abs(c), out=absmin)
                np.minimum(smin, c, out=smin)
                np.maximum(smax, c, out=smax)
    thresh = lipschitz * block * cell * math.sqrt(3.0) * 0.5 + cell
    active = (absmin <= thresh) | (smin * smax <= 0.0)
    # node mask: all nodes of active blocks, block faces included
    up = np.repeat(np.repeat(np.repeat(active, block, axis=0), block, axis=1), block, axis=2)
    mask = np.zeros(shape, dtype=bool)
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                mask[dx:dx + nx - 1, dy:dy + ny - 1, dz:dz + nz - 1] |= up
    rx = np.minimum((np.arange(nx) + block // 2) // block, len(cx) - 1)
    ry = np.minimum((np.arange(ny) + block // 2) // block, len(cy) - 1)
    rz = np.minimum((np.arange(nz) + block // 2) // block, len(cz) - 1)
    vol = coarse[np.ix_(rx, ry, rz)].copy()
    ix, iy, iz = np.nonzero(mask)
    vol[ix, iy, iz] = _eval_nodes(field, origin, cell, ix, iy, iz, chunk)
    stats["evaluated"] = int(len(ix) + coarse.size)
    stats["active_blocks"] = int(active.sum())
    return vol, stats


def _field_gradient(field, p: np.ndarray, eps: float) -> np.ndarray:
    if isinstance(field, SDF):
        return field.gradient(p, eps)
    g = np.empty_like(p)
    for ax in range(3):
        e = np.zeros(3)
        e[ax] = eps
        g[:, ax] = (field(p + e) - field(p - e)) / (2.0 * eps)
    return g


def _project(field, p: np.ndarray, iterations: int, max_step: float, eps: float, tol: float = 1e-7) -> np.ndarray:
    p = p.copy()
    for _ in range(int(iterations)):
        d = np.asarray(field(p), dtype=np.float64)
        if float(np.max(np.abs(d))) < tol:
            break
        g = _field_gradient(field, p, eps)
        g2 = np.maximum(np.einsum("ij,ij->i", g, g), 1e-12)
        step = (d / g2)[:, None] * g
        ln = np.linalg.norm(step, axis=1)
        step *= np.minimum(1.0, max_step / np.maximum(ln, 1e-30))[:, None]
        p -= step
    return p


def _collapse_clusters(verts: np.ndarray, faces: np.ndarray, tol: float) -> tuple[np.ndarray, np.ndarray]:
    """Merge clusters of vertices closer than ``tol`` and drop collapsed faces."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    from scipy.spatial import cKDTree

    pairs = cKDTree(verts).query_pairs(tol, output_type="ndarray")
    if len(pairs) == 0:
        return verts, faces
    n = len(verts)
    graph = coo_matrix((np.ones(len(pairs)), (pairs[:, 0], pairs[:, 1])), shape=(n, n))
    n_comp, label = connected_components(graph, directed=False)
    count = np.bincount(label, minlength=n_comp).astype(np.float64)
    new_v = np.stack(
        [np.bincount(label, weights=verts[:, k], minlength=n_comp) / count for k in range(3)], axis=1
    )
    f = label[faces]
    keep = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 2] != f[:, 0])
    return new_v, f[keep].astype(np.int32)


def mesh_sdf(
    field,
    cell: float = 0.002,
    *,
    bounds: tuple[Sequence[float], Sequence[float]] | None = None,
    padding: int = 3,
    symmetric: bool | None = None,
    narrow_band: bool = True,
    block: int = 4,
    lipschitz: float = 1.5,
    project: bool = True,
    project_iterations: int = 2,
    chunk: int = 1 << 18,
    verbose: bool = False,
) -> MeshData:
    """Mesh the zero level set of an SDF with marching cubes.

    Parameters
    ----------
    field : a :class:`petforge.sdf.SDF` node / :class:`~petforge.sdf.Scene`
        (or any callable ``f(points (N, 3)) -> (N,)`` if ``bounds`` is given).
    cell : grid spacing in meters (0.002 = 2 mm suits a 0.3 m creature:
        about 150^3 nodes, ~100k triangles).
    bounds : ``(lo, hi)`` override; default ``field.bounds()``.
    padding : extra cells around the bounds.
    symmetric : ``True`` forces an X-symmetric grid and evaluates only the +X
        half (the other half is mirrored, so the volume is *exactly*
        symmetric); ``None`` auto-detects with ``field.is_symmetric()``.
    narrow_band, block, lipschitz : see :func:`sample_grid`.
    project : move the vertices onto the exact zero set with Newton steps
        (``project_iterations``), removing the marching-cubes faceting.
    chunk : points per evaluation batch (memory bound).

    Returns
    -------
    MeshData with triangles only, outward winding, smooth normals taken from
    the SDF gradient, and ``info`` = grid shape, node counts, timings,
    ``symmetric`` flag and ``watertight`` flag.
    """
    from skimage import measure

    t_start = time.perf_counter()
    if cell <= 0:
        raise ValueError("cell must be > 0 (meters)")
    if bounds is None:
        if not hasattr(field, "bounds"):
            raise ValueError("mesh_sdf needs bounds=(lo, hi) for plain callables")
        lo, hi = field.bounds()
    else:
        lo, hi = bounds
    lo = np.asarray(lo, dtype=np.float64)
    hi = np.asarray(hi, dtype=np.float64)
    if symmetric is None:
        symmetric = bool(field.is_symmetric()) if hasattr(field, "is_symmetric") else False
    origin, shape = fit_grid(lo, hi, cell, padding=padding, symmetric=symmetric, block=block)

    t0 = time.perf_counter()
    if symmetric:
        half = (shape[0] - 1) // 2
        # +X half only (node 0 lies on X = 0); pad so (n - 1) % block == 0 holds
        h_origin = origin.copy()
        h_origin[0] = 0.0
        vol_h, stats = sample_grid(
            field, h_origin, (half + 1, shape[1], shape[2]), cell,
            narrow_band=narrow_band, block=block, lipschitz=lipschitz, chunk=chunk,
        )
        vol = np.concatenate([vol_h[:0:-1], vol_h], axis=0)
        stats["nodes"] = int(np.prod(shape))
    else:
        vol, stats = sample_grid(
            field, origin, shape, cell,
            narrow_band=narrow_band, block=block, lipschitz=lipschitz, chunk=chunk,
        )
    t_sample = time.perf_counter() - t0
    if not (float(vol.min()) < 0.0 < float(vol.max())):
        raise ValueError(
            "the SDF has no zero crossing inside the grid (empty or everything inside); "
            "check the scene bounds and the cell size"
        )

    t0 = time.perf_counter()
    with warnings.catch_warnings():
        # scikit-image still assigns to ndarray.shape (deprecated in numpy 2.5)
        warnings.simplefilter("ignore", DeprecationWarning)
        verts, faces, _, _ = measure.marching_cubes(
            vol, level=0.0, spacing=(cell, cell, cell), allow_degenerate=False
        )
    verts = verts.astype(np.float64) + origin
    verts, faces, _ = weld_vertices(verts, faces, tol=cell * 1e-5)
    # marching cubes emits near-coincident vertices where the surface grazes a
    # grid node; collapse them (QuadriFlow rejects near-zero-length edges)
    verts, faces = _collapse_clusters(verts, faces, tol=cell * 0.02)
    mesh = MeshData(vertices=verts, tris=faces)
    if signed_volume(mesh) < 0.0:
        mesh.tris = mesh.tris[:, ::-1].copy()
    t_mc = time.perf_counter() - t0

    t0 = time.perf_counter()
    if project:
        mesh.vertices = _project(field, mesh.vertices, project_iterations, max_step=cell, eps=cell * 0.05)
        if symmetric:
            # nodes of the X = 0 plane must stay on it
            on_plane = np.abs(verts[:, 0]) < cell * 1e-6
            mesh.vertices[on_plane, 0] = 0.0
    grad = _field_gradient(field, mesh.vertices, cell * 0.05)
    normals = cv.normalize(grad)
    bad = np.linalg.norm(normals, axis=1) < 0.5
    if np.any(bad):
        normals[bad] = vertex_normals(mesh.vertices, mesh.tris)[bad]
    mesh.normals = normals
    t_proj = time.perf_counter() - t0

    rep = edge_report(mesh)
    watertight = rep["boundary"] == 0 and rep["nonmanifold"] == 0 and rep["inconsistent"] == 0
    mesh.info.update(
        {
            "cell": float(cell),
            "grid_shape": tuple(int(n) for n in shape),
            "grid_origin": origin.tolist(),
            "nodes": stats["nodes"],
            "nodes_evaluated": stats["evaluated"],
            "symmetric": bool(symmetric),
            "watertight": bool(watertight),
            "triangles": mesh.n_tris,
            "time_sample": t_sample,
            "time_marching_cubes": t_mc,
            "time_project": t_proj,
            "time_total": time.perf_counter() - t_start,
        }
    )
    _log(
        verbose,
        f"mesh_sdf: grid {shape}, {stats['evaluated']:,}/{stats['nodes']:,} nodes evaluated, "
        f"{mesh.n_tris:,} tris, watertight={watertight}, symmetric={symmetric}; "
        f"sample {t_sample:.2f}s, mc {t_mc:.2f}s, project {t_proj:.2f}s",
    )
    return mesh


def _vertex_adjacency(mesh: MeshData) -> tuple[np.ndarray, np.ndarray]:
    """Unique undirected edges as two index arrays."""
    parts = []
    if mesh.n_quads:
        q = mesh.quads.astype(np.int64)
        parts.append(np.stack([q, np.roll(q, -1, axis=1)], axis=2).reshape(-1, 2))
    if mesh.n_tris:
        t = mesh.tris.astype(np.int64)
        parts.append(np.stack([t, np.roll(t, -1, axis=1)], axis=2).reshape(-1, 2))
    e = np.concatenate(parts, axis=0)
    e = np.sort(e, axis=1)
    e = np.unique(e, axis=0)
    return e[:, 0], e[:, 1]


def reproject(
    mesh: MeshData,
    field,
    *,
    relax: int = 0,
    relax_strength: float = 0.5,
    iterations: int = 4,
    max_step: float | None = None,
    symmetric: bool = False,
) -> MeshData:
    """Project mesh vertices onto the zero set of ``field`` (in place, returns ``mesh``).

    ``relax`` > 0 first runs that many rounds of Laplacian smoothing (each
    followed by a projection), which evens out vertex spacing after a remesh.
    Normals are replaced by the normalized SDF gradient.  With
    ``symmetric=True`` vertices within 1e-7 m of the X=0 plane are kept on it.
    """
    v = mesh.vertices
    lo, hi = v.min(axis=0), v.max(axis=0)
    size = float(np.max(hi - lo))
    eps = 2e-4 * size
    if max_step is None:
        max_step = 0.05 * size
    center = np.abs(v[:, 0]) < 1e-7 if symmetric else None
    if relax > 0 and mesh.n_faces:
        a, b = _vertex_adjacency(mesh)
        deg = np.zeros(len(v))
        np.add.at(deg, a, 1.0)
        np.add.at(deg, b, 1.0)
        deg = np.maximum(deg, 1.0)
        for _ in range(int(relax)):
            acc = np.zeros_like(v)
            np.add.at(acc, a, v[b])
            np.add.at(acc, b, v[a])
            v = v + relax_strength * (acc / deg[:, None] - v)
            if center is not None:
                v[center, 0] = 0.0
            v = _project(field, v, 2, max_step, eps)
    v = _project(field, v, iterations, max_step, eps)
    if center is not None:
        v[center, 0] = 0.0
    mesh.vertices = v
    mesh.normals = cv.normalize(_field_gradient(field, v, eps))
    return mesh


def mesh_part_weights(mesh: MeshData, scene) -> np.ndarray:
    """Per-vertex part influence weights ``(V, n_parts)`` of a mesh lying on
    ``scene`` (a :class:`petforge.sdf.Scene`); columns follow ``scene.part_names``."""
    return scene.weights(mesh.vertices)


def _weld_center_seam(mesh: MeshData, tol: float) -> MeshData:
    """Close the X=0 seam of a mirrored remesh.

    Symmetric QuadriFlow returns two mirrored halves whose seam vertices sit a
    few micrometers off the mirror plane and are not merged.  Open-boundary
    vertices within ``tol`` of the plane are snapped onto it and welded with
    their mirror partners.
    """
    e = np.concatenate(
        [
            np.stack([f, np.roll(f, -1, axis=1)], axis=2).reshape(-1, 2)
            for f in (mesh.quads.astype(np.int64), mesh.tris.astype(np.int64))
            if len(f)
        ],
        axis=0,
    )
    n = np.int64(mesh.n_vertices)
    key = np.minimum(e[:, 0], e[:, 1]) * n + np.maximum(e[:, 0], e[:, 1])
    uniq, counts = np.unique(key, return_counts=True)
    open_edges = uniq[counts == 1]
    if len(open_edges) == 0:
        return mesh
    bverts = np.unique(np.concatenate([open_edges // n, open_edges % n]))
    v = mesh.vertices.copy()
    seam = bverts[np.abs(v[bverts, 0]) <= tol]
    if len(seam) == 0:
        return mesh
    v[seam, 0] = 0.0
    # weld seam vertices that now coincide
    q = np.round(v[seam] / max(tol * 0.1, 1e-12)).astype(np.int64)
    _, first, inverse = np.unique(q, axis=0, return_index=True, return_inverse=True)
    remap = np.arange(mesh.n_vertices)
    remap[seam] = seam[first][inverse.reshape(-1)]
    used = np.zeros(mesh.n_vertices, dtype=bool)
    quads = remap[mesh.quads]
    tris = remap[mesh.tris]
    used[quads.reshape(-1)] = True
    used[tris.reshape(-1)] = True
    compact = np.cumsum(used) - 1
    out = MeshData(vertices=v[used], quads=compact[quads], tris=compact[tris])
    out.info = dict(mesh.info)
    return out


# ---------------------------------------------------------------------------
# Blender side
# ---------------------------------------------------------------------------

def _run_quadriflow(obj, target_faces: int, seed: int, symmetric: bool) -> bool:
    import bpy

    before = len(obj.data.polygons)
    obj.data.use_mirror_x = bool(symmetric)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    try:
        with bpy.context.temp_override(
            active_object=obj, object=obj, selected_objects=[obj], selected_editable_objects=[obj]
        ):
            res = bpy.ops.object.quadriflow_remesh(
                use_mesh_symmetry=bool(symmetric),
                use_preserve_sharp=False,
                use_preserve_boundary=False,
                smooth_normals=False,
                mode="FACES",
                target_faces=int(target_faces),
                seed=int(seed),
            )
    except RuntimeError:
        return False
    if "FINISHED" not in res:
        return False
    after = len(obj.data.polygons)
    if after == 0 or after == before:
        return False
    # sanity: QuadriFlow sometimes returns far too few / too many faces
    return 0.3 * target_faces <= after <= 3.0 * target_faces


def _run_voxel(obj, target_faces: int, area: float) -> bool:
    import bpy

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    src = obj.data.copy()
    size = math.sqrt(area / max(target_faces, 1))
    ok = False
    for _ in range(4):
        stale = obj.data
        obj.data = src.copy()
        if stale.users == 0:
            bpy.data.meshes.remove(stale)
        obj.data.remesh_voxel_size = size
        obj.data.remesh_voxel_adaptivity = 0.0
        obj.data.use_remesh_fix_poles = True
        try:
            with bpy.context.temp_override(
                active_object=obj, object=obj, selected_objects=[obj], selected_editable_objects=[obj]
            ):
                bpy.ops.object.voxel_remesh()
        except RuntimeError:
            break
        n = len(obj.data.polygons)
        if n == 0:
            break
        ok = True
        ratio = n / float(target_faces)
        if 0.85 <= ratio <= 1.15:
            break
        size *= math.sqrt(ratio)
    if src.users == 0:
        bpy.data.meshes.remove(src)
    return ok


def quad_remesh(
    mesh: MeshData,
    target_faces: int = 6000,
    *,
    field=None,
    method: str = "auto",
    symmetric: bool = False,
    relax: int = 2,
    project_iterations: int = 4,
    seed: int = 0,
    verbose: bool = False,
) -> MeshData:
    """Quad-dominant remesh of a dense triangle mesh inside Blender.

    Parameters
    ----------
    mesh : high-resolution watertight mesh (e.g. from :func:`mesh_sdf`).
    target_faces : desired face count of the result (approximate: QuadriFlow
        usually lands within a few percent, the voxel fallback within 15 %).
    field : SDF the result is re-projected onto (recommended; removes the
        shrinkage of the remeshers and gives exact normals).
    method : ``"quadriflow"``, ``"voxel"`` or ``"auto"`` (QuadriFlow first,
        voxel remesh if it fails or returns nonsense).
    symmetric : ask QuadriFlow for an X-symmetric result (it remeshes the +X
        half and mirrors it).  The voxel fallback is not symmetric.
    relax : Laplacian relax rounds during re-projection (see :func:`reproject`).
    seed : QuadriFlow seed (results are deterministic for a given seed).

    Returns
    -------
    MeshData with quads (and a few triangles), normals from the SDF when
    ``field`` is given.  ``info`` records the method used, face counts, the
    watertight flag and timings.  Requires ``bpy``.
    """
    import bpy

    from . import bl

    if method not in ("auto", "quadriflow", "voxel"):
        raise ValueError("method must be 'auto', 'quadriflow' or 'voxel'")
    t_start = time.perf_counter()
    tris = mesh.triangles()
    area = float(
        0.5
        * np.linalg.norm(
            np.cross(
                mesh.vertices[tris[:, 1]] - mesh.vertices[tris[:, 0]],
                mesh.vertices[tris[:, 2]] - mesh.vertices[tris[:, 0]],
            ),
            axis=1,
        ).sum()
    )
    # Work at a normalized size: Blender's QuadriFlow operator rejects meshes
    # with edges shorter than 1e-4 units, which marching cubes produces
    # routinely at creature scale (meters).
    lo, hi = mesh.bounds()
    unit = 100.0 / max(float(np.max(hi - lo)), 1e-9)
    area *= unit * unit
    src = MeshData(vertices=mesh.vertices * unit, tris=tris)
    obj = bl.mesh_object("_petforge_remesh", src, smooth=True)
    used = None
    t0 = time.perf_counter()
    try:
        import bmesh

        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=5e-4)
        bm.to_mesh(obj.data)
        bm.free()
        obj.data.update()
    except Exception:  # pragma: no cover - cleanup is best effort
        pass
    backup = obj.data.copy()
    try:
        if method in ("auto", "quadriflow"):
            if _run_quadriflow(obj, target_faces, seed, symmetric):
                used = "quadriflow"
            elif method == "quadriflow":
                raise RuntimeError("QuadriFlow remesh failed (try method='auto' or 'voxel')")
            else:
                _log(verbose, "QuadriFlow failed or returned an unusable mesh; using voxel remesh")
                failed = obj.data
                obj.data = backup.copy()
                if failed.users == 0:
                    bpy.data.meshes.remove(failed)
        if used is None:
            if not _run_voxel(obj, target_faces, area):
                raise RuntimeError("voxel remesh failed")
            used = "voxel"
        t_remesh = time.perf_counter() - t0
        out = bl.read_mesh(obj, world_space=False, attributes=False)
        out.vertices = out.vertices / unit
        if symmetric and used == "quadriflow":
            # seam tolerance: 5 % of the typical edge length
            edge_len = math.sqrt(area / max(out.n_faces, 1)) / unit
            out = _weld_center_seam(out, tol=0.05 * edge_len)
    finally:
        bl.delete_objects([obj])
        if backup.users == 0:
            bpy.data.meshes.remove(backup)

    t0 = time.perf_counter()
    if field is not None:
        reproject(out, field, relax=relax, iterations=project_iterations,
                  symmetric=symmetric and used == "quadriflow")
    else:
        out.compute_normals()
    t_proj = time.perf_counter() - t0
    rep = edge_report(out)
    out.info.update(
        {
            "method": used,
            "target_faces": int(target_faces),
            "faces": out.n_faces,
            "quads": out.n_quads,
            "tris": out.n_tris,
            "triangle_count": out.triangle_count,
            "watertight": rep["boundary"] == 0 and rep["nonmanifold"] == 0 and rep["inconsistent"] == 0,
            "symmetric": bool(symmetric and used == "quadriflow"),
            "time_remesh": t_remesh,
            "time_project": t_proj,
            "time_total": time.perf_counter() - t_start,
        }
    )
    _log(
        verbose,
        f"quad_remesh[{used}]: {out.n_quads} quads + {out.n_tris} tris "
        f"(target {target_faces}), watertight={out.info['watertight']}; "
        f"remesh {t_remesh:.2f}s, project {t_proj:.2f}s",
    )
    return out
