"""Unit tests for petforge.locks (numpy only)."""
import math

import numpy as np
import pytest

from petforge import curves as cv
from petforge import locks
from petforge.mesh import (degenerate_face_count, edge_report, face_areas, is_watertight,
                           signed_volume)

SPINE = [(0.0, 0.0, 0.02), (0.0, 0.05, 0.07), (0.0, 0.12, 0.08)]


def _specs() -> dict[str, locks.LockSpec]:
    arc = cv.arc((0, 0, 0.1), 0.02, 0, 300, normal=(1, 0, 0), n=64)
    return {
        "leaf": locks.LockSpec("leaf", SPINE, width=0.03),
        "feather_ridge": locks.LockSpec("feather", SPINE, width=0.04, width_profile="feather", ridge=0.8,
                                        belly=0.0, ring=12),
        "tuft": locks.LockSpec("tuft", SPINE, width=0.03, width_profile="tuft", ring=6),
        "curl_flat": locks.LockSpec("curl_flat", SPINE, width=0.05, up=(1, 0, 0), width_profile="plume",
                                    curl=locks.Curl()),
        "curl_flat_lift": locks.LockSpec("curl_lift", SPINE, width=0.05, up=(1, 0, 0), width_profile="plume",
                                         curl=locks.Curl(turns=2.5, direction=-1, lift=0.01, fill=1.2)),
        "curl_roll": locks.LockSpec("curl_roll", SPINE, width=0.05, width_profile="plume",
                                    curl=locks.Curl(turns=1.5, mode="roll")),
        "curl_arch": locks.LockSpec("curl_arch", SPINE, width=0.05, up=(1, 0, 0), width_profile="plume",
                                    curl=locks.Curl(kind="archimedean", plane_normal=(1, 0.2, 0))),
        "ribbon": locks.LockSpec("ribbon", [(0, 0, 0), (0.05, 0.05, 0.05), (0, 0.12, 0.06)], width=0.03,
                                 ribbon=True, width_profile="blade", twist=2.0),
        "constant_caps": locks.LockSpec("const", [(0, 0, 0), (0, 0.1, 0)], width=0.03, width_profile="constant"),
        "keyframes": locks.LockSpec("keys", SPINE, width=0.04,
                                    width_profile=[(0, 0.2), (0.3, 1.0), (0.8, 0.6), (1.0, 0.0)],
                                    thickness_profile="constant", thickness=0.006,
                                    twist=[(0, 0.0), (0.5, 0.4), (1, -0.3)]),
        "tight_bend": locks.LockSpec("tight", arc, spine_kind="polyline", width=0.05, up=(1, 0, 0),
                                     width_profile="constant"),
        "segments": locks.LockSpec("seg", SPINE, width=0.03, segments=20, ring=16),
        "bezier": locks.LockSpec("bez", [(0, 0, 0), (0, 0.03, 0.05), (0, 0.08, 0.06), (0, 0.1, 0.02)],
                                 spine_kind="bezier", width=0.03, up_mode="ends", up=(0, 0, 1), up_end=(1, 0, 0)),
    }


SPECS = _specs()
CASES = [(name, lod) for name in SPECS for lod in range(locks.LOD_COUNT)]


@pytest.mark.parametrize("name,lod", CASES)
def test_lock_is_watertight_and_outward(name, lod):
    mesh = locks.build_lock(SPECS[name], lod=lod)
    mesh.validate()
    rep = edge_report(mesh)
    assert rep["boundary"] == 0 and rep["nonmanifold"] == 0, rep
    assert rep["inconsistent"] == 0 and rep["degenerate"] == 0, rep
    assert is_watertight(mesh)
    vol = signed_volume(mesh)
    assert vol > 0.0
    # vertex normals point outward: inflating along them grows the volume
    grown = mesh.copy()
    grown.vertices = mesh.vertices + 1e-4 * mesh.normals
    assert signed_volume(grown) > vol
    assert np.allclose(np.linalg.norm(mesh.normals, axis=1), 1.0, atol=1e-9)
    assert degenerate_face_count(mesh, area_eps=1e-13) == 0
    assert np.all(np.isfinite(mesh.vertices))


