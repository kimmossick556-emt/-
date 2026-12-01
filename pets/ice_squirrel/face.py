"""Placeholder face features: eyes, upper lash bands, nose and mouth.

Blockout-level stand-ins that sit exactly where the blueprint puts the real
features, so eye size / spacing / height and the nose-mouth placement can be
judged in renders.  Eyes and nose are thin shell decals conforming to the head
surface (``common.decal``); lashes and mouth strokes are tiny flat locks.

Groups: ``eye`` (sclera, iris, pupil, highlight shells), ``lash`` (upper lash
band with the upswept wing), ``nose``, ``mouth``.

``build(bp, lod=0) -> [Part]``.
"""
from __future__ import annotations

import math

import numpy as np

from petforge import curves as cv
from petforge import locks
from petforge.mesh import MeshData, merge_meshes, mirror_mesh_x

from . import body, common
from .common import Part


def _rot2(points: np.ndarray, deg: float) -> np.ndarray:
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    p = np.asarray(points, dtype=np.float64)
    return np.stack([p[:, 0] * c - p[:, 1] * s, p[:, 0] * s + p[:, 1] * c], axis=1)


def eye_outline(width: float, height: float, n: int = 16) -> tuple[np.ndarray, np.ndarray]:
    """Almond / cat-eye outline before the tilt, in eye-plane coordinates.

    +u points to the OUTER corner, +v up.  Returns ``(outline (2n, 2) CCW,
    upper_edge (n + 1, 2) from the inner to the outer corner)``.  The upper
    edge is a long shallow arc that drops toward the sharp, low inner corner;
    the lower edge is a deeper round arc; the outer corner is blunt.
    """
    a = 0.5 * width
    h_up, h_lo = 0.40 * height, 0.60 * height
    t = np.linspace(-1.0, 1.0, n + 1)
    # exponent: 1 at the inner corner (pointed) -> 0.5 at the outer corner (blunt)
    e = 0.5 + 0.25 * (1.0 - t)
    bulge = np.maximum(1.0 - t * t, 0.0)
    drop = -0.10 * height * (0.5 * (1.0 - t)) ** 1.5       # inner corner sits low
    upper = np.stack([a * t, h_up * bulge ** e + drop], axis=1)
    lower = np.stack([a * t, -h_lo * bulge ** (0.5 + 0.1 * (1.0 - t)) + drop], axis=1)
    outline = np.concatenate([lower[:-1], upper[::-1][:-1]], axis=0)   # CCW: along the bottom, back over the top
    return outline, upper


def _eye_parts_left(bp, sc) -> tuple[dict[str, MeshData], np.ndarray, np.ndarray, np.ndarray]:
    """Shell meshes of the creature-left eye keyed by palette role, plus the
    eye frame ``(center, normal, up)`` used for the lash."""
    e = bp.EYE
    c = np.asarray(e["center_L"], dtype=np.float64)
    n = common.unit(e["normal_L"])
    up = np.array([0.0, 0.0, 1.0])
    w, h, tilt = float(e["width"]), float(e["height"]), float(e["tilt_deg"])
    outline0, _upper0 = eye_outline(w, h)
    outline = _rot2(outline0, tilt)

    def shell(poly2d: np.ndarray, offset: float, rings: int = 2, dome: float = 0.0) -> MeshData:
        return common.decal(sc, c, n, up, poly2d, rings=rings, offset=offset, dome=dome)

    out: dict[str, MeshData] = {}
    out["sclera"] = shell(outline, 0.0004, rings=3)
    iw, ih = e["iris_size"]
    icu, icv = e["iris_center_uv"]
    iris_c = _rot2(np.array([[icu, icv]]), tilt)[0]
    iris = _rot2(common.ellipse_outline(0.5 * iw, 0.5 * ih, 32, center=(icu, icv)), tilt)
    # the lid line cuts the top of the iris (the lash band hides a little more)
    iris = common.clip_outline(iris, outline, iris_c, 32)
    out["iris_upper"] = common.decal(sc, c, n, up, iris, rings=2, offset=0.0007, origin_uv=iris_c)
    # lighter lower crescent of the iris (top-to-bottom gradient stand-in)
    low_c = _rot2(np.array([[icu, icv - 0.30 * ih]]), tilt)[0]
    low = _rot2(common.ellipse_outline(0.47 * iw, 0.26 * ih, 20, center=(icu, icv - 0.25 * ih)), tilt)
    low = common.clip_outline(low, iris, low_c, 20)
    out["iris_lower"] = common.decal(sc, c, n, up, low, rings=1, offset=0.0009, origin_uv=low_c)
    pw, ph = e["pupil_size"]
    pcu, pcv = e["pupil_center_uv"]
    pupil = _rot2(common.ellipse_outline(0.5 * pw, 0.5 * ph, 14, center=(icu + pcu, icv + pcv)), tilt)
    out["iris_rim"] = common.decal(sc, c, n, up, pupil, rings=1, offset=0.0011)
    return out, c, n, up


