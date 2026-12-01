"""Unit tests for petforge.sdf and the numpy part of petforge.meshing."""
import math

import numpy as np
import pytest

from petforge import meshing, sdf
from petforge.mesh import is_watertight, signed_volume

RNG = np.random.default_rng(42)
PTS = RNG.uniform(-0.3, 0.3, size=(4000, 3))


def test_sphere_exact():
    s = sdf.sphere(0.1, center=(0.02, 0, 0))
    assert np.allclose(s(PTS), np.linalg.norm(PTS - (0.02, 0, 0), axis=1) - 0.1)
    assert s([0.02, 0, 0])[0] == pytest.approx(-0.1)
    lo, hi = s.bounds()
    assert np.allclose(lo, (-0.08, -0.1, -0.1)) and np.allclose(hi, (0.12, 0.1, 0.1))


def test_capsule_and_round_cone_match_brute_force():
    a, b = np.array([0.0, -0.1, 0.0]), np.array([0.05, 0.1, 0.08])
    t = np.linspace(0, 1, 2001)[:, None]
    axis = a + (b - a) * t
    cap = sdf.capsule(a, b, 0.04)
    brute = np.linalg.norm(PTS[:500, None, :] - axis[None], axis=2).min(axis=1) - 0.04
    assert np.allclose(cap(PTS[:500]), brute, atol=1e-5)
    r = 0.06 + (0.02 - 0.06) * t[:, 0]
    cone = sdf.round_cone(a, b, 0.06, 0.02)
    brute = (np.linalg.norm(PTS[:500, None, :] - axis[None], axis=2) - r[None]).min(axis=1)
    got = cone(PTS[:500])
    outside = brute > 0
    # the round cone is the convex hull of the sphere family: equal outside
    assert np.allclose(got[outside], brute[outside], atol=2e-4)
    assert np.all(got[~outside] <= 1e-9)
    # equal radii degenerate to a capsule, swallowed spheres to the big sphere
    assert np.allclose(sdf.round_cone(a, b, 0.04, 0.04)(PTS), cap(PTS), atol=1e-9)
    big = sdf.round_cone((0, 0, 0), (0, 0, 0.01), 0.1, 0.02)
    assert np.allclose(big(PTS), sdf.sphere(0.1)(PTS), atol=1e-9)


def test_rounded_box_and_torus():
    box = sdf.rounded_box((0.1, 0.05, 0.02), radius=0.01)
    assert box([0.2, 0, 0])[0] == pytest.approx(0.1)
    assert box([0, 0, 0])[0] == pytest.approx(-0.02)
    corner = np.array([0.1 + 0.03, 0.05 + 0.04, 0.02])
    assert box(corner)[0] == pytest.approx(math.hypot(0.04, 0.05, 0.01) - 0.01)
    tor = sdf.torus(0.1, 0.02, axis="z")
    assert tor([0.1, 0, 0])[0] == pytest.approx(-0.02)
    assert tor([0, 0, 0])[0] == pytest.approx(0.08)
    assert tor([0.1, 0, 0.05])[0] == pytest.approx(0.03)
    assert sdf.torus(0.1, 0.02, axis="x")([0, 0.1, 0])[0] == pytest.approx(-0.02)
    with pytest.raises(ValueError):
        sdf.rounded_box((0.1, 0.05, 0.02), radius=0.05)


def test_ellipsoid_zero_set_and_axes():
    radii = np.array([0.1, 0.06, 0.04])
    e = sdf.ellipsoid(radii)
    d = RNG.normal(size=(500, 3))
    surf = d / np.linalg.norm(d, axis=1, keepdims=True) * radii
    assert np.abs(e(surf)).max() < 1e-12
    assert e([0.15, 0, 0])[0] == pytest.approx(0.05)
    assert e([0, 0, 0.01])[0] == pytest.approx(-0.03)
    assert e([0, 0, 0])[0] < 0
    assert np.all(e(surf * 1.2) > 0) and np.all(e(surf * 0.8) < 0)


