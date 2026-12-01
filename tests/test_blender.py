"""Blender-side tests (bl, meshing.quad_remesh, render).  Skipped without bpy."""
import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

from petforge import bl, locks, meshing, render, sdf      # noqa: E402
from petforge.mesh import is_watertight, signed_volume    # noqa: E402

SPINE = [(0.0, 0.0, 0.02), (0.0, 0.05, 0.07), (0.0, 0.12, 0.08)]


@pytest.fixture()
def scene():
    return bl.reset_scene()


def test_mesh_object_roundtrip(scene):
    mesh = locks.build_lock(locks.LockSpec("lock", SPINE, width=0.03), lock_id=5)
    obj = bl.mesh_object("lock", mesh, collection="fur", color=(0.2, 0.4, 0.9),
                         attrs={"weight": np.linspace(0, 1, mesh.n_vertices)})
    assert obj.users_collection[0].name == "fur" and tuple(obj.color)[:3] == pytest.approx((0.2, 0.4, 0.9))
    assert len(obj.data.polygons) == mesh.n_faces and len(obj.data.uv_layers) == 1
    back = bl.read_mesh(obj)
    assert np.allclose(back.vertices, mesh.vertices, atol=1e-6)
    assert np.array_equal(back.quads, mesh.quads) and np.array_equal(back.tris, mesh.tris)
    assert np.array_equal(back.attrs["lock_id"], mesh.attrs["lock_id"])
    assert np.allclose(back.attrs["s"], mesh.attrs["s"], atol=1e-6)
    assert np.allclose(back.attrs["weight"], np.linspace(0, 1, mesh.n_vertices), atol=1e-6)
    assert np.allclose(back.quad_uv, mesh.quad_uv, atol=1e-6) and np.allclose(back.tri_uv, mesh.tri_uv, atol=1e-6)
    assert is_watertight(back) and signed_volume(back) > 0
    lo, hi = bl.objects_bounds([obj])
    assert np.allclose(lo, mesh.vertices.min(axis=0), atol=1e-6)


def test_mesh_object_from_arrays_join_and_materials(scene, tmp_path):
    v = np.array([(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0), (0.5, 0.5, 1)], float)
    a = bl.mesh_object("a", v, [(0, 3, 2, 1), (0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)],
                       material=bl.flat_material("red", (1, 0, 0)))
    b = bl.mesh_object("b", v + (3, 0, 0), np.array([[0, 1, 4], [1, 2, 4]]), smooth=False)
    assert [len(p.vertices) for p in a.data.polygons] == [4, 3, 3, 3, 3]
    assert a.data.materials[0].name == "red"
    dup = bl.duplicate_object(b, "b2")
    assert dup.data is not b.data and len(dup.data.vertices) == 5
    joined = bl.join_objects([a, b, dup], name="joined")
    assert joined.name == "joined" and len(joined.data.polygons) == 9
    assert len(bl.mesh_objects()) == 1
    bl.assign_material(joined, bl.attribute_material("ramp", "s", vmin=0, vmax=1))
    assert joined.data.materials[0].name == "ramp" and len(joined.data.materials) == 1
    glow = bl.flat_material("glow", (0.2, 0.6, 1.0), alpha=0.4, emission=2.0)
    assert glow.node_tree.nodes is not None
    path = bl.save_blend(str(tmp_path / "sub" / "t.blend"))
    assert path.endswith("t.blend") and (tmp_path / "sub" / "t.blend").exists()
    bl.delete_objects([joined])
    assert len(bl.mesh_objects()) == 0
    with pytest.raises(ValueError):
        bl.mesh_object("bad", v, [(0, 1, 2, 3, 4)])


@pytest.mark.parametrize("kw", [dict(method="quadriflow", symmetric=True), dict(method="voxel"),
                                dict(method="auto")])
