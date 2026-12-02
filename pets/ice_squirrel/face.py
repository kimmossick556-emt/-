"""Face features: big cat eyes with the heavy upper lash band, nose and mouth.

Everything here is a thin shell that conforms to the fused head surface, so the
features follow the curvature of the face "bun" and also read from the side.
The eye is designed in the FRONT view: its 2D shapes live in a plane facing the
viewer (``EYE["normal_L"]``, practically -Y) and are shot onto the head along
that direction, so the opening measured in an orthographic front render is
exactly the blueprint size, whatever the curvature underneath.

Eye layers of one eye (bottom to top, each a few tenths of a millimeter higher):

* ``sclera``      the whole almond opening (pale lavender white)
* ``iris_rim``    dark outline disc of the iris, clipped by the lids
* iris gradient   four stacked discs / segments, dark at the top, icy at the bottom
* pupil           darker blue vertical oval with a thin dark outline
* highlights      big one upper viewer-left, small one lower viewer-right (not mirrored)
* ``lash``        heavy navy upper-lid band with the upswept wing, the thin outer
                  bracket and the hairline of the lower lid

Groups: ``eye``, ``lash``, ``nose``, ``mouth``.

``build(bp, lod=0) -> [Part]``.
"""
from __future__ import annotations

import math

import numpy as np

from petforge import curves as cv
from petforge import locks
from petforge.mesh import MeshData, merge_meshes, mirror_mesh_x, vertex_normals

from . import body, common
from .common import Part

#: heights (m) of the eye layers above the head surface
_LAYER = {
    "sclera": 0.00035, "rim": 0.00055, "iris": 0.00075, "band1": 0.00095, "band2": 0.00115,
    "band3": 0.00135, "pupil_rim": 0.00150, "pupil": 0.00165, "highlight": 0.00185,
    "line": 0.00080, "lash": 0.00100,
}


# ---------------------------------------------------------------------------
# 2D helpers (eye plane: +u toward the outer corner of the LEFT eye, +v up)
# ---------------------------------------------------------------------------

def _rot2(points: np.ndarray, deg: float) -> np.ndarray:
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    p = np.asarray(points, dtype=np.float64)
    return np.stack([p[:, 0] * c - p[:, 1] * s, p[:, 0] * s + p[:, 1] * c], axis=1)


def _clip_halfplane(poly: np.ndarray, point: np.ndarray, normal: np.ndarray) -> np.ndarray:
    """Part of a polygon on the side of a line where ``(p - point) . normal <= 0``."""
    p = np.asarray(poly, dtype=np.float64)
    if len(p) == 0:
        return p
    d = (p - point) @ normal
    out = []
    for i in range(len(p)):
        j = (i + 1) % len(p)
        if d[i] <= 0.0:
            out.append(p[i])
        if (d[i] < 0.0) != (d[j] < 0.0) and abs(d[i] - d[j]) > 1e-15:
            t = d[i] / (d[i] - d[j])
            out.append(p[i] + t * (p[j] - p[i]))
    return np.asarray(out, dtype=np.float64).reshape(-1, 2)


def _clip_convex(subject: np.ndarray, clip: np.ndarray) -> np.ndarray:
    """Sutherland-Hodgman: ``subject`` clipped by a convex counter-clockwise ``clip`` polygon."""
    out = np.asarray(subject, dtype=np.float64)
    c = np.asarray(clip, dtype=np.float64)
    for i in range(len(c)):
        a, b = c[i], c[(i + 1) % len(c)]
        e = b - a
        nrm = np.array([e[1], -e[0]])          # outward normal of a CCW polygon edge
        ln = float(np.linalg.norm(nrm))
        if ln < 1e-12:
            continue
        out = _clip_halfplane(out, a, nrm / ln)
        if len(out) < 3:
            return out
    return out


def _resample_closed(poly: np.ndarray, n: int) -> np.ndarray:
    """``n`` points evenly spaced along a closed polygon (keeps it counter-clockwise)."""
    p = np.asarray(poly, dtype=np.float64)
    loop = np.concatenate([p, p[:1]], axis=0)
    seg = np.linalg.norm(np.diff(loop, axis=0), axis=1)
    cum = np.concatenate([[0.0], np.cumsum(seg)])
    s = np.linspace(0.0, cum[-1], n, endpoint=False)
    return np.stack([np.interp(s, cum, loop[:, 0]), np.interp(s, cum, loop[:, 1])], axis=1)