def test_spline_tube():
    tube = sdf.spline_tube([(0, 0, 0), (0, 0.1, 0), (0, 0.2, 0)], [0.03, 0.02, 0.01], samples=32)
    assert tube([0, 0.0, 0.05])[0] == pytest.approx(0.02, abs=1e-6)
    assert tube([0, 0.1, 0.05])[0] == pytest.approx(0.03, abs=1e-6)
    assert tube([0, 0.2, 0.05])[0] == pytest.approx(0.04, abs=1e-6)
    assert tube([0, 0.05, 0])[0] < 0
    lo, hi = tube.bounds()
    assert lo[1] == pytest.approx(-0.03) and hi[1] == pytest.approx(0.21)
    const = sdf.spline_tube([(0, 0, 0), (0, 0.1, 0)], 0.02)
    assert np.allclose(const(PTS), sdf.capsule((0, 0, 0), (0, 0.1, 0), 0.02)(PTS), atol=1e-9)


def test_transforms():
    base = sdf.rounded_box((0.1, 0.05, 0.02), 0.005)
    moved = base.at((0.1, 0.2, 0.3))
    assert np.allclose(moved(PTS + (0.1, 0.2, 0.3)), base(PTS))
    rot = base.rotated((0, 0, 90))
    # rotating the shape by +90 deg about Z == querying at points rotated by -90 deg
    q = np.stack([PTS[:, 1], -PTS[:, 0], PTS[:, 2]], axis=1)
    assert np.allclose(rot(PTS), base(q), atol=1e-12)
    axis_rot = base.rotated(axis=(0, 0, 1), angle_deg=90)
    assert np.allclose(axis_rot(PTS), rot(PTS), atol=1e-12)
    big = base.scaled(2.0)
    assert np.allclose(big(PTS), 2.0 * base(PTS / 2.0))
    chained = base.transformed(position=(0.1, 0, 0), euler_deg=(0, 0, 90), scale=2.0)
    assert np.allclose(chained(PTS), base.scaled(2.0).rotated((0, 0, 90)).at((0.1, 0, 0))(PTS))
    lo, hi = rot.bounds()
    assert np.allclose(hi, (0.05, 0.1, 0.02)) and np.allclose(lo, (-0.05, -0.1, -0.02))
    mir = sdf.sphere(0.05).at((0.1, 0, 0)).mirrored_x()
    assert mir([-0.1, 0, 0])[0] == pytest.approx(-0.05)
    sym = sdf.sphere(0.05).at((0.1, 0, 0)).symmetric_x()
    assert sym([-0.1, 0, 0])[0] == pytest.approx(-0.05) and sym([0.1, 0, 0])[0] == pytest.approx(-0.05)
    assert sdf.sphere(0.05).offset(0.01)([0, 0, 0])[0] == pytest.approx(-0.06)
    with pytest.raises(ValueError):
        base.scaled(-1.0)


def test_non_uniform_scale_keeps_zero_set_and_is_reasonable():
    stretched = sdf.sphere(1.0).scaled((0.1, 0.06, 0.04))
    exact = sdf.ellipsoid((0.1, 0.06, 0.04))
    assert np.abs(stretched(PTS) - exact(PTS)).max() < 1e-6
    box = sdf.rounded_box((1, 1, 1), 0.2).scaled((0.1, 0.05, 0.02))
    assert box([0.1, 0, 0])[0] == pytest.approx(0.0, abs=1e-9)
    assert box([0.15, 0, 0])[0] == pytest.approx(0.05, abs=1e-6)      # along the stretched axis
    assert box([0, 0, 0.03])[0] == pytest.approx(0.01, abs=1e-6)