@pytest.mark.parametrize("name,lod", CASES)
def test_lock_attributes_and_uvs(name, lod):
    spec = SPECS[name]
    mesh = locks.build_lock(spec, lod=lod, lock_id=7)
    a = mesh.attrs
    assert set(a) == {"lock_id", "s", "t", "side"}
    assert a["lock_id"].dtype == np.int32 and np.all(a["lock_id"] == 7)
    assert a["s"].min() == 0.0 and a["s"].max() == 1.0
    assert a["t"].min() >= 0.0 and a["t"].max() < 1.0
    assert a["side"].min() >= -1.0 and a["side"].max() <= 1.0
    assert a["side"].max() == pytest.approx(1.0) and a["side"].min() == pytest.approx(-1.0)
    # s grows from the root apex (vertex 0) to the tip apex (last vertex)
    assert a["s"][0] == 0.0 and a["s"][-1] == 1.0
    # per-corner UVs: inside the unit square, u = t (seam handled), v = s
    for uv in (mesh.quad_uv, mesh.tri_uv):
        assert uv.min() >= 0.0 and uv.max() <= 1.0
    assert mesh.quad_uv.shape == (mesh.n_quads, 4, 2) and mesh.tri_uv.shape == (mesh.n_tris, 3, 2)
    if mesh.n_quads:
        du = mesh.quad_uv[:, 2, 0] - mesh.quad_uv[:, 0, 0]
        dv = mesh.quad_uv[:, 1, 1] - mesh.quad_uv[:, 0, 1]
        assert du.min() > 0.0 and du.max() <= 0.5 + 1e-9     # never wraps across the seam
        assert dv.min() > 0.0
        corner_s = a["s"][mesh.quads]
        assert np.allclose(mesh.quad_uv[..., 1], corner_s, atol=1e-6)
        corner_t = a["t"][mesh.quads]
        u = mesh.quad_uv[..., 0]
        assert np.all(np.isclose(u, corner_t, atol=1e-6) | np.isclose(u, 1.0))
    assert mesh.rect_size[0] > 0 and mesh.rect_size[1] == pytest.approx(mesh.length)
    assert mesh.stations[0] == 0.0 and mesh.stations[-1] == 1.0 and np.all(np.diff(mesh.stations) > 0)
    assert mesh.spine.shape == (len(mesh.stations), 3)
    assert mesh.lod == lod and mesh.name == spec.name


@pytest.mark.parametrize("name", list(SPECS))
def test_lod_triangle_counts_decrease(name):
    spec = SPECS[name]
    counts = [locks.build_lock(spec, lod).triangle_count for lod in range(locks.LOD_COUNT)]
    predicted = [locks.lock_triangle_count(spec, lod) for lod in range(locks.LOD_COUNT)]
    assert counts == predicted
    assert counts[0] > counts[1] > counts[2] >= counts[3]
    assert counts[3] <= 0.3 * counts[0]
    assert locks.total_triangle_count([spec], 0) == counts[0]
    spans, ring = locks.lock_resolution(spec, 0)
    assert ring == (4 if spec.ribbon else spec.ring)
    if spec.segments is not None:
        assert spans == spec.segments


@pytest.mark.parametrize("name", ["leaf", "curl_flat", "curl_roll", "ribbon", "tight_bend"])
def test_lods_keep_the_silhouette(name):
    spec = SPECS[name]
    ref = locks.build_lock(spec, 0)
    lo0, hi0 = ref.bounds()
    diag = np.linalg.norm(hi0 - lo0)
    for lod, tol in ((1, 0.04), (2, 0.10), (3, 0.16)):
        lo, hi = locks.build_lock(spec, lod).bounds()
        assert np.abs(lo - lo0).max() < tol * diag and np.abs(hi - hi0).max() < tol * diag


def test_build_is_deterministic():
    spec = SPECS["curl_flat_lift"]
    a, b = locks.build_lock(spec, 1), locks.build_lock(spec, 1)
    assert np.array_equal(a.vertices, b.vertices) and np.array_equal(a.quads, b.quads)
    assert np.array_equal(a.tris, b.tris) and np.array_equal(a.quad_uv, b.quad_uv)