def _highlight(bp, sc, c, n, up, sign: float) -> MeshData:
    """Main + small highlight of one eye; ``sign`` = +1 puts the big one at +u."""
    e = bp.EYE
    tilt = float(e["tilt_deg"])
    icu, icv = e["iris_center_uv"]
    hx, hz = e["highlight_main_offset_xz"]
    hw, hh = e["highlight_main_size"]
    sx, sz = e["highlight_small_offset_xz"]
    sw, sh = e["highlight_small_size"]
    base = _rot2(np.array([[icu, icv]]), tilt)[0]
    main = common.ellipse_outline(0.5 * hw, 0.5 * hh, 10, center=(base[0] + sign * abs(hx), base[1] + hz))
    small = common.ellipse_outline(0.5 * sw, 0.5 * sh, 8, center=(base[0] - sign * abs(sx), base[1] + sz))
    return merge_meshes([common.decal(sc, c, n, up, main, rings=1, offset=0.0014),
                         common.decal(sc, c, n, up, small, rings=1, offset=0.0014)])


def _lash_spec(bp, sc, c, n, up) -> locks.LockSpec:
    """Upper lash band of the left eye as a thin flat lock with the outer wing."""
    e = bp.EYE
    w, h, tilt = float(e["width"]), float(e["height"]), float(e["tilt_deg"])
    _outline, upper = eye_outline(w, h, n=14)
    t_out = float(e["lash_thickness_outer"])
    # ride on the lid line: two thirds of the band above it, one third over the iris top
    upper = upper + np.array([0.0, 0.15 * t_out])
    wing_len = float(e["lash_wing_length"])
    rise = math.radians(float(e["lash_wing_rise_deg"]) - tilt)
    wing = upper[-1] + np.array([math.cos(rise), math.sin(rise)]) * wing_len * np.array([[0.5], [1.0]])
    pts2 = _rot2(np.concatenate([upper, wing], axis=0), tilt)
    v_ax = common.unit(up - np.dot(up, n) * n)
    u_ax = np.cross(v_ax, n)
    origins = c + pts2[:, :1] * u_ax + pts2[:, 1:2] * v_ax + 0.03 * n
    hits, ok = sc.raycast(origins, -n, max_distance=0.08)
    hits = np.where(ok[:, None], hits, origins - 0.03 * n)
    spine = hits + 0.0013 * sc.normal(hits)
    return locks.LockSpec(
        name="lash_L", group="lash", spine=cv.resample(spine, 25), spine_kind="polyline",
        width=t_out, thickness=0.0012,
        width_profile=[(0.0, 0.35), (0.25, 0.62), (0.62, 1.0), (0.80, 0.92), (1.0, 0.0)],
        thickness_profile=1.0, up=tuple(n), ridge=0.0, belly=0.5, ring=4, root="point",
        color_role="lash_navy", bone="head", meta={"floating": True},
    )