def _convex_hull_order(poly: np.ndarray) -> np.ndarray:
    """Drop duplicate points of a clipped polygon."""
    p = np.asarray(poly, dtype=np.float64)
    keep = [0]
    for i in range(1, len(p)):
        if np.linalg.norm(p[i] - p[keep[-1]]) > 1e-7:
            keep.append(i)
    if len(keep) > 1 and np.linalg.norm(p[keep[-1]] - p[keep[0]]) <= 1e-7:
        keep.pop()
    return p[keep]


def eye_curves(bp, n: int = 33) -> dict[str, np.ndarray]:
    """Lid curves of the left eye in the eye plane, tilted and centred.

    Returns ``upper`` and ``lower`` (``(n, 2)``, inner corner -> outer corner),
    ``outline`` (closed, counter-clockwise) and ``t`` (-1 inner .. +1 outer).
    The origin is the centre of the opening's bounding box, i.e. the point the
    blueprint calls the eye centre.

    Shape: a calm, open cat almond.  The upper lid is a gentle arch (highest a
    little outside the middle), the lower lid a round bowl; the inner corner is
    a soft point, the outer corner blunt.  The tilt lifts the outer corner.
    """
    e = bp.EYE
    w, h, tilt = float(e["width"]), float(e["height"]), float(e["tilt_deg"])
    up_share = float(e.get("upper_share", 0.27))
    a = 0.5 * w
    t = np.sin(np.linspace(-0.5 * math.pi, 0.5 * math.pi, n))      # denser toward both corners
    at = np.abs(t)
    inner = t < 0.0
    # upper lid: a gentle arch - it leaves the inner corner as a soft point, is already
    # high over the inner third (no dive toward the nose) and drops at the blunt outer end
    upper_v = np.where(inner, (1.0 - at ** 1.8) ** 0.86, (1.0 - at ** 3.2) ** 0.55)
    # lower lid: round bowl, a little pointed toward the inner corner, full under the outer half
    lower_v = np.where(inner, (1.0 - at ** 1.9) ** 0.78, (1.0 - at ** 2.5) ** 0.54)
    upper = np.stack([a * t, up_share * h * upper_v], axis=1)
    lower = np.stack([a * t, -(1.0 - up_share) * h * lower_v], axis=1)
    upper, lower = _rot2(upper, tilt), _rot2(lower, tilt)
    outline = np.concatenate([lower[:-1], upper[::-1][:-1]], axis=0)
    centre = 0.5 * (outline.min(axis=0) + outline.max(axis=0))
    return {"upper": upper - centre, "lower": lower - centre, "outline": outline - centre, "t": t}


# ---------------------------------------------------------------------------
# shells on the head surface
# ---------------------------------------------------------------------------

class _Frame:
    """Projection frame of the left eye: plane axes and the shooting direction."""

    def __init__(self, sc, center, normal, up=(0.0, 0.0, 1.0), standoff: float = 0.035):
        self.sc = sc
        self.c = np.asarray(center, dtype=np.float64)
        self.n = common.unit(normal)
        v = np.asarray(up, dtype=np.float64)
        self.v = common.unit(v - np.dot(v, self.n) * self.n)
        self.u = np.cross(self.v, self.n)        # viewer-right when looking along -n
        self.standoff = float(standoff)
        self.scale_u = 1.0                       # design -> plane: stretch along u ...
        self.shift = np.zeros(2)                 # ... and offset (see _eye_frame)

    def lift(self, uv: np.ndarray, height) -> np.ndarray:
        """World points ``height`` meters above the surface under plane points ``uv``."""
        uv = np.asarray(uv, dtype=np.float64).reshape(-1, 2) * np.array([self.scale_u, 1.0]) + self.shift
        o = self.c + uv[:, :1] * self.u + uv[:, 1:2] * self.v + self.standoff * self.n
        hits, ok = self.sc.raycast(o, -self.n, max_distance=3.0 * self.standoff)
        hits = np.where(ok[:, None], hits, o - self.standoff * self.n)
        nrm = self.sc.normal(hits)
        return hits + np.broadcast_to(np.asarray(height, dtype=np.float64), (len(hits),))[:, None] * nrm


