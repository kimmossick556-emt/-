"""Unit tests for petforge.curves (numpy only)."""
import math

import numpy as np
import pytest

from petforge import curves as cv


def test_catmull_rom_passes_through_control_points():
    ctrl = np.array([(0, 0, 0), (0.1, 0.05, 0), (0.2, 0.0, 0.1), (0.25, 0.1, 0.15)], float)
    dense = cv.catmull_rom(ctrl, samples_per_segment=10)
    assert dense.shape == ((len(ctrl) - 1) * 10 + 1, 3)
    for i, c in enumerate(ctrl):
        assert np.allclose(dense[i * 10], c, atol=1e-12)


def test_catmull_rom_two_points_is_a_line():
    dense = cv.catmull_rom([(0, 0, 0), (1, 2, 3)], 8)
    d = dense - dense[0]
    assert np.allclose(np.cross(d, (1, 2, 3)), 0, atol=1e-9)


def test_catmull_rom_closed_returns_to_start():
    ctrl = [(1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0)]
    dense = cv.catmull_rom(ctrl, 8, closed=True)
    assert np.allclose(dense[0], dense[-1])
    assert len(dense) == 4 * 8 + 1


def test_bezier_spline_endpoints_and_validation():
    cp = [(0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0), (1, -1, 0), (2, -1, 0), (2, 0, 0)]
    dense = cv.bezier_spline(cp, 16)
    assert np.allclose(dense[0], cp[0]) and np.allclose(dense[16], cp[3]) and np.allclose(dense[-1], cp[6])
    with pytest.raises(ValueError):
        cv.bezier_spline(cp[:5])


def test_cubic_bezier_midpoint():
    p = cv.cubic_bezier((0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0), np.array([0.5]))
    assert np.allclose(p, [(0.5, 0.75, 0.0)])


def test_resample_uniform_spacing_and_length():
    arc = cv.arc((0, 0, 0), 1.0, 0, 180, n=400)
    assert cv.curve_length(arc) == pytest.approx(math.pi, rel=1e-4)
    r = cv.resample(arc, 33)
    seg = np.linalg.norm(np.diff(r, axis=0), axis=1)
    assert seg.max() / seg.min() < 1.001
    assert np.allclose(r[0], arc[0]) and np.allclose(r[-1], arc[-1])


def test_sample_at_clamps_and_interpolates():
    ln = cv.line((0, 0, 0), (0, 0, 2), 5)
    p = cv.sample_at(ln, [-1.0, 0.25, 2.0])
    assert np.allclose(p, [(0, 0, 0), (0, 0, 0.5), (0, 0, 2)])


def test_tangents_unit_and_perpendicular_to_radius_on_circle():
    arc = cv.arc((0, 0, 0), 0.5, 0, 270, n=200)
    t = cv.tangents(arc)
    assert np.allclose(np.linalg.norm(t, axis=1), 1.0)
    radial = arc / np.linalg.norm(arc, axis=1, keepdims=True)
    assert np.abs(np.einsum("ij,ij->i", t[1:-1], radial[1:-1])).max() < 1e-9


def test_curvature_of_circle():
    arc = cv.arc((0, 0, 0), 0.25, 0, 180, n=300)
    k = cv.curvature(arc)
    assert np.allclose(k, 4.0, rtol=1e-3)
    assert cv.turning_angles(arc).sum() == pytest.approx(math.pi, rel=1e-2)


def test_frames_are_orthonormal_and_respect_up_hint():
    spine = cv.catmull_rom([(0, 0, 0), (0, 0.1, 0.05), (0.05, 0.2, 0.05), (0.1, 0.25, 0.15)])
    fr = cv.frames(spine, up=(0, 0, 1))
    for v in (fr.tangents, fr.normals, fr.binormals):
        assert np.allclose(np.linalg.norm(v, axis=1), 1.0, atol=1e-9)
    assert np.abs(np.einsum("ij,ij->i", fr.tangents, fr.normals)).max() < 1e-9
    assert np.allclose(fr.binormals, np.cross(fr.tangents, fr.normals), atol=1e-9)
    # start normal is the hint projected perpendicular to the first tangent
    hint = np.array([0, 0, 1.0])
    proj = hint - (hint @ fr.tangents[0]) * fr.tangents[0]
    assert np.allclose(fr.normals[0], proj / np.linalg.norm(proj), atol=1e-9)