def _nose(bp, sc) -> MeshData:
    """Tiny rounded inverted triangle (wide soft top, soft point down)."""
    nz = bp.NOSE
    w, h = float(nz["width"]), float(nz["height"])
    ang = np.linspace(0.0, 2.0 * math.pi, 18, endpoint=False)
    # superellipse squashed toward a triangle: wide at the top, narrow at the bottom
    x = 0.5 * w * np.cos(ang)
    y = 0.5 * h * np.sin(ang)
    x = x * (0.62 + 0.38 * (y / (0.5 * h) + 1.0) * 0.5 * 1.6).clip(0.3, 1.0)
    outline = np.stack([x, y], axis=1)
    c = np.asarray(nz["center"], dtype=np.float64)
    n = sc.normal(sc.project(c[None]))[0]
    return common.decal(sc, c, n, (0.0, 0.0, 1.0), outline, rings=2, offset=0.0004,
                        dome=float(nz["protrusion"]) * 0.7)


def _mouth_specs(bp, sc) -> list[locks.LockSpec]:
    """Philtrum line plus the two strokes of the cat mouth ("w")."""
    m = bp.MOUTH
    nose = np.asarray(bp.NOSE["center"], dtype=np.float64)
    mc = np.asarray(m["center"], dtype=np.float64)
    half = 0.5 * float(m["width"])
    depth = float(m["curve_depth"])
    lw = float(m["line_width"]) * 1.6

    def on_face(pts: np.ndarray) -> np.ndarray:
        o = np.asarray(pts, dtype=np.float64) + np.array([0.0, -0.03, 0.0])
        hits, ok = sc.raycast(o, (0.0, 1.0, 0.0), max_distance=0.08)
        hits = np.where(ok[:, None], hits, o + np.array([0.0, 0.03, 0.0]))
        return hits + 0.0007 * sc.normal(hits)

    def stroke(name: str, pts: np.ndarray) -> locks.LockSpec:
        return locks.LockSpec(
            name=name, group="mouth", spine=cv.resample(on_face(pts), 13), spine_kind="polyline",
            width=lw, thickness=0.0007, width_profile=[(0.0, 0.8), (0.5, 1.0), (1.0, 0.25)],
            thickness_profile=1.0, up=(0.0, -1.0, 0.0), ridge=0.0, belly=0.5, ring=4,
            color_role="mouth_line", bone="head", meta={"floating": True},
        )

    z_top = nose[2] - 0.5 * float(bp.NOSE["height"])
    phil = np.array([[0.0, mc[1], z] for z in np.linspace(z_top, mc[2], 5)])
    u = np.linspace(0.0, 1.0, 9)
    side = np.stack([half * u, np.full_like(u, mc[1]), mc[2] - depth * np.sin(np.pi * u) ** 1.0 * (1.0 - 0.35 * u)
                     + 0.0012 * u], axis=1)
    return [stroke("mouth_philtrum", phil)] + common.mirror_pair(stroke("mouth_side", side))


def build(bp, lod: int = 0) -> list[Part]:
    """Eye shells, lash bands, nose and mouth strokes (``lod`` >= 2: nothing,
    the face is texture-only there)."""
    if lod >= 2:
        return []
    sc = body.field(bp)
    parts: list[Part] = []
    shells, c, n, up = _eye_parts_left(bp, sc)
    for role, mesh in shells.items():
        for side, m in (("L", mesh), ("R", mirror_mesh_x(mesh))):
            parts.append(Part(name=f"eye_{role}_{side}", group="eye", mesh=m, kind="shell",
                              color_role=role, bone="head"))
    # highlights are NOT mirrored: both sit on the viewer-left (creature-right, -X) side
    hl_left = _highlight(bp, sc, c, n, up, sign=-1.0)
    hl_right = mirror_mesh_x(_highlight(bp, sc, c, n, up, sign=+1.0))
    parts.append(Part("eye_highlight_L", "eye", hl_left, kind="shell", color_role="eye_highlight", bone="head"))
    parts.append(Part("eye_highlight_R", "eye", hl_right, kind="shell", color_role="eye_highlight", bone="head"))

    parts.extend(common.lock_parts(common.mirror_pair(_lash_spec(bp, sc, c, n, up)), lod))
    parts.append(Part("nose", "nose", _nose(bp, sc), kind="shell", color_role="nose", bone="head"))
    parts.extend(common.lock_parts(_mouth_specs(bp, sc), lod))
    return parts