def _finish(verts: np.ndarray, quads, tris, n: np.ndarray) -> MeshData:
    mesh = MeshData(vertices=verts, quads=np.asarray(quads, dtype=np.int32).reshape(-1, 4),
                    tris=np.asarray(tris, dtype=np.int32).reshape(-1, 3))
    fn = vertex_normals(mesh.vertices, mesh.triangles())
    if float(np.mean(fn @ n)) < 0.0:
        mesh.quads = mesh.quads[:, ::-1].copy()
        mesh.tris = mesh.tris[:, ::-1].copy()
    mesh.compute_normals()
    return mesh


def _patch(fr: _Frame, outline: np.ndarray, height: float, *, rings: int = 2, skirt: float = 0.0,
           dome: float = 0.0, origin=None) -> MeshData:
    """Filled convex outline as a shell ``height`` above the head.

    Concentric rings keep the patch on the curved surface.  ``skirt`` > 0 adds
    a rim that dives under the fur ``skirt`` meters outside the outline, so the
    visible shape is exactly the outline and has no open edge.
    """
    poly = np.asarray(outline, dtype=np.float64)
    k = len(poly)
    o2 = poly.mean(axis=0) if origin is None else np.asarray(origin, dtype=np.float64)
    rings = max(int(rings), 1)
    uv, hgt = [o2[None]], [np.array([height + dome])]
    for r in range(1, rings + 1):
        f = r / rings
        uv.append(o2 + (poly - o2) * f)
        hgt.append(np.full(k, height + dome * (1.0 - f * f)))
    n_rows = rings
    if skirt > 0.0:
        d = poly - o2
        ln = np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
        uv.append(poly + d / ln * skirt)
        hgt.append(np.full(k, -0.0012))
        n_rows += 1
    verts = fr.lift(np.concatenate(uv, axis=0), np.concatenate(hgt))
    tris = [[0, 1 + j, 1 + (j + 1) % k] for j in range(k)]
    quads = []
    for r in range(1, n_rows):
        a0, b0 = 1 + (r - 1) * k, 1 + r * k
        for j in range(k):
            j1 = (j + 1) % k
            quads.append([a0 + j, b0 + j, b0 + j1, a0 + j1])
    return _finish(verts, quads, tris, fr.n)


def _band(fr: _Frame, lower: np.ndarray, upper: np.ndarray, height: float, *, dome: float = 0.0,
          skirt: float = 0.0004, mid_rows: int = 1) -> MeshData:
    """Strip between two paired 2D edge curves (same point count) as a raised shell.

    Rows across the strip: skirt (under the fur), lower edge, ``mid_rows``
    interior rows (lifted by ``dome``), upper edge, skirt.
    """
    lo = np.asarray(lower, dtype=np.float64)
    hi = np.asarray(upper, dtype=np.float64)
    m = len(lo)
    across = hi - lo
    ln = np.maximum(np.linalg.norm(across, axis=1, keepdims=True), 1e-9)
    # where the strip closes to a point the across direction is undefined: reuse a neighbour's
    dirs = across / ln
    thin = ln[:, 0] < 1e-6
    if thin.any() and (~thin).any():
        good = np.flatnonzero(~thin)
        for i in np.flatnonzero(thin):
            dirs[i] = dirs[good[np.argmin(np.abs(good - i))]]
    rows = [lo - dirs * skirt]
    hgt = [np.full(m, -0.0010)]
    fs = np.linspace(0.0, 1.0, mid_rows + 2)
    for f in fs:
        rows.append(lo + across * f)
        hgt.append(np.full(m, height + dome * math.sin(math.pi * f)))
    rows.append(hi + dirs * skirt)
    hgt.append(np.full(m, -0.0010))
    verts = fr.lift(np.concatenate(rows, axis=0), np.concatenate(hgt))
    quads = []
    for r in range(len(rows) - 1):
        for i in range(m - 1):
            a, b = r * m + i, (r + 1) * m + i
            quads.append([a, a + 1, b + 1, b])
    return _finish(verts, quads, [], fr.n)


def _ellipse(cx: float, cy: float, a: float, b: float, n: int = 28) -> np.ndarray:
    return common.ellipse_outline(a, b, n, center=(cx, cy))


# ---------------------------------------------------------------------------
# the eye
# ---------------------------------------------------------------------------