def test_width_and_thickness_are_respected():
    spec = locks.LockSpec("w", [(0, 0, 0), (0, 0.2, 0)], width=0.04, thickness=0.01, belly=0.5,
                          width_profile="constant", up=(0, 0, 1), segments=8)
    m = locks.build_lock(spec)
    assert m.vertices[:, 0].max() == pytest.approx(0.02, abs=1e-9)
    assert m.vertices[:, 0].min() == pytest.approx(-0.02, abs=1e-9)
    assert m.vertices[:, 2].max() == pytest.approx(0.005, abs=1e-9)
    assert m.vertices[:, 2].min() == pytest.approx(-0.005, abs=1e-9)
    assert m.length == pytest.approx(0.2)
    assert spec.full_thickness == 0.01
    assert locks.LockSpec("d", SPINE, width=0.04).full_thickness == pytest.approx(0.012)
    assert locks.LockSpec("r", SPINE, width=0.04, ribbon=True).full_thickness == pytest.approx(0.002)


def test_top_face_follows_up_hint_and_side_attribute():
    spec = locks.LockSpec("up", [(0, 0, 0), (0, 0.1, 0)], width=0.04, up=(1, 0, 0), width_profile="constant")
    m = locks.build_lock(spec)
    top = m.attrs["side"] > 0.99
    bottom = m.attrs["side"] < -0.99
    assert m.vertices[top, 0].min() > 0 and m.vertices[bottom, 0].max() < 0
    assert np.allclose(m.spine_normals, (1, 0, 0), atol=1e-9)
    inner = top & (m.attrs["s"] > 0.01) & (m.attrs["s"] < 0.99)     # end rings blend into the caps
    assert m.normals[inner, 0].min() > 0.99
    # t = 0.25 is the +B edge (B = T x N = (0,1,0) x (1,0,0) = -Z)
    edge = np.isclose(m.attrs["t"], 0.25) & (m.attrs["s"] > 0) & (m.attrs["s"] < 1)
    assert m.vertices[edge, 2].max() < -0.019


def test_ribbon_is_thin_closed_diamond():
    spec = SPECS["ribbon"]
    for lod in range(4):
        assert locks.lock_resolution(spec, lod)[1] == 4
    m = locks.build_lock(spec)
    assert is_watertight(m)
    half = m.half_width.max()
    assert half == pytest.approx(0.015, rel=0.05)
    # thickness is 5 % of the width
    assert signed_volume(m) < 0.5 * m.length * (2 * half) * (0.05 * 2 * half)


def test_end_modes():
    blade = locks.build_lock(locks.LockSpec("b", SPINE, width=0.03, width_profile="blade"))
    const = locks.build_lock(SPECS["constant_caps"])
    spans, ring = locks.lock_resolution(SPECS["constant_caps"], 0)
    # caps keep a ring at both ends, points collapse them
    assert const.n_vertices == (spans + 1) * ring + 2
    bs, br = locks.lock_resolution(locks.LockSpec("b", SPINE, width=0.03, width_profile="blade"), 0)
    assert blade.n_vertices == (bs - 1) * br + 2
    forced = locks.build_lock(locks.LockSpec("f", SPINE, width=0.03, tip="cap", root="point"))
    assert is_watertight(forced) and signed_volume(forced) > 0


def test_flat_curl_stays_in_plane_and_direction_flips_side():
    base = dict(spine=[(0, 0, 0), (0, 0.1, 0)], width=0.04, up=(0, 0, 1), width_profile="plume")
    left = locks.build_lock(locks.LockSpec("a", curl=locks.Curl(direction=1), **base))
    right = locks.build_lock(locks.LockSpec("b", curl=locks.Curl(direction=-1), **base))
    assert np.abs(left.spine[:, 2]).max() < 1e-9          # spiral lies in the flat face plane
    assert left.spine[:, 0].max() > 0.03 and left.spine[:, 0].min() > -1e-6    # curls toward +B = +X
    assert np.allclose(right.spine * (-1, 1, 1), left.spine, atol=1e-9)
    lifted = locks.build_lock(locks.LockSpec("c", curl=locks.Curl(lift=0.01), **base))
    assert lifted.spine[-1, 2] == pytest.approx(0.01, abs=1e-6)    # centre pops toward the top face


def test_roll_curl_rolls_toward_top_face():
    base = dict(spine=[(0, 0, 0), (0, 0.1, 0)], width=0.04, up=(0, 0, 1), width_profile="plume")
    up = locks.build_lock(locks.LockSpec("a", curl=locks.Curl(mode="roll", direction=1), **base))
    down = locks.build_lock(locks.LockSpec("b", curl=locks.Curl(mode="roll", direction=-1), **base))
    assert np.abs(up.spine[:, 0]).max() < 1e-9
    assert up.spine[:, 2].max() > 0.01 and up.spine[:, 2].min() > -1e-6
    assert down.spine[:, 2].min() < -0.01