def test_smooth_union_properties():
    a = RNG.uniform(-0.1, 0.1, 5000)
    b = RNG.uniform(-0.1, 0.1, 5000)
    k = 0.03
    u = sdf.smooth_union(a, b, k)
    assert np.all(u <= np.minimum(a, b) + 1e-15)
    assert np.all(u >= np.minimum(a, b) - k / 4 - 1e-15)
    far = np.abs(a - b) >= k
    assert np.allclose(u[far], np.minimum(a, b)[far])
    assert np.allclose(u, sdf.smooth_union(b, a, k), atol=1e-15)          # commutative
    assert np.allclose(sdf.smooth_union(a, b, 0.0), np.minimum(a, b))
    # deepest fillet exactly k/4 where both distances are equal
    assert sdf.smooth_union(np.array([0.01]), np.array([0.01]), k)[0] == pytest.approx(0.01 - k / 4)
    d, h = sdf.smin_mix(a, b, k)
    assert np.all((h >= 0) & (h <= 1)) and np.all(h[b - a >= k] == 0) and np.all(h[a - b >= k] == 1)


def test_smooth_union_is_c1_continuous():
    k = 0.02
    x = np.linspace(-0.05, 0.05, 20001)
    f = sdf.smooth_union(x, -x, k)          # two planes meeting at x = 0
    g = np.gradient(f, x)
    assert np.abs(np.diff(f)).max() < 1e-5                       # value continuous
    assert np.abs(np.diff(g)).max() < 2 * (x[1] - x[0]) / k * 2 + 1e-9   # slope continuous
    assert g[0] == pytest.approx(1.0, abs=1e-6) and g[-1] == pytest.approx(-1.0, abs=1e-6)
    assert abs(g[len(g) // 2]) < 1e-3


def test_smooth_subtraction_and_intersection():
    a = RNG.uniform(-0.1, 0.1, 2000)
    b = RNG.uniform(-0.1, 0.1, 2000)
    k = 0.02
    sub = sdf.smooth_subtraction(a, b, k)
    assert np.all(sub >= np.maximum(a, -b) - 1e-15) and np.all(sub <= np.maximum(a, -b) + k / 4 + 1e-15)
    inter = sdf.smooth_intersection(a, b, k)
    assert np.all(inter >= np.maximum(a, b) - 1e-15)
    node = sdf.subtract(sdf.sphere(0.1), sdf.sphere(0.05).at((0.1, 0, 0)), k=0.0)
    assert node([0.08, 0, 0])[0] > 0 and node([0, 0, 0])[0] < 0
    both = sdf.intersect(sdf.sphere(0.1), sdf.sphere(0.1).at((0.1, 0, 0)))
    assert both([0.05, 0, 0])[0] < 0 and both([-0.05, 0, 0])[0] > 0
    merged = sdf.blend(sdf.sphere(0.05), sdf.sphere(0.05).at((0.08, 0, 0)), k=0.03)
    assert merged([0.04, 0, 0.045])[0] < min(sdf.sphere(0.05)([0.04, 0, 0.045])[0], 0.02)


def _scene() -> sdf.Scene:
    sc = sdf.Scene()
    sc.add("torso", sdf.ellipsoid((0.06, 0.07, 0.055)).at((0, 0.01, 0.07)))
    sc.add("head", sdf.sphere(0.06).at((0, -0.04, 0.16)), blend=0.03)
    sc.add("leg", sdf.round_cone((0.035, -0.03, 0.05), (0.035, -0.04, 0.012), 0.022, 0.016),
           blend=0.02, mirror=True)
    sc.add("tail", sdf.spline_tube([(0, 0.06, 0.06), (0, 0.12, 0.1), (0, 0.13, 0.18)], [0.03, 0.035, 0.02]),
           blend=0.02)
    sc.add("eye", sdf.sphere(0.012).at((0.025, -0.095, 0.165)), op="subtract", blend=0.004, mirror=True)
    return sc


def test_scene_parts_weights_and_names():
    sc = _scene()
    assert sc.part_names == ["torso", "head", "leg.L", "leg.R", "tail", "eye.L", "eye.R"]
    assert sc.part_index("leg.R") == 3
    p = RNG.uniform(-0.15, 0.25, size=(5000, 3))
    d, w = sc.evaluate(p, weights=True)
    assert w.shape == (5000, 7) and w.dtype == np.float32
    assert np.allclose(w.sum(axis=1), 1.0, atol=1e-5) and w.min() >= 0.0
    assert np.allclose(d, sc(p)) and np.allclose(d, sc.evaluate(p, chunk=777))
    # ownership far away from any blend
    names = sc.part_names
    def owner(pt):
        return names[int(sc.dominant_part(np.array([pt]))[0])]
    assert owner((0, -0.04, 0.215)) == "head"
    assert owner((0.035, -0.04, 0.0)) == "leg.L" and owner((-0.035, -0.04, 0.0)) == "leg.R"
    assert owner((0, 0.13, 0.2)) == "tail"
    assert owner((0.025, -0.092, 0.165)) == "eye.L"
    # inside the head/torso fillet both parts contribute
    surf = sc.project(p[np.abs(d) < 0.01])
    ws = sc.weights(surf)
    assert np.any((ws[:, 0] > 0.25) & (ws[:, 1] > 0.25))
    assert np.all(ws.max(axis=1) >= 0.25)
    with pytest.raises(KeyError):
        sc.part_index("nose")


def test_scene_symmetry_is_exact():
    sc = _scene()
    p = RNG.uniform(-0.15, 0.25, size=(5000, 3))
    m = p * (-1, 1, 1)
    assert np.abs(sc(p) - sc(m)).max() <= 1e-15
    wl, wr = sc.weights(p), sc.weights(m)
    assert np.allclose(wl[:, 2], wr[:, 3], atol=1e-6) and np.allclose(wl[:, 5], wr[:, 6], atol=1e-6)
    assert sc.is_symmetric()
    lop = _scene().add("bump", sdf.sphere(0.03).at((0.08, 0, 0.1)))
    assert not lop.is_symmetric()


def test_scene_validation():
    sc = sdf.Scene()
    with pytest.raises(ValueError, match="first part"):
        sc.add("hole", sdf.sphere(0.1), op="subtract")
    with pytest.raises(ValueError, match="no parts"):
        sc(PTS)
    sc.add("a", sdf.sphere(0.1))
    with pytest.raises(ValueError, match="duplicate"):
        sc.add("a", sdf.sphere(0.1))
    with pytest.raises(ValueError, match="unknown op"):
        sc.add("b", sdf.sphere(0.1), op="xor")
    with pytest.raises(TypeError):
        sc.add("c", lambda p: p[:, 0])


def test_gradient_normal_projection_and_bounds():
    sc = _scene()
    p = RNG.uniform(-0.15, 0.25, size=(20000, 3))
    d = sc(p)
    near = p[np.abs(d) < 0.01]
    proj = sc.project(near, iterations=6)
    assert np.abs(sc(proj)).max() < 1e-5
    assert np.linalg.norm(proj - near, axis=1).max() < 0.04
    n = sc.normal(proj)
    assert np.allclose(np.linalg.norm(n, axis=1), 1.0)
    # stepping along the normal increases the distance
    assert np.all(sc(proj + 1e-3 * n) > 0)
    lo, hi = sc.bounds()
    assert np.all(proj >= lo - 1e-9) and np.all(proj <= hi + 1e-9)
    g = sdf.sphere(0.1).gradient(np.array([[0.2, 0, 0], [0, 0, -0.3]]))
    assert np.allclose(g, [[1, 0, 0], [0, 0, -1]], atol=1e-6)


def test_mesh_sdf_sphere():
    r = 0.1
    mesh = meshing.mesh_sdf(sdf.sphere(r).at((0, 0, r)), cell=0.01)
    assert mesh.n_quads == 0 and mesh.n_tris > 500
    assert is_watertight(mesh) and mesh.info["watertight"]
    assert signed_volume(mesh) == pytest.approx(4 / 3 * math.pi * r ** 3, rel=0.02)
    radial = mesh.vertices - (0, 0, r)
    assert np.abs(np.linalg.norm(radial, axis=1) - r).max() < 1e-6
    unit = radial / np.linalg.norm(radial, axis=1, keepdims=True)
    assert np.einsum("ij,ij->i", unit, mesh.normals).min() > 0.999
    for key in ("grid_shape", "nodes", "nodes_evaluated", "time_total", "time_sample", "symmetric"):
        assert key in mesh.info


def test_mesh_sdf_symmetric_grid_and_vertices():
    sc = _scene()
    mesh = meshing.mesh_sdf(sc, cell=0.006)
    assert mesh.info["symmetric"] and is_watertight(mesh)
    nx = mesh.info["grid_shape"][0]
    assert nx % 2 == 1 and mesh.info["grid_origin"][0] == pytest.approx(-(nx - 1) / 2 * 0.006)
    from scipy.spatial import cKDTree
    dist, _ = cKDTree(mesh.vertices).query(mesh.vertices * (-1, 1, 1))
    assert dist.max() < 1e-7                                   # mirrored vertex set
    assert np.abs(sc(mesh.vertices)).max() < 1e-6              # projected onto the surface
    assert mesh.info["nodes_evaluated"] < mesh.info["nodes"]


def test_mesh_sdf_narrow_band_equals_full_grid():
    sc = _scene().add("bump", sdf.sphere(0.03).at((0.08, 0, 0.1)), blend=0.01)   # asymmetric
    a = meshing.mesh_sdf(sc, cell=0.006, narrow_band=True, project=False)
    b = meshing.mesh_sdf(sc, cell=0.006, narrow_band=False, project=False)
    assert not a.info["symmetric"]
    assert a.n_vertices == b.n_vertices and a.n_tris == b.n_tris
    assert np.allclose(a.vertices, b.vertices, atol=1e-9)
    assert is_watertight(a)


def test_fit_grid_and_errors():
    origin, shape = meshing.fit_grid((-0.05, -0.1, 0.0), (0.07, 0.1, 0.2), 0.01, symmetric=True, block=4)
    assert shape[0] % 2 == 1 and origin[0] == pytest.approx(-(shape[0] - 1) / 2 * 0.01)
    assert all((n - 1) % 4 == 0 for n in shape)
    assert origin[0] <= -0.07 and origin[0] + (shape[0] - 1) * 0.01 >= 0.07
    with pytest.raises(ValueError, match="zero crossing"):
        meshing.mesh_sdf(lambda p: np.ones(len(p)), cell=0.01, bounds=((0, 0, 0), (0.1, 0.1, 0.1)))
    with pytest.raises(ValueError, match="bounds"):
        meshing.mesh_sdf(lambda p: np.ones(len(p)), cell=0.01)


def test_reproject_and_part_weights():
    sc = _scene()
    mesh = meshing.mesh_sdf(sc, cell=0.008, project=False)
    assert np.abs(sc(mesh.vertices)).max() > 1e-5
    meshing.reproject(mesh, sc, relax=1)
    assert np.abs(sc(mesh.vertices)).max() < 1e-6 and is_watertight(mesh)
    w = meshing.mesh_part_weights(mesh, sc)
    assert w.shape == (mesh.n_vertices, 7) and np.allclose(w.sum(axis=1), 1.0, atol=1e-5)


def test_raycast_from_outside_and_inside():
    sc = _scene()
    # from the front toward the head centre
    pts, hit = sc.raycast((0, -1.0, 0.16), (0, 1, 0))
    assert hit.all() and pts[0, 1] == pytest.approx(-0.10, abs=1e-4) and abs(sc(pts)[0]) < 1e-5
    # from inside the torso outward in several directions: lands on the skin
    dirs = np.array([(1, 0, 0), (-1, 0, 0), (0, 0, -1), (0.5, 0.2, -0.4)], float)
    pts, hit = sc.raycast((0, 0.01, 0.07), dirs)
    assert hit.all() and np.abs(sc(pts)).max() < 1e-5
    assert pts[0, 0] == pytest.approx(-pts[1, 0], abs=1e-6)
    # a ray that misses
    pts, hit = sc.raycast((1, 1, 1), (0, 0, 1), max_distance=2.0)
    assert not hit.any()