def _eye_frame(bp, sc) -> _Frame:
    """Projection frame of the left eye, calibrated in the FRONT view.

    The eye plane is turned ``view_yaw_deg`` outward (so the shapes sit more
    naturally on the curved face and read from the side).  Its horizontal scale
    and offset are then solved so that the opening, seen in an orthographic
    front view, is exactly ``front_width`` wide and centred on ``center_L``.
    """
    e = bp.EYE
    yaw = math.radians(float(e.get("view_yaw_deg", 0.0)))
    fr = _Frame(sc, e["center_L"], (math.sin(yaw), -math.cos(yaw), 0.0))
    outline = eye_curves(bp, 49)["outline"]
    cx, cz = float(e["center_L"][0]), float(e["center_L"][2])
    want = float(e.get("front_width", np.ptp(outline[:, 0])))
    for _ in range(6):
        pts = fr.lift(outline, 0.0)
        x0, x1 = float(pts[:, 0].min()), float(pts[:, 0].max())
        z0, z1 = float(pts[:, 2].min()), float(pts[:, 2].max())
        fr.scale_u *= want / max(x1 - x0, 1e-9)
        fr.shift = fr.shift + np.array([(cx - 0.5 * (x0 + x1)) / max(math.cos(yaw), 0.2), cz - 0.5 * (z0 + z1)])
    return fr


def _iris_parts(bp, fr: _Frame, curves: dict) -> dict[str, MeshData]:
    """Sclera and the iris stack of the left eye, keyed by palette role."""
    e = bp.EYE
    tilt = float(e["tilt_deg"])
    outline = curves["outline"]
    iw, ih = (float(v) for v in e["iris_size"])
    ic = np.asarray(e["iris_center_uv"], dtype=np.float64)
    out: dict[str, MeshData] = {}
    out["sclera_shade"] = _patch(fr, _resample_closed(outline, 26), _LAYER["sclera"], rings=3, skirt=0.0005)

    def clipped(poly: np.ndarray, n: int) -> np.ndarray:
        return _resample_closed(_convex_hull_order(_clip_convex(poly, outline)), n)

    rim = float(e.get("iris_rim_width", 0.0008))
    out["iris_rim"] = _patch(fr, clipped(_ellipse(ic[0], ic[1], 0.5 * iw, 0.5 * ih, 40), 24),
                             _LAYER["rim"], rings=2)
    inner = _ellipse(ic[0], ic[1], 0.5 * iw - rim, 0.5 * ih - rim, 40)
    out["iris_top"] = _patch(fr, clipped(inner, 24), _LAYER["iris"], rings=2)
    # gradient: everything below a slightly tilted line gets the next lighter blue
    axis_up = _rot2(np.array([[0.0, 1.0]]), 0.5 * tilt)[0]
    for role, layer, frac in (("iris_upper", "band1", 0.24), ("iris_mid", "band2", -0.10),
                              ("iris_lower", "band3", -0.31)):
        cut = ic + axis_up * (frac * ih)
        seg = _clip_halfplane(inner, cut, axis_up)
        out[role] = _patch(fr, clipped(seg, 20), _LAYER[layer], rings=2)
    pw, ph = (float(v) for v in e["pupil_size"])
    pc = ic + np.asarray(e["pupil_center_uv"], dtype=np.float64)
    # the pupil is a darker BLUE oval (never black)
    out["iris_rim#pupil"] = _patch(fr, clipped(_ellipse(pc[0], pc[1], 0.5 * pw, 0.5 * ph, 18), 16),
                                   _LAYER["pupil"], rings=1)
    return out


def _highlight(bp, fr: _Frame, curves: dict, sign: float) -> MeshData:
    """Main + small highlight of one eye; ``sign`` = +1 puts the big one at +u."""
    e = bp.EYE
    ic = np.asarray(e["iris_center_uv"], dtype=np.float64)
    hx, hz = e["highlight_main_offset_xz"]
    hw, hh = e["highlight_main_size"]
    sx, sz = e["highlight_small_offset_xz"]
    sw, sh = e["highlight_small_size"]
    main = common.ellipse_outline(0.5 * hw, 0.5 * hh, 12, center=(ic[0] + sign * abs(hx), ic[1] + hz),
                                  rot_deg=sign * 25.0)
    small = common.ellipse_outline(0.5 * sw, 0.5 * sh, 8, center=(ic[0] - sign * abs(sx), ic[1] + sz))
    main = _convex_hull_order(_clip_convex(main, curves["outline"]))
    return merge_meshes([_patch(fr, main, _LAYER["highlight"], rings=1),
                         _patch(fr, small, _LAYER["highlight"], rings=1)])