def test_rmf_does_not_twist_on_planar_curve():
    arc = cv.arc((0, 0, 0), 0.3, 0, 300, normal=(0, 0, 1), n=200)
    fr = cv.frames(arc, up=(0, 0, 1))
    assert np.allclose(fr.normals, (0, 0, 1), atol=1e-9)
    fr2 = cv.frames(arc, up=(1, 0, 0))       # in-plane normal stays in-plane
    assert np.abs(fr2.normals[:, 2]).max() < 1e-9


def test_rmf_is_smooth_on_a_helix():
    t = np.linspace(0, 6 * math.pi, 600)
    helix = np.stack([0.1 * np.cos(t), 0.1 * np.sin(t), 0.02 * t], axis=1)
    fr = cv.frames(helix, up=(0, 0, 1))
    step = np.degrees(np.arccos(np.clip(np.einsum("ij,ij->i", fr.normals[:-1], fr.normals[1:]), -1, 1)))
    assert step.max() < 3.0


def test_frames_ends_mode_matches_end_hint():
    spine = cv.catmull_rom([(0, 0, 0), (0, 0.1, 0.02), (0.02, 0.2, 0.1)])
    fr = cv.frames(spine, up=(0, 0, 1), mode="ends", up_end=(1, 0, 0))
    target = np.array([1.0, 0, 0])
    target -= (target @ fr.tangents[-1]) * fr.tangents[-1]
    target /= np.linalg.norm(target)
    assert fr.normals[-1] @ target > 0.9999
    assert fr.normals[0] @ np.array([0, 0, 1.0]) > 0.9   # root still follows the root hint


def test_frames_track_mode_follows_callable_hint():
    arc = cv.arc((0, 0, 0.1), 0.2, 0, 180, normal=(0, 0, 1), n=100)
    centre = np.array([0, 0, 0.1])
    fr = cv.frames(arc, up=lambda p: p - centre, mode="track")
    radial = (arc - centre) / np.linalg.norm(arc - centre, axis=1, keepdims=True)
    assert np.einsum("ij,ij->i", fr.normals, radial).min() > 0.9999


def test_frames_twist_rotates_about_tangent():
    ln = cv.line((0, 0, 0), (0, 1, 0), 50)
    fr = cv.frames(ln, up=(0, 0, 1), twist=math.pi / 2)
    assert np.allclose(fr.normals[0], (0, 0, 1), atol=1e-9)
    assert abs(fr.normals[-1] @ np.array([0, 0, 1.0])) < 1e-9
    assert abs(abs(fr.normals[-1] @ np.array([1.0, 0, 0])) - 1.0) < 1e-9


def test_frames_bad_mode_raises():
    with pytest.raises(ValueError):
        cv.frames(cv.line((0, 0, 0), (0, 1, 0)), mode="nope")


def test_arc_from_length_and_bend():
    a = cv.arc_from((0, 0, 0), (0, 1, 0), 0.2, bend_deg=90, toward=(0, 0, 1), n=200)
    assert cv.curve_length(a) == pytest.approx(0.2, rel=1e-3)
    t = cv.tangents(a)
    assert np.allclose(t[0], (0, 1, 0), atol=1e-2)
    assert np.allclose(t[-1], (0, 0, 1), atol=1e-2)
    straight = cv.arc_from((0, 0, 0), (0, 1, 0), 0.2, 0.0)
    assert np.allclose(straight[-1], (0, 0.2, 0))


def test_bent_spine_canonical_space():
    s = cv.bent_spine(0.1, bend_up_deg=60, n=100)
    assert np.allclose(s[0], 0) and cv.curve_length(s) == pytest.approx(0.1, rel=1e-6)
    assert np.abs(s[:, 0]).max() < 1e-12 and s[-1, 2] > 0.02 and s[-1, 1] > 0.05


def test_s_curve_endpoints_and_sides():
    s = cv.s_curve((0, 0, 0), (0, 1, 0), 0.1, side=(0, 0, 1), n=101)
    assert np.allclose(s[0], (0, 0, 0)) and np.allclose(s[-1], (0, 1, 0), atol=1e-12)
    assert s[25, 2] == pytest.approx(0.1, abs=1e-9) and s[75, 2] == pytest.approx(-0.1, abs=1e-9)