def test_quad_remesh(scene, kw):
    sc = sdf.Scene()
    sc.add("body", sdf.ellipsoid((0.06, 0.08, 0.05)).at((0, 0, 0.06)))
    sc.add("head", sdf.sphere(0.045).at((0, -0.07, 0.11)), blend=0.03)
    sc.add("leg", sdf.capsule((0.035, 0.0, 0.05), (0.04, 0.0, 0.012), 0.016), blend=0.015, mirror=True)
    hi = meshing.mesh_sdf(sc, cell=0.004)
    out = meshing.quad_remesh(hi, 800, field=sc, **kw)
    assert out.info["method"] in ("quadriflow", "voxel")
    if kw["method"] != "auto":
        assert out.info["method"] == kw["method"]
    assert 0.6 * 800 <= out.n_faces <= 1.5 * 800
    assert out.n_quads >= 0.9 * out.n_faces
    assert is_watertight(out) and out.info["watertight"] and signed_volume(out) > 0
    assert np.abs(sc(out.vertices)).max() < 1e-5
    assert np.einsum("ij,ij->i", out.normals, sc.normal(out.vertices)).min() > 0.999
    if kw.get("symmetric"):
        from scipy.spatial import cKDTree
        d, _ = cKDTree(out.vertices).query(out.vertices * (-1, 1, 1))
        assert d.max() < 1e-7 and out.info["symmetric"]
    assert len(bl.mesh_objects()) == 0           # temporary objects are cleaned up


def test_render_modes_and_orientation(scene, tmp_path):
    # a body with a nose toward -Y (front) and a knob on its left side (+X)
    sc = sdf.Scene()
    sc.add("body", sdf.sphere(0.1).at((0, 0, 0.1)))
    sc.add("nose", sdf.sphere(0.04).at((0, -0.13, 0.1)), blend=0.01)
    sc.add("knob", sdf.sphere(0.04).at((0.13, 0, 0.1)), blend=0.01)
    obj = bl.mesh_object("thing", meshing.mesh_sdf(sc, cell=0.006), material=bl.flat_material("m", (0.9, 0.2, 0.2)))
    other = bl.mesh_object("far", meshing.mesh_sdf(sdf.sphere(0.05).at((2, 0, 0.05)), cell=0.01))
    kw = dict(resolution=96, samples=4, denoise=False)

    def centroid_x(view):
        r = render.render_silhouette([obj], view, tmp_path / f"{view}_mask.png", resolution=96)
        m = render.load_mask(r["path"])
        assert m.any() and not m.all()
        return np.nonzero(m)[1].mean()

    # the frame is centred on the bounding box, so the heavy body sits on the
    # side opposite to the thin protrusion: centroid right of centre <=> nose left
    assert centroid_x("left") > 49.0       # nose (-Y) on image left in the left view
    assert centroid_x("right") < 47.0      # nose on image right
    assert centroid_x("front") < 47.0      # creature's left (+X) knob on image right in the front view
    assert centroid_x("back") > 49.0

    from PIL import Image
    for mode in ("clay", "wire", "flat", "material", "attr:missing"):
        r = render.render_view([obj], "hero_34", tmp_path / f"{mode.replace(':', '_')}.png", mode=mode, **kw)
        im = Image.open(r["path"])
        assert im.size == (96, 96) and im.mode == "RGB" and r["time"] > 0
        corner = np.asarray(im)[2, 2]
        assert np.abs(corner.astype(int) - np.array(render.BACKDROP)).max() <= 2    # backdrop colour
    mat = np.asarray(Image.open(tmp_path / "material.png")).astype(int)
    assert (mat[..., 0] - mat[..., 2]).max() > 60                      # own red material visible
    rgba = render.render_view([obj], "front", tmp_path / "t.png", transparent=True, **kw)
    assert Image.open(rgba["path"]).mode == "RGBA"
    # scene state is restored: materials, visibility, no helper objects left behind
    assert obj.data.materials[0].name == "m" and not other.hide_render
    assert sorted(o.name for o in bpy.context.scene.objects) == ["far", "thing"]
    with pytest.raises(ValueError, match="unknown render mode"):
        render.render_view([obj], "front", tmp_path / "x.png", mode="xray", **kw)

    shots = render.render_views([obj], ["front", "left", "top"], tmp_path / "views", prefix="t",
                                masks=True, **kw)
    assert set(shots) == {"front", "left", "top"}
    assert (tmp_path / "views" / "t_left_clay.png").exists() and (tmp_path / "views" / "t_left_mask.png").exists()
    # same scale in all orthographic views: the 0.2 m sphere body has the same pixel height
    heights = []
    for v in ("front", "left"):
        m = render.load_mask(tmp_path / "views" / f"t_{v}_mask.png")
        x0, y0, x1, y1 = render.mask_bbox(m)
        heights.append(y1 - y0)
    assert abs(heights[0] - heights[1]) <= 1