def _on_curve(curve: np.ndarray, t: np.ndarray, q) -> np.ndarray:
    """Points of a lid curve at parameters ``q`` (``t`` = parameter of the samples)."""
    q = np.atleast_1d(np.asarray(q, dtype=np.float64))
    return np.stack([np.interp(q, t, curve[:, 0]), np.interp(q, t, curve[:, 1])], axis=1)


def lash_edges(bp, curves: dict, n: int = 20) -> tuple[np.ndarray, np.ndarray]:
    """Lower and upper edge of the upper-lid band incl. the wing, ``(n, 2)`` each.

    The lower edge is the lid line itself (pushed a little into the opening so
    the band cuts the top of the iris).  Where the lid starts to drop into the
    blunt outer end the band leaves it and runs on as the upswept wing.  The
    upper edge rides above: thin at the inner corner, ``lash_thickness_outer``
    over the outer third, closing at the wing tip.
    """
    e = bp.EYE
    tilt = float(e["tilt_deg"])
    upper, t = curves["upper"], curves["t"]
    th_in, th_out = float(e["lash_thickness_inner"]), float(e["lash_thickness_outer"])
    wing_len = float(e["lash_wing_length"])
    rise = math.radians(float(e["lash_wing_rise_deg"]))
    overlap = float(e.get("lash_overlap", 0.0010))
    t_w = float(e.get("lash_wing_start", 0.85))
    q = np.linspace(-1.0, t_w, 25)
    lid = _on_curve(upper, t, q)
    # thickness along the lid: a hairline over the inner half, full only over the outer third
    k = common.smoothstep(q, float(e.get("lash_swell_start", -0.10)), float(e.get("lash_swell_full", 0.60)))
    th = th_in + (th_out - th_in) * k ** 1.3
    nrm = _rot2(np.array([[0.0, 1.0]]), tilt)[0]            # "up" of the eye's own axis
    lid_lo = lid - nrm * (overlap * common.smoothstep(q, -1.0, -0.4))[:, None]
    lid_hi = lid + nrm * th[:, None]
    # wing: outward and up from where the band leaves the lid, closing to a point
    w_dir = np.array([math.cos(rise), math.sin(rise)])
    w_nrm = np.array([-w_dir[1], w_dir[0]])
    corner_x = float(upper[-1, 0])
    reach = (corner_x + wing_len * w_dir[0] - lid_lo[-1, 0]) / max(w_dir[0], 1e-6)
    tip = lid_lo[-1] + w_dir * reach + w_nrm * 0.30 * th_out
    sgm = np.linspace(0.0, 1.0, 9)[1:]
    # both wing edges leave along the lid's own direction and swing up into the tip
    # (quadratic Bezier), so band and wing read as one stroke
    lid_dir = common.unit(np.append(lid[-1] - lid[-4], 0.0))[:2]

    def swing(p0: np.ndarray, lead: float) -> np.ndarray:
        ctrl = p0 + lid_dir * lead
        return ((1.0 - sgm) ** 2)[:, None] * p0 + (2.0 * (1.0 - sgm) * sgm)[:, None] * ctrl + (sgm ** 2)[:, None] * tip

    wing_lo = swing(lid_lo[-1], 0.55 * reach)
    wing_hi = swing(lid_hi[-1], 0.35 * reach)
    lo = np.concatenate([lid_lo, wing_lo], axis=0)
    hi = np.concatenate([lid_hi, wing_hi], axis=0)
    # resample both edges with the same parameter (arc length of the mid line)
    mid = 0.5 * (lo + hi)
    cum = cv.cumulative_length(np.concatenate([mid, np.zeros((len(mid), 1))], axis=1))
    g = np.linspace(0.0, cum[-1], n)
    lo = np.stack([np.interp(g, cum, lo[:, 0]), np.interp(g, cum, lo[:, 1])], axis=1)
    hi = np.stack([np.interp(g, cum, hi[:, 0]), np.interp(g, cum, hi[:, 1])], axis=1)
    return lo, hi