@pytest.mark.parametrize("kind", ["log", "archimedean"])
def test_spiral_arm_geometry(kind):
    arm = cv.spiral_arm((0, 0, 0), (0, 1, 0), (1, 0, 0), turns=2.0, start_radius=0.05,
                        end_radius=0.01, kind=kind)
    # planar, tangent continuous, right radii, right number of turns
    assert np.abs(arm.points[:, 0]).max() < 1e-12
    t = cv.tangents(arm.points)
    assert t[0] @ np.array([0, 1.0, 0]) > 0.995
    d = np.linalg.norm(arm.points - arm.center, axis=1)
    assert d[0] == pytest.approx(0.05, rel=1e-9) and d[-1] == pytest.approx(0.01, rel=1e-6)
    assert np.all(np.diff(d) < 1e-12)
    assert arm.theta[-1] == pytest.approx(4 * math.pi)
    # curls toward plane_normal x tangent = (1,0,0) x (0,1,0) = +Z
    assert arm.center[2] > 0.04
    assert np.all((arm.inner_ratio >= 0) & (arm.inner_ratio <= 1))


def test_spiral_lift_moves_centre_out_of_plane():
    arm = cv.spiral_arm((0, 0, 0), (0, 1, 0), (1, 0, 0), turns=1.5, start_radius=0.05,
                        end_radius=0.01, lift=0.02)
    assert arm.points[-1, 0] == pytest.approx(0.02, abs=1e-9)
    assert abs(arm.points[1, 0]) < 1e-4


def test_append_spiral_is_tangent_continuous():
    base = cv.catmull_rom([(0, 0, 0), (0, 0.05, 0.03), (0, 0.1, 0.03)])
    full = cv.append_spiral(base, turns=1.5, start_radius=0.03, end_radius=0.006, plane_normal=(1, 0, 0))
    assert np.allclose(full[: len(base)], base)
    # no kink at the junction: the turning angle there stays below the
    # per-sample turning of the spiral itself (360 / 48 = 7.5 degrees)
    ang = np.degrees(cv.turning_angles(full))
    assert ang[len(base) - 1] < 7.5
    auto = cv.append_spiral(base, turns=1.0, start_radius=0.03, end_radius=0.01)
    assert len(auto) > len(base)


def test_spiral_validation():
    with pytest.raises(ValueError):
        cv.spiral_arm((0, 0, 0), (0, 1, 0), (0, 1, 0))       # normal parallel to tangent
    with pytest.raises(ValueError):
        cv.spiral_arm((0, 0, 0), (0, 1, 0), (1, 0, 0), turns=0)
    with pytest.raises(ValueError):
        cv.spiral_arm((0, 0, 0), (0, 1, 0), (1, 0, 0), kind="square")


def test_jitter_is_seeded_and_pins_root():
    ln = cv.line((0, 0, 0), (0, 1, 0), 30)
    a = cv.jitter_points(ln, 0.05, seed=3)
    b = cv.jitter_points(ln, 0.05, seed=3)
    c = cv.jitter_points(ln, 0.05, seed=4)
    assert np.array_equal(a, b) and not np.allclose(a, c)
    assert np.allclose(a[0], ln[0])
    assert np.linalg.norm(a - ln, axis=1).max() <= 0.05 * math.sqrt(3) + 1e-12
    both = cv.jitter_points(ln, 0.05, seed=3, pin="both")
    assert np.allclose(both[0], ln[0]) and np.allclose(both[-1], ln[-1], atol=1e-12)
    v = cv.jitter_values(10, 0.2, seed=1, center=1.0)
    assert np.array_equal(v, cv.jitter_values(10, 0.2, seed=1, center=1.0)) and np.all(np.abs(v - 1) <= 0.2)


def test_offset_transform_mirror():
    ln = cv.line((1, 0, 0), (1, 1, 0), 4)
    off = cv.offset_curve(ln, (0, 0, 1), 0.5)
    assert np.allclose(off[:, 2], 0.5)
    m = cv.place_matrix((1, 2, 3), forward=(0, 0, 1), up=(1, 0, 0), scale=2.0)
    p = cv.transform_points([(0, 1, 0), (0, 0, 1)], m)
    assert np.allclose(p[0], (1, 2, 5)) and np.allclose(p[1], (3, 2, 3))
    assert np.allclose(cv.mirror_points_x(ln)[:, 0], -1)


def test_basis_matrix_is_right_handed_rotation():
    b = cv.basis_matrix((0.2, -1.0, 0.3), (0, 0, 1))
    assert np.allclose(b @ b.T, np.eye(3), atol=1e-12)
    assert np.linalg.det(b) == pytest.approx(1.0)
    r = cv.rotation_matrix((0, 0, 1), math.pi / 2)
    assert np.allclose(r @ np.array([1.0, 0, 0]), (0, 1, 0), atol=1e-12)


def test_as_points_validation():
    with pytest.raises(ValueError):
        cv.as_points([[0, 0], [1, 1]])
    with pytest.raises(ValueError):
        cv.as_points([[0, 0, np.nan]])