def test_curl_turns_do_not_overlap_when_fill_below_one():
    spec = locks.LockSpec("c", SPINE, width=0.05, up=(1, 0, 0), width_profile="plume",
                          curl=locks.Curl(turns=2.0, fill=0.9))
    path = locks._lock_path(spec)
    arm_pts = path.points[path.curl_start:]
    hw = path.half_width[path.curl_start:]
    centre_r = np.linalg.norm(arm_pts - arm_pts.mean(axis=0), axis=1)   # only used for sanity
    assert centre_r.max() > 0
    per_turn = 48
    r = np.linalg.norm(arm_pts[:, 1:] - _spiral_centre(arm_pts)[1:], axis=1)
    inner_edge = r[:-per_turn] - hw[:-per_turn]
    outer_edge_next = r[per_turn:] + hw[per_turn:]
    # after the quarter-turn ease-in the next turn stays inside the previous one
    assert np.all(inner_edge[12:] >= outer_edge_next[12:] - 1e-9)


def _spiral_centre(pts: np.ndarray) -> np.ndarray:
    """Centre of a planar log spiral from its last points (they converge on it)."""
    # fit: the spiral shrinks by a constant factor per turn around the centre
    a, b = pts[0], pts[48]
    k = np.linalg.norm(pts[96] - pts[48]) / np.linalg.norm(pts[48] - pts[0])
    return (b - k * a) / (1.0 - k)


def test_fold_protection_on_tight_bend():
    spec = SPECS["tight_bend"]            # bend radius 0.02 < half width 0.025
    m = locks.build_lock(spec)
    assert m.half_width.max() <= 0.85 * 0.02 * 1.03
    areas = face_areas(m.vertices, m.triangles())
    assert areas.min() > 1e-12
    wide = locks.build_lock(spec.replace(spine=cv.arc((0, 0, 0.1), 0.2, 0, 90, normal=(1, 0, 0), n=64)))
    assert wide.half_width.max() == pytest.approx(0.025)


def test_profiles():
    f = locks.leaf_profile(root=0.2, peak=0.4)
    assert f(np.array([0.4]))[0] == pytest.approx(1.0)
    assert f(np.array([0.0]))[0] == pytest.approx(0.2) and f(np.array([1.0]))[0] == pytest.approx(0.0)
    for name, prof in locks.PROFILES.items():
        v = prof(np.linspace(0, 1, 101))
        assert v.shape == (101,) and v.min() >= 0.0 and v.max() == pytest.approx(1.0, abs=1e-3), name
    keys = locks.resolve_profile([(0, 0.1), (0.5, 1.0), (1.0, 0.3)])
    assert np.allclose(keys(np.array([0.0, 0.5, 1.0])), [0.1, 1.0, 0.3])
    assert np.all(keys(np.linspace(0, 1, 50)) <= 1.0 + 1e-12)        # monotone: no overshoot
    assert np.allclose(locks.resolve_profile(0.5)(np.zeros(3)), 0.5)
    with pytest.raises(ValueError):
        locks.resolve_profile("nope")
    assert locks.ring_layout(8) == (5, 1) and locks.ring_layout(4) == (1, 1)
    assert locks.ring_layout(12, ring_bottom=5) == (5, 5)
    with pytest.raises(ValueError):
        locks.ring_layout(5)


def test_spec_validation_messages():
    with pytest.raises(ValueError, match="at least 2 points"):
        locks.LockSpec("x", [(0, 0, 0)])
    with pytest.raises(ValueError, match="zero length"):
        locks.LockSpec("x", [(0, 0, 0), (0, 0, 0)])
    with pytest.raises(ValueError, match="width"):
        locks.LockSpec("x", SPINE, width=0.0)
    with pytest.raises(ValueError, match="ring"):
        locks.LockSpec("x", SPINE, ring=7)
    with pytest.raises(ValueError, match="curl mode"):
        locks.LockSpec("x", SPINE, curl=locks.Curl(mode="twirl"))
    with pytest.raises(ValueError, match="lod"):
        locks.build_lock(SPECS["leaf"], lod=4)
    with pytest.raises(ValueError, match="profile is zero"):
        locks.build_lock(locks.LockSpec("x", SPINE, width_profile="blade",
                                        curl=locks.Curl(profile_end=1.0)))