def lower_line_edges(bp, curves: dict) -> dict[str, tuple[np.ndarray, np.ndarray]]:
    """Inner / outer edge pairs of the outer bracket (navy) and of the lower-lid hairline.

    The bracket starts under the lash band, runs round the blunt outer end of
    the opening and fades into the hairline that follows the lower lid.
    """
    e = bp.EYE
    upper, lower, t = curves["upper"], curves["lower"], curves["t"]
    t_w = float(e.get("lash_wing_start", 0.85))
    bar_t = 1.0 - 2.0 * float(e["lash_outer_bar_length"])       # lid parameter where the bracket ends
    bw = float(e["lash_outer_bar_thickness"])
    lw = float(e["lower_lid_line"])
    centre = np.array([0.0, -0.001])

    def strip(pts: np.ndarray, w0: float, w1: float) -> tuple[np.ndarray, np.ndarray]:
        out_dir = pts - centre
        out_dir /= np.maximum(np.linalg.norm(out_dir, axis=1, keepdims=True), 1e-9)
        wid = np.linspace(w0, w1, len(pts))[:, None]
        return pts - out_dir * 0.35 * wid, pts + out_dir * 0.65 * wid

    bracket = np.concatenate([_on_curve(upper, t, np.linspace(t_w - 0.06, 1.0, 5))[:-1],
                              _on_curve(lower, t, np.linspace(1.0, bar_t, 8))], axis=0)
    hair = _on_curve(lower, t, np.linspace(bar_t, -0.70, 10))
    return {"lash_navy": strip(bracket, 1.3 * bw, 0.6 * bw), "outline_navy": strip(hair, 0.6 * bw, 0.5 * lw)}


def _lower_lines(bp, fr: _Frame, curves: dict) -> dict[str, MeshData]:
    return {role: _band(fr, a, b, _LAYER["line"], skirt=0.0003, mid_rows=0)
            for role, (a, b) in lower_line_edges(bp, curves).items()}


def _eye_left(bp, sc) -> tuple[dict[str, MeshData], dict[str, MeshData], _Frame, dict]:
    fr = _eye_frame(bp, sc)
    curves = eye_curves(bp)
    eye = _iris_parts(bp, fr, curves)
    lo, hi = lash_edges(bp, curves)
    lash = {"lash_navy#band": _band(fr, lo, hi, _LAYER["lash"], dome=0.0005, skirt=0.0004)}
    for role, mesh in _lower_lines(bp, fr, curves).items():
        lash[role + "#line"] = mesh
    return eye, lash, fr, curves


def eye_metrics(bp, sc=None) -> dict[str, float]:
    """Front-view numbers of the left eye as built on the head (meters), for reports and QC."""
    sc = body.field(bp) if sc is None else sc
    fr = _eye_frame(bp, sc)
    c = eye_curves(bp, 129)
    o = fr.lift(c["outline"], 0.0)
    up, lo = fr.lift(c["upper"], 0.0), fr.lift(c["lower"], 0.0)
    xc = 0.5 * (float(o[:, 0].min()) + float(o[:, 0].max()))
    order_u, order_l = np.argsort(up[:, 0]), np.argsort(lo[:, 0])
    z_up = float(np.interp(xc, up[order_u, 0], up[order_u, 2]))
    z_lo = float(np.interp(xc, lo[order_l, 0], lo[order_l, 2]))
    return {
        "opening_width_front": float(np.ptp(o[:, 0])), "opening_bbox_height": float(np.ptp(o[:, 2])),
        "opening_height_at_centre": z_up - z_lo, "opening_depth_span_side": float(np.ptp(o[:, 1])),
        "spacing": 2.0 * xc, "center_height": 0.5 * (float(o[:, 2].min()) + float(o[:, 2].max())),
        "corner_rise": float(up[-1, 2] - up[0, 2]), "plane_scale_u": float(fr.scale_u),
    }


# ---------------------------------------------------------------------------
# nose and mouth
# ---------------------------------------------------------------------------

