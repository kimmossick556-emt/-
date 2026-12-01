"""Tail: spiral curl plumes and broad layered locks over the fused tail core.

Structure (big to small)
------------------------
1. Core (part of the fused base body, ``blueprint.BODY_VOLUMES`` group
   ``tail``): a stem, the tall front ``tail_plume`` (its head-facing side is the
   dark rune face), two lower side balls ``tail_lobe_low``, two upper side
   balls ``tail_lobe_up`` and ``tail_ball_back``.
2. ``tail_curl`` group - five fat plumes, each winding into a flat spiral curl
   on the outer face of one ball (``common.spiral_lock``): upper L/R, lower
   L/R and one on the back.  Side curls roll backward like a breaking wave
   (clockwise seen from the creature's left); the back curl is clockwise seen
   from behind.
3. ``tail_lock`` group - broad flat leaf locks draped over the core like big
   feathers (``common.draped_lock``): arcs over the top of the plume, a blue
   fan on the head-facing front, sweeps between and below the balls.

The tables below hold the art parameters; all angles are in degrees.  Paths
are given in lobe coordinates ``(phi, lam[, radius scale])`` - see
``common.polar_dir``: phi 0 = front, 90 = top, 180 = back; lam = toward +X.

``specs(bp, lod=0)`` returns the ``LockSpec`` list, ``build(bp, lod=0)`` the parts.
"""
from __future__ import annotations

from typing import Optional

import numpy as np

from petforge import locks

from . import body, common
from .common import Part

# ---------------------------------------------------------------------------
# art parameters
# ---------------------------------------------------------------------------

#: spiral curls.  ``side`` "L": built on the left; "R": built on the left with
#: these numbers and mirrored (so the two sides are deliberately not identical).
CURLS: list[dict] = [
    dict(name="tail_curl_upper_L", lobe="tail_lobe_up", side="L", axis=(1.0, -0.20, 0.08),
         psi_start=15.0, turns=2.05, alpha_start=72.0, decay=0.36, max_width=0.046,
         lead=("tail_plume", [(60, 66), (98, 70), (130, 64, 1.02)]),
         front="fur_white", back="deep_blue", bone="tail_upper"),
    dict(name="tail_curl_upper_R", lobe="tail_lobe_up", side="R", axis=(1.0, -0.14, 0.04),
         psi_start=28.0, turns=1.95, alpha_start=70.0, decay=0.37, max_width=0.044,
         lead=("tail_plume", [(66, 64), (102, 70), (132, 62, 1.02)]),
         front="fur_white", back="deep_blue", bone="tail_upper"),
    dict(name="tail_curl_lower_L", lobe="tail_lobe_low", side="L", axis=(1.0, -0.16, 0.04),
         psi_start=-55.0, turns=2.25, alpha_start=78.0, decay=0.36, max_width=0.050,
         front="fur_white", back="mid_blue", bone="tail_lower"),
    dict(name="tail_curl_lower_R", lobe="tail_lobe_low", side="R", axis=(1.0, -0.10, 0.08),
         psi_start=-40.0, turns=2.15, alpha_start=76.0, decay=0.37, max_width=0.048,
         front="fur_white", back="mid_blue", bone="tail_lower"),
    dict(name="tail_curl_back", lobe="tail_ball_back", side="C", axis=(0.0, 1.0, 0.16),
         psi_start=-75.0, turns=2.2, alpha_start=76.0, decay=0.36, max_width=0.048,
         front="fur_white", back="light_blue", bone="tail_lower"),
]

#: draped leaf locks.  ``path`` is in lobe coordinates of ``lobe`` (or explicit
#: xyz points when ``lobe`` is None).  ``side`` "LR" = mirrored pair, "C" = centre.
BANDS: list[dict] = [
    # ---- arcs over the top of the dome: white outer faces, tips flick up/back
    dict(name="tail_top_C", lobe="tail_plume", side="C", path=[(38, 0), (70, 0), (100, 0), (124, 0, 1.03)],
         width=0.054, thickness=0.014, tip_lift=0.024, front="fur_white", back="deep_blue", bone="tail_upper"),
    dict(name="tail_top_a", lobe="tail_plume", side="LR", path=[(32, 22), (66, 25), (98, 26), (122, 22, 1.03)],
         width=0.050, thickness=0.013, tip_lift=0.020, offset=0.004, front="light_blue", back="deep_blue",
         bone="tail_upper"),
    dict(name="tail_top_b", lobe="tail_plume", side="LR", path=[(26, 44), (60, 48), (92, 50), (118, 44, 1.03)],
         width=0.046, thickness=0.012, tip_lift=0.018, front="fur_white", back="deep_blue", bone="tail_upper"),
    # ---- petals up the back of the dome (the "flower" seen from behind)
    dict(name="tail_petal_C", lobe="tail_plume", side="C", path=[(200, 0), (176, 0), (152, 0), (130, 0, 1.04)],
         width=0.052, thickness=0.013, tip_lift=0.018, front="mid_blue", back="deep_blue",
         tip="fur_white", tip_start=0.66, bone="tail_upper"),
    dict(name="tail_petal_a", lobe="tail_plume", side="LR", path=[(198, 36), (174, 40), (150, 40), (130, 36, 1.04)],
         width=0.048, thickness=0.012, tip_lift=0.018, offset=0.004, front="light_blue", back="deep_blue",
         tip="fur_white", tip_start=0.7, bone="tail_upper"),
    # ---- head-facing fan on the front of the dome: dark inner faces, white tips
    dict(name="tail_front_a", lobe="tail_plume", side="LR", path=[(-14, 22), (12, 28), (38, 38), (60, 50, 1.04)],
         width=0.040, thickness=0.010, tip_lift=0.014, front="deep_blue", back="fur_white",
         tip="fur_white", tip_start=0.8, bone="tail_upper"),
    dict(name="tail_front_b", lobe="tail_plume", side="LR", path=[(-30, 48), (-6, 58), (18, 72), (36, 86, 1.05)],
         width=0.036, thickness=0.010, tip_lift=0.016, front="mid_blue", back="fur_white",
         tip="fur_white", tip_start=0.8, bone="tail_upper"),
    # ---- sweeps between the upper and lower balls, tips out the back
    dict(name="tail_mid", lobe=None, side="LR",
         path=[(0.052, 0.080, 0.112), (0.084, 0.120, 0.116), (0.084, 0.168, 0.120), (0.064, 0.216, 0.134)],
         width=0.040, thickness=0.011, tip_lift=0.016, front="fur_white", back="mid_blue", bone="tail_lower"),
    # ---- ground sweeps of the lower balls
    dict(name="tail_low", lobe="tail_lobe_low", side="LR", path=[(140, 52), (176, 44), (204, 30), (222, 14, 1.12)],
         width=0.042, thickness=0.012, tip_lift=0.012, front="fur_white", back="light_blue", bone="tail_lower"),
    # ---- back: pointed tail tip on the ground and two leaves beside the back ball
    dict(name="tail_low_C", lobe=None, side="C",
         path=[(0.0, 0.186, 0.066), (0.0, 0.222, 0.038), (0.004, 0.246, 0.018), (0.010, 0.262, 0.012)],
         width=0.048, thickness=0.013, tip_lift=0.0, front="fur_white", back="light_blue", bone="tail_lower"),
    dict(name="tail_back", lobe="tail_ball_back", side="LR", path=[(120, 50), (158, 58), (196, 52), (226, 36, 1.10)],
         width=0.038, thickness=0.011, tip_lift=0.014, front="light_blue", back="mid_blue", bone="tail_lower"),
]

