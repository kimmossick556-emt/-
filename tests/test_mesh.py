"""Unit tests for petforge.mesh (numpy only)."""
import numpy as np
import pytest

from petforge import mesh as pm


def _cube() -> pm.MeshData:
    v = np.array([[x, y, z] for z in (0, 1) for y in (0, 1) for x in (0, 1)], float)
    quads = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    return pm.MeshData(vertices=v, quads=np.array(quads))


def test_cube_is_watertight_with_unit_volume():
    c = _cube()
    c.validate()
    assert pm.is_watertight(c)
    assert pm.signed_volume(c) == pytest.approx(1.0)
    assert pm.surface_area(c) == pytest.approx(6.0)
    assert c.triangle_count == 12 and c.triangles().shape == (12, 3) and c.n_faces == 6
    n = c.compute_normals()
    assert np.allclose(np.linalg.norm(n, axis=1), 1.0)
    assert np.einsum("ij,ij->i", n, c.vertices - 0.5).min() > 0
    assert pm.degenerate_face_count(c) == 0
    lo, hi = c.bounds()
    assert np.allclose(lo, 0) and np.allclose(hi, 1)


def test_edge_report_detects_holes_and_flips():
    c = _cube()
    holed = pm.MeshData(vertices=c.vertices, quads=c.quads[:-1])
    rep = pm.edge_report(holed)
    assert rep["boundary"] == 4 and not pm.is_watertight(holed)
    flipped = c.copy()
    flipped.quads[0] = flipped.quads[0][::-1]
    rep = pm.edge_report(flipped)
    assert rep["inconsistent"] == 4 and not pm.is_watertight(flipped)
    assert pm.signed_volume(pm.MeshData(vertices=c.vertices, quads=c.quads[:, ::-1])) == pytest.approx(-1.0)
    fin = pm.MeshData(vertices=np.vstack([c.vertices, [[0.5, 0.5, 2.0]]]), quads=c.quads,
                      tris=np.array([[4, 5, 8], [5, 4, 8], [4, 5, 8]]))
    assert pm.edge_report(fin)["nonmanifold"] >= 1
    bad = pm.MeshData(vertices=c.vertices, tris=np.array([[0, 0, 1]]))
    assert pm.edge_report(bad)["degenerate"] == 1
    assert not pm.is_watertight(pm.MeshData(vertices=np.zeros((0, 3))))


def test_transform_and_mirror_keep_orientation():
    c = _cube()
    m = np.eye(4)
    m[:3, :3] *= 2.0
    m[:3, 3] = (1, 2, 3)
    big = c.transformed(m)
    assert pm.signed_volume(big) == pytest.approx(8.0)
    assert np.allclose(big.bounds()[0], (1, 2, 3))
    mir = pm.mirror_mesh_x(c)
    assert pm.is_watertight(mir) and pm.signed_volume(mir) == pytest.approx(1.0)
    assert mir.vertices[:, 0].min() == pytest.approx(-1.0)


def test_merge_meshes_attributes_and_uvs():
    a = _cube()
    a.attrs["id"] = np.full(8, 3, dtype=np.int32)
    a.quad_uv = np.zeros((6, 4, 2))
    a.tri_uv = None
    b = _cube().transformed(np.array([[1, 0, 0, 5], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1.0]]))
    b.attrs["w"] = np.ones(8, dtype=np.float32)
    b.quad_uv = np.ones((6, 4, 2))
    merged = pm.merge_meshes([a, b], attr_defaults={"w": -1.0})
    assert merged.n_vertices == 16 and merged.n_quads == 12
    assert np.array_equal(merged.attrs["id"], [3] * 8 + [0] * 8)
    assert np.array_equal(merged.attrs["w"], [-1.0] * 8 + [1.0] * 8)
    assert merged.quad_uv.shape == (12, 4, 2) and merged.quad_uv[6:].min() == 1.0
    assert pm.signed_volume(merged) == pytest.approx(2.0)
    assert merged.quads[6:].min() == 8
    assert pm.merge_meshes([]).n_vertices == 0


def test_weld_vertices():
    v = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [1, 0, 0], [0, 1, 0], [1, 1, 0], [9, 9, 9]], float)
    f = np.array([[0, 1, 2], [3, 5, 4], [1, 3, 5]])
    nv, nf, idx = pm.weld_vertices(v, f, tol=1e-6)
    assert len(nv) == 4 and len(nf) == 2                 # duplicate verts merged, collapsed face dropped
    assert idx[1] == idx[3] and idx[2] == idx[4] and idx[6] == -1
    rep = pm.edge_report(pm.MeshData(vertices=nv, tris=nf))
    assert rep["boundary"] == 4 and rep["inconsistent"] == 0


def test_validate_and_triangle_uvs():
    c = _cube()
    c.attrs["x"] = np.zeros(3)
    with pytest.raises(ValueError, match="attribute"):
        c.validate()
    bad = pm.MeshData(vertices=np.zeros((3, 3)), tris=np.array([[0, 1, 5]]))
    with pytest.raises(ValueError, match="outside"):
        bad.validate()
    c = _cube()
    assert c.triangle_uvs() is None
    c.quad_uv = np.arange(48, dtype=float).reshape(6, 4, 2)
    uv = c.triangle_uvs()
    assert uv.shape == (12, 3, 2) and np.array_equal(uv[1], c.quad_uv[0][[0, 2, 3]])