def _nose(bp, sc) -> MeshData:
    """Tiny rounded inverted triangle (wide soft top, soft point down)."""
    nz = bp.NOSE
    w, h = float(nz["width"]), float(nz["height"])
    ang = np.linspace(0.0, 2.0 * math.pi, 16, endpoint=False)
    x = 0.5 * w * np.cos(ang)
    y = 0.5 * h * np.sin(ang)
    # squash the lower half toward a point: wide at the top, narrow at the bottom
    x = x * np.clip(0.45 + 0.55 * (y / (0.5 * h) + 1.0) * 0.5 * 1.5, 0.3, 1.0)
    fr = _Frame(sc, nz["center"], (0.0, -1.0, 0.12), standoff=0.02)
    return _patch(fr, np.stack([x, y], axis=1), 0.0004, rings=2, skirt=0.0004,
                  dome=float(nz["protrusion"]) * 0.6)


def _mouth_specs(bp, sc) -> list[locks.LockSpec]:
    """Philtrum line plus the two strokes of the cat mouth ("w")."""
    m = bp.MOUTH
    nose = np.asarray(bp.NOSE["center"], dtype=np.float64)
    mc = np.asarray(m["center"], dtype=np.float64)
    half = 0.5 * float(m["width"])
    depth = float(m["curve_depth"])
    lw = float(m["line_width"]) * 1.5

    def on_face(pts: np.ndarray) -> np.ndarray:
        o = np.asarray(pts, dtype=np.float64) + np.array([0.0, -0.03, 0.0])
        hits, ok = sc.raycast(o, (0.0, 1.0, 0.0), max_distance=0.08)
        hits = np.where(ok[:, None], hits, o + np.array([0.0, 0.03, 0.0]))
        return hits + 0.0006 * sc.normal(hits)

    def stroke(name: str, pts: np.ndarray, n: int) -> locks.LockSpec:
        return locks.LockSpec(
            name=name, group="mouth", spine=cv.resample(on_face(pts), n), spine_kind="polyline",
            width=lw, thickness=0.0006, width_profile=[(0.0, 0.8), (0.5, 1.0), (1.0, 0.3)],
            thickness_profile=1.0, up=(0.0, -1.0, 0.0), ridge=0.0, belly=0.5, ring=4, segments=n - 1,
            color_role="mouth_line", bone="head", meta={"floating": True},
        )

    z_top = nose[2] - 0.5 * float(bp.NOSE["height"])
    phil = np.array([[0.0, mc[1], z] for z in np.linspace(z_top, mc[2], 4)])
    u = np.linspace(0.0, 1.0, 9)
    side = np.stack([half * u, np.full_like(u, mc[1]),
                     mc[2] - depth * np.sin(np.pi * u) * (1.0 - 0.35 * u) + 0.0012 * u], axis=1)
    return [stroke("mouth_philtrum", phil, 5)] + common.mirror_pair(stroke("mouth_side", side, 9))


# ---------------------------------------------------------------------------
# parts
# ---------------------------------------------------------------------------

def build(bp, lod: int = 0) -> list[Part]:
    """Eye shells, lash bands, nose and mouth strokes (``lod`` >= 2: nothing,
    the face is texture-only there)."""
    if lod >= 2:
        return []
    sc = body.field(bp)
    parts: list[Part] = []
    eye, lash, fr, curves = _eye_left(bp, sc)
    for key, mesh in eye.items():
        role, _, tag = key.partition("#")
        name = f"eye_{tag or role}"
        for side, m in (("L", mesh), ("R", mirror_mesh_x(mesh))):
            parts.append(Part(name=f"{name}_{side}", group="eye", mesh=m, kind="shell",
                              color_role=role, bone="head"))
    # highlights are NOT mirrored: both sit on the viewer-left (creature-right, -X) side
    hl_left = _highlight(bp, fr, curves, sign=-1.0)
    hl_right = mirror_mesh_x(_highlight(bp, fr, curves, sign=+1.0))
    parts.append(Part("eye_highlight_L", "eye", hl_left, kind="shell", color_role="eye_highlight", bone="head"))
    parts.append(Part("eye_highlight_R", "eye", hl_right, kind="shell", color_role="eye_highlight", bone="head"))
    for key, mesh in lash.items():
        role, _, tag = key.partition("#")
        for side, m in (("L", mesh), ("R", mirror_mesh_x(mesh))):
            parts.append(Part(name=f"lash_{tag}_{role}_{side}", group="lash", mesh=m, kind="shell",
                              color_role=role, bone="head"))
    parts.append(Part("nose", "nose", _nose(bp, sc), kind="shell", color_role="nose", bone="head"))
    parts.extend(common.lock_parts(_mouth_specs(bp, sc), lod))
    return parts