#: minimum lengthwise spans of a curl at LOD0 so the LOD span scaling
#: (100 / 60 / 35 / 20 %) never drops below about 6 spans per turn
_CURL_SEGMENTS = (64, 64, 64, 64)


def lobe(bp, name: str) -> tuple[np.ndarray, np.ndarray]:
    """Centre and radii of an ellipsoid body volume (the +X copy)."""
    for v in bp.BODY_VOLUMES:
        if v.name == name:
            return np.asarray(v.center, dtype=np.float64), np.asarray(v.radii, dtype=np.float64)
    raise KeyError(name)


def _finish(spec: locks.LockSpec, side: str) -> list[locks.LockSpec]:
    """Name / mirror a spec that was modelled on the left or on the centre line."""
    if side == "LR":
        return common.mirror_pair(spec)
    if side == "R":
        return [locks.mirror_spec(spec, name=spec.name).replace(meta={**spec.meta, "side": "R"})]
    return [spec.replace(meta={**spec.meta, "side": side})]


def curl_specs(bp, lod: int = 0) -> list[locks.LockSpec]:
    """The five spiral curl plumes."""
    sc = body.field(bp)
    out: list[locks.LockSpec] = []
    for c in CURLS:
        center, radii = lobe(bp, c["lobe"])
        lead = None
        if c.get("lead"):
            l_name, l_path = c["lead"]
            lead = common.lobe_path(*lobe(bp, l_name), l_path)
        spec = common.spiral_lock(
            c["name"], sc, center, radii, c["axis"], psi_start_deg=c["psi_start"], turns=c["turns"],
            alpha_start_deg=c["alpha_start"], decay=c["decay"], max_width=c["max_width"],
            fill=c.get("fill", 0.92), thickness_ratio=c.get("thickness_ratio", 0.42),
            center_lift=c.get("center_lift", 0.003), lead=lead,
            group="tail_curl", color_role=c["front"], bone=c["bone"], segments=_CURL_SEGMENTS[lod],
            meta={"color_back": c["back"]},
        )
        out.extend(_finish(spec, c["side"]))
    return out


def band_specs(bp, lod: int = 0) -> list[locks.LockSpec]:
    """The draped leaf locks."""
    sc = body.field(bp)
    out: list[locks.LockSpec] = []
    for b in BANDS:
        if b["lobe"] is None:
            ctrl = np.asarray(b["path"], dtype=np.float64)
        else:
            ctrl = common.lobe_path(*lobe(bp, b["lobe"]), b["path"])
        meta = {"color_back": b["back"]}
        if b.get("tip"):
            meta.update({"color_tip": b["tip"], "tip_start": b.get("tip_start", 0.8)})
        spec = common.draped_lock(
            b["name"], ctrl, sc, width=b["width"], thickness=b["thickness"],
            offset=b.get("offset", 0.0025), tip_lift=b.get("tip_lift", 0.0),
            lift_start=b.get("lift_start", 0.55), width_profile=b.get("profile", "leaf"),
            ridge=0.3, belly=0.3, edge=1.4, group="tail_lock", color_role=b["front"],
            bone=b["bone"], meta=meta,
        )
        out.extend(_finish(spec, b["side"]))
    return out


def specs(bp, lod: int = 0) -> list[locks.LockSpec]:
    """All tail lock specs: curls first, then the leaf locks."""
    return curl_specs(bp, lod) + band_specs(bp, lod)


def build(bp, lod: int = 0) -> list[Part]:
    """Tail curl and tail lock parts."""
    return common.lock_parts(specs(bp, lod), lod)
