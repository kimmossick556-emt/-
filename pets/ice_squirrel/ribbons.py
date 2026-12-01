"""Wind ribbons: broad, paper-thin, translucent tapering crescent blades.

Built with the lock generator in ribbon mode.  Each ribbon is an open arc or
S-curve (never a full ring) that hugs the tail / body silhouette: the control
points in ``RIBBONS`` are kept at least ``clearance`` meters off the fused
body surface, and the broad face looks away from the tail axis so the blade
is seen broad-side from outside.

Group: ``ribbon``.  ``specs(bp, lod=0)`` / ``build(bp, lod=0)``.
"""
from __future__ import annotations

import math

import numpy as np

from petforge import curves as cv
from petforge import locks

from . import body, common
from .common import Part

#: axis the ribbons swirl around (through the middle of the tail mass)
SWIRL_CENTER = (0.0, 0.105, 0.135)

RIBBONS: list[dict] = [
    dict(name="ribbon_tall_L", bone="wind_a", width=0.034, clearance=0.014, twist_deg=50.0,
         path=[(0.066, 0.030, 0.088), (0.100, 0.010, 0.146), (0.100, 0.012, 0.212),
               (0.074, 0.032, 0.268), (0.030, 0.056, 0.302)],
         note="hero ribbon: rises between head and tail on the left, hooks inward at the top"),
    dict(name="ribbon_small_L", bone="wind_a", width=0.020, clearance=0.012, twist_deg=40.0,
         path=[(0.090, 0.050, 0.170), (0.098, 0.046, 0.226), (0.078, 0.058, 0.270), (0.046, 0.078, 0.288)],
         note="small sibling crescent just behind the tall one"),
    dict(name="ribbon_mid_L", bone="wind_b", width=0.032, clearance=0.014, twist_deg=-45.0,
         path=[(0.058, -0.034, 0.104), (0.100, 0.026, 0.120), (0.112, 0.104, 0.112),
               (0.098, 0.186, 0.134), (0.052, 0.244, 0.178)],
         note="band wrapping the left side between the upper and lower curls"),
    dict(name="ribbon_mid_R", bone="wind_c", width=0.028, clearance=0.014, twist_deg=45.0,
         path=[(-0.056, -0.022, 0.114), (-0.104, 0.040, 0.098), (-0.112, 0.122, 0.112),
               (-0.092, 0.200, 0.104), (-0.040, 0.250, 0.130)]),
    dict(name="ribbon_low_wrap", bone="wind_d", width=0.030, clearance=0.014, twist_deg=30.0,
         path=[(0.086, 0.036, 0.046), (0.112, 0.110, 0.030), (0.092, 0.200, 0.030),
               (0.024, 0.266, 0.030), (-0.052, 0.256, 0.056)],
         note="low sweep from the left haunch around the back of the tail"),
    dict(name="ribbon_front_R", bone="wind_e", width=0.026, clearance=0.012, twist_deg=-40.0,
         path=[(-0.028, -0.092, 0.088), (-0.082, -0.074, 0.068), (-0.108, -0.016, 0.056),
               (-0.106, 0.056, 0.070)],
         note="arc around the right front of the chest and back along the flank"),
    dict(name="ribbon_tall_R", bone="wind_f", width=0.026, clearance=0.014, twist_deg=-45.0,
         path=[(-0.084, 0.050, 0.130), (-0.104, 0.030, 0.186), (-0.092, 0.040, 0.242),
               (-0.056, 0.064, 0.284)],
         note="shorter right-side partner of the tall crescent"),
]


def specs(bp, lod: int = 0) -> list[locks.LockSpec]:
    """Ribbon lock specs."""
    sc = body.field(bp)
    centre = np.asarray(SWIRL_CENTER, dtype=np.float64)
    out: list[locks.LockSpec] = []
    for r in RIBBONS:
        spine = common.hug(np.asarray(r["path"], dtype=np.float64), sc, r["clearance"], samples=49,
                           smooth=3, only_inside=True)
        out.append(locks.LockSpec(
            name=r["name"], group="ribbon", spine=spine, spine_kind="polyline", width=r["width"],
            thickness=float(bp.DIM["ribbon_thickness"]), width_profile="blade", ribbon=True,
            up=locks.away_from(centre), up_mode="track", twist=math.radians(r.get("twist_deg", 0.0)),
            color_role="ribbon", bone=r["bone"], meta={"note": r.get("note", "")},
        ))
    return out


def build(bp, lod: int = 0) -> list[Part]:
    """Ribbon parts (the LOD rules of the blueprint decide which survive)."""
    return common.lock_parts(specs(bp, lod), lod)