def test_mirror_spec_builds_exact_mirror_image():
    for name in ("leaf", "curl_flat_lift", "curl_roll", "curl_arch", "ribbon", "keyframes", "bezier"):
        spec = SPECS[name].replace(spine=SPECS[name].spine + np.array([0.05, 0, 0]))
        mir = locks.mirror_spec(spec)
        assert mir.mirror_of == spec.name and mir.name == spec.name + ".R"
        a, b = locks.build_lock(spec), locks.build_lock(mir)
        # (volumes are not compared: MeshData.triangles() splits the non-planar
        # quads along a fixed diagonal, which is not mirror symmetric)
        assert is_watertight(b) and signed_volume(b) > 0
        assert b.triangle_count == a.triangle_count
        want = a.vertices * (-1, 1, 1)
        # same vertex set (ring order differs: t <-> 1 - t)
        d = np.linalg.norm(want[:, None, :] - b.vertices[None, :, :], axis=2).min(axis=1)
        assert d.max() < 1e-9, name
    assert locks.mirror_spec(locks.LockSpec("ear.L", SPINE)).name == "ear.R"
    assert locks.mirror_spec(locks.LockSpec("ear_R", SPINE)).name == "ear_L"


def test_mirror_specs_pairs_and_ids():
    side = locks.LockSpec("ear", [(0.03, 0, 0), (0.05, 0, 0.1)], width=0.02)
    centre = locks.LockSpec("crest", [(0.0, 0, 0), (0.0, 0.02, 0.1)], width=0.02)
    out = locks.mirror_specs([side, centre])
    assert [s.name for s in out] == ["ear.L", "ear.R", "crest"]
    meshes = locks.build_locks(out, start_id=10)
    assert [m.lock_id for m in meshes] == [10, 11, 12]
    assert all(np.all(m.attrs["lock_id"] == m.lock_id) for m in meshes)
    with pytest.raises(ValueError, match="duplicate lock names"):
        locks.build_locks([side, side])
    mixed = locks.assign_ids([side.replace(lock_id=1), centre], start_id=1)
    assert [s.lock_id for s in mixed] == [1, 2]


def test_transform_and_place():
    proto = locks.LockSpec("p", cv.bent_spine(0.1), spine_kind="polyline", width=0.02)
    placed = locks.place(proto, (1, 2, 3), forward=(0, 0, 1), up=(1, 0, 0), scale=2.0, name="q")
    m = locks.build_lock(placed)
    assert placed.name == "q" and placed.width == pytest.approx(0.04)
    assert np.allclose(m.spine[0], (1, 2, 3)) and np.allclose(m.spine[-1], (1, 2, 3.2), atol=1e-9)
    assert np.allclose(m.spine_normals, (1, 0, 0), atol=1e-9)
    with pytest.raises(ValueError, match="mirror"):
        locks.transform_spec(proto, np.diag([-1.0, 1, 1, 1]))
    curl = locks.LockSpec("c", SPINE, width=0.04, width_profile="plume",
                          curl=locks.Curl(start_radius=0.03, end_radius=0.01, lift=0.004))
    big = locks.transform_spec(curl, np.diag([3.0, 3.0, 3.0, 1.0]))
    assert big.curl.start_radius == pytest.approx(0.09) and big.curl.lift == pytest.approx(0.012)
    a, b = locks.build_lock(curl), locks.build_lock(big)
    assert np.allclose(b.vertices, a.vertices * 3.0, atol=1e-9)


def test_fan_layout_and_determinism():
    proto = locks.LockSpec("f", [(0.0, 0.0, 0.02), (0.0, 0.0, 0.12)], width=0.02, up=(0, -1, 0))
    fan = locks.fan(proto, 5, origin=(0, 0, 0), axis=(0, 1, 0), start_deg=-60, end_deg=60)
    assert [s.name for s in fan] == [f"f_{i:02d}" for i in range(5)]
    tips = np.array([s.spine[-1] for s in fan])
    assert np.allclose(np.linalg.norm(tips, axis=1), 0.12)
    ang = np.degrees(np.arctan2(tips[:, 0], tips[:, 2]))
    assert np.allclose(ang, [-60, -30, 0, 30, 60], atol=1e-9)
    assert np.allclose(fan[2].spine, proto.spine)
    j1 = locks.fan(proto, 5, scale=(0.8, 1.2), width_scale=lambda u: 1 + u, angle_jitter_deg=5,
                   spine_jitter=0.01, seed=11)
    j2 = locks.fan(proto, 5, scale=(0.8, 1.2), width_scale=lambda u: 1 + u, angle_jitter_deg=5,
                   spine_jitter=0.01, seed=11)
    assert all(np.array_equal(a.spine, b.spine) and a.width == b.width for a, b in zip(j1, j2))
    assert j1[-1].width > j1[0].width
    assert all(is_watertight(m) for m in locks.build_locks(j1))


