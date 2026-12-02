"""Wind ribbons: broad, paper-thin, translucent crescents around the tail cloud.

Built with the lock generator in ribbon mode.  Every ribbon is an open arc
(never a full ring, never a straight spear), widest in the middle and pointed
at both ends.  Two kinds (``RIBBONS[i]["kind"]``):

``"hug"``   the arc lies about 1 cm above the fused body along its whole
            length and follows the flow of the tail swirls (rising at the
            front, over the top, breaking down at the rear); the pointed ends
            lift a little more;
``"free"``  a tall crescent that leaves the cloud, rises above it and hooks
            inward at the top; its control points are only pushed out of the
            body where they come closer than ``clearance``.

The broad face follows the body normal (hug) or looks away from the middle of
the tail (free), so the blade is seen broad-side from outside; ``twist_deg``
adds a slow roll from end to end.

Group: ``ribbon``.  ``specs(bp, lod=0)`` / ``build(bp, lod=0)``.
"""
from __future__ import annotations

import math

import numpy as np

from petforge import locks

from . import body, common
from .common import Part

#: middle of the tail mass (free ribbons turn their broad face away from it)
SWIRL_CENTER = (0.0, 0.130, 0.140)

#: extra clearance of the pointed ends of a hugging ribbon (meters)
END_LIFT = 0.008

RIBBONS: list[dict] = [
    dict(name="ribbon_tall_L", kind="free", bone="wind_a", width=0.038, clearance=0.012, twist_deg=30.0,
         path=[(0.082, 0.056, 0.090), (0.106, 0.030, 0.150), (0.104, 0.022, 0.214), (0.082, 0.034, 0.268),
               (0.058, 0.054, 0.298), (0.044, 0.076, 0.297)],
         note="hero ribbon: rises between head and tail on the left, hooks inward over the plume"),
    dict(name="ribbon_tall_R", kind="free", bone="wind_f", width=0.032, clearance=0.012, twist_deg=-30.0,
         path=[(-0.096, 0.090, 0.140), (-0.108, 0.062, 0.190), (-0.098, 0.056, 0.236), (-0.072, 0.072, 0.270),
               (-0.050, 0.094, 0.276)],
         note="shorter right-side partner of the tall crescent"),
    dict(name="ribbon_crest", kind="free", bone="wind_b", width=0.030, clearance=0.012, twist_deg=25.0,
         path=[(-0.058, 0.226, 0.186), (-0.046, 0.250, 0.232), (-0.028, 0.250, 0.268), (-0.012, 0.230, 0.286),
               (-0.004, 0.206, 0.284)],
         note="tall crescent rising behind the rear-top petals, hooking forward over the top"),
    dict(name="ribbon_mid_L", kind="hug", bone="wind_b", width=0.032, clearance=0.011, twist_deg=20.0,
         path=[(0.094, 0.096, 0.128), (0.094, 0.112, 0.206), (0.078, 0.160, 0.248), (0.080, 0.212, 0.214),
               (0.078, 0.238, 0.162)],
         note="arc over the upper left swirl: up at the front, over the top, down at the rear"),
    dict(name="ribbon_low_L", kind="hug", bone="wind_d", width=0.030, clearance=0.011, twist_deg=-20.0,
         path=[(0.098, 0.074, 0.060), (0.112, 0.106, 0.112), (0.112, 0.160, 0.126), (0.104, 0.212, 0.096),
               (0.084, 0.246, 0.050)],
         note="arc over the lower left swirl, through the valley between the two swirls"),
    dict(name="ribbon_mid_R", kind="hug", bone="wind_c", width=0.034, clearance=0.011, twist_deg=-25.0,
         path=[(-0.096, 0.072, 0.118), (-0.112, 0.124, 0.124), (-0.108, 0.192, 0.142), (-0.078, 0.240, 0.184),
               (-0.036, 0.250, 0.226)],
         note="right side: from the front through the valley, rising around the rear corner"),
    dict(name="ribbon_low_wrap", kind="hug", bone="wind_d", width=0.032, clearance=0.011, twist_deg=20.0,
         path=[(0.060, 0.240, 0.060), (0.020, 0.262, 0.034), (-0.040, 0.258, 0.038), (-0.088, 0.218, 0.064),
               (-0.106, 0.170, 0.050)],
         note="low sweep around the back of the tail base (a third of a turn)"),
    dict(name="ribbon_front_R", kind="hug", bone="wind_e", width=0.028, clearance=0.012, twist_deg=-30.0,
         path=[(-0.034, -0.088, 0.086), (-0.082, -0.070, 0.070), (-0.106, -0.016, 0.058), (-0.104, 0.050, 0.074)],
         note="short arc around the right front of the chest and back along the flank"),
]


def crescent_profile(s):
    """Width profile of a ribbon: pointed at both ends, broad in the middle."""
    s = np.clip(np.asarray(s, dtype=np.float64), 0.0, 1.0)
    return np.sin(math.pi * s) ** 0.75


def specs(bp, lod: int = 0) -> list[locks.LockSpec]:
    """Ribbon lock specs."""
    sc = body.field(bp)
    centre = np.asarray(SWIRL_CENTER, dtype=np.float64)
    normal_hint = common.surface_normal_hint(sc)
    out: list[locks.LockSpec] = []
    for r in RIBBONS:
        path = np.asarray(r["path"], dtype=np.float64)
        if r.get("kind", "hug") == "free":
            spine = common.hug(path, sc, r["clearance"], samples=49, smooth=4, only_inside=True)
            up = locks.away_from(centre)
        else:
            s = np.linspace(0.0, 1.0, 49)
            offset = r["clearance"] + END_LIFT * np.abs(2.0 * s - 1.0) ** 3
            spine = common.hug(path, sc, offset, samples=49, smooth=10)
            up = normal_hint
        out.append(locks.LockSpec(
            name=r["name"], group="ribbon", spine=spine, spine_kind="polyline", width=r["width"],
            thickness=float(bp.DIM["ribbon_thickness"]), width_profile=crescent_profile, ribbon=True,
            up=up, up_mode="track", twist=math.radians(r.get("twist_deg", 0.0)),
            color_role="ribbon", bone=r["bone"], meta={"note": r.get("note", ""), "kind": r.get("kind", "hug")},
        ))
    return out


def build(bp, lod: int = 0) -> list[Part]:
    """Ribbon parts (the LOD rules of the blueprint decide which survive)."""
    return common.lock_parts(specs(bp, lod), lod)