def test_row_layout_with_overlap():
    proto = locks.LockSpec("r", cv.bent_spine(0.05, bend_up_deg=20), spine_kind="polyline", width=0.02,
                           width_profile="tuft")
    guide = cv.line((-0.05, 0, 0.1), (0.05, 0, 0.1), 20)
    out = locks.row(proto, guide, forward=(0, 0, -1), up=(0, -1, 0), overlap=0.5)
    assert len(out) == 11                                  # 0.1 m / (0.02 * 0.5) + 1
    roots = np.array([s.spine[0] for s in out])
    assert np.allclose(roots[:, 0], np.linspace(-0.05, 0.05, 11)) and np.allclose(roots[:, 2], 0.1)
    assert all(s.spine[-1, 2] < 0.06 for s in out)         # they hang down
    fixed = locks.row(proto, guide, 4, forward=lambda u, p, t: (0, 0, -1), up=lambda u, p, t: (0, -1, 0),
                      tilt_deg=15, stagger=0.004, scale=(0.9, 1.1), seed=2)
    assert len(fixed) == 4 and all(is_watertight(m) for m in locks.build_locks(fixed))


def test_merge_locks_table():
    meshes = locks.build_locks([SPECS["leaf"], SPECS["ribbon"], SPECS["curl_flat"]])
    merged = locks.merge_locks(meshes)
    assert merged.n_vertices == sum(m.n_vertices for m in meshes)
    assert merged.triangle_count == sum(m.triangle_count for m in meshes)
    table = merged.info["locks"]
    assert [row["name"] for row in table] == ["leaf", "ribbon", "curl_flat"]
    assert table[1]["v0"] == meshes[0].n_vertices and table[-1]["v1"] == merged.n_vertices
    ids = merged.attrs["lock_id"]
    assert np.array_equal(np.unique(ids), [0, 1, 2])
    assert merged.quad_uv is not None and merged.normals is not None
    rep = edge_report(merged)
    assert rep["boundary"] == 0 and rep["inconsistent"] == 0


def test_build_many_locks_is_fast():
    import time

    proto = locks.LockSpec("f", SPINE, width=0.03, curl=locks.Curl(), width_profile="plume", up=(1, 0, 0))
    specs = locks.fan(proto, 60, axis=(0, 0, 1), start_deg=0, end_deg=354)
    t0 = time.perf_counter()
    meshes = locks.build_locks(specs)
    dt = time.perf_counter() - t0
    assert len(meshes) == 60 and dt < 3.0


def test_convenience_constructors():
    spec = locks.from_root("t", (0.05, 0, 0.1), (1, 0, 0), 0.06, 0.02, bend_deg=45, toward=(0, 0, -1),
                           up=locks.away_from((0, 0, 0.1)), up_mode="track", width_profile="tuft")
    m = locks.build_lock(spec)
    assert is_watertight(m) and m.length == pytest.approx(0.06, rel=1e-3)
    assert np.allclose(m.spine[0], (0.05, 0, 0.1)) and m.spine[-1, 2] < 0.1 and m.spine[-1, 0] > 0.09
    radial = m.spine - (0, 0, 0.1)
    radial -= np.einsum("ij,ij->i", radial, m.spine_tangents)[:, None] * m.spine_tangents
    ok = np.linalg.norm(radial, axis=1) > 1e-3
    cosang = np.einsum("ij,ij->i", m.spine_normals[ok], radial[ok] / np.linalg.norm(radial[ok], axis=1, keepdims=True))
    assert cosang.min() > 0.99
    hint = locks.away_from_axis((0, 0, 0), (0, 1, 0))(np.array([[1.0, 5.0, 2.0]]))
    assert np.allclose(hint, [[1.0, 0.0, 2.0]])
