"""Body fur: chest ruff, shoulder / elbow / haunch tufts and the haunch swirls.

* ``ruff`` - a big fluffy bib of chunky tufts in three shingled tiers on the
  ``ruff_pad`` volume under the chin (``RUFF_TIERS``).
* ``body_tuft`` - a few soft tufts at the shoulders, elbows and haunches
  (``TUFTS``, explicit control points, tips sticking out).
* ``haunch_swirl`` - one small flat spiral on the outer face of each thigh
  (``common.spiral_lock`` on the ``haunch`` volume).

All of them are draped on the fused body surface, so nothing floats and the
body keeps its smooth plush silhouette (no hanging fringes).

``specs(bp, lod=0)`` returns the ``LockSpec`` list, ``build(bp, lod=0)`` the parts.
"""
from __future__ import annotations

import numpy as np

from petforge import locks

from . import body, common
from .common import Part

#: centre the ruff tufts radiate from, and the virtual ellipsoid their paths
#: are laid out on before they are draped onto the real chest surface
RUFF_CENTER = (0.0, -0.036, 0.080)
RUFF_RADII = (0.052, 0.050, 0.046)

#: ruff tiers, top to bottom.  ``lam``: sideways angles of the tufts on the
#: creature's left (0 = centre tuft, the others are mirrored); ``phi``: start
#: and end elevation of a tuft (0 = straight forward, negative = downward);
#: ``fan``: how much the tuft swings outward toward its tip (factor on lam).
RUFF_TIERS: list[dict] = [
    dict(name="ruff_top", lam=(0.0, 30.0, 58.0), phi=(30.0, -10.0), fan=1.10,
         width=0.040, thickness=0.015, tip_lift=0.007),
    dict(name="ruff_mid", lam=(15.0, 44.0), phi=(8.0, -34.0), fan=1.12,
         width=0.040, thickness=0.015, tip_lift=0.008),
    dict(name="ruff_low", lam=(0.0, 27.0), phi=(-14.0, -56.0), fan=1.15,
         width=0.038, thickness=0.014, tip_lift=0.009),
]

#: small body tufts: explicit control points on the creature's left
TUFTS: list[dict] = [
    dict(name="shoulder_tuft", path=[(0.040, -0.034, 0.096), (0.054, -0.022, 0.088), (0.064, -0.008, 0.078),
                                     (0.070, 0.006, 0.068)], width=0.028, thickness=0.010, bone="chest"),
    dict(name="elbow_tuft", path=[(0.036, -0.032, 0.054), (0.043, -0.022, 0.046), (0.047, -0.012, 0.038),
                                  (0.048, -0.004, 0.030)], width=0.018, thickness=0.007, bone="foreleg"),
    dict(name="haunch_tuft_high", path=[(0.050, 0.030, 0.068), (0.064, 0.046, 0.066), (0.072, 0.060, 0.060),
                                        (0.074, 0.072, 0.052)], width=0.024, thickness=0.009, bone="thigh",
         back="light_blue"),
    dict(name="haunch_tuft_low", path=[(0.056, 0.038, 0.050), (0.068, 0.052, 0.042), (0.074, 0.064, 0.032),
                                       (0.074, 0.074, 0.022)], width=0.024, thickness=0.009, bone="thigh",
         back="light_blue"),
]

#: haunch swirl: counter-clockwise seen from the creature's left
HAUNCH_SWIRL = dict(lobe="haunch", axis=(1.0, -0.1, 0.1), psi_start=150.0, turns=1.9, alpha_start=74.0,
                    decay=0.38, max_width=0.022, thickness_ratio=0.40)

_TUFT_PROFILE = locks.leaf_profile(root=0.72, peak=0.30, tip_power=0.9)


def ruff_specs(bp, lod: int = 0) -> list[locks.LockSpec]:
    """Chest ruff tufts (centre tufts single, the rest as mirrored pairs)."""
    sc = body.field(bp)
    out: list[locks.LockSpec] = []
    for tier in RUFF_TIERS:
        p0, p1 = tier["phi"]
        for i, lam in enumerate(tier["lam"]):
            phis = np.linspace(p0, p1, 4)
            lams = lam * np.linspace(1.0, tier["fan"], 4)
            ctrl = common.lobe_path(RUFF_CENTER, RUFF_RADII, list(zip(phis, lams)))
            spec = common.draped_lock(
                f"{tier['name']}_{i}", ctrl, sc, width=tier["width"], thickness=tier["thickness"],
                offset=0.003, tip_lift=tier["tip_lift"], lift_start=0.45, width_profile=_TUFT_PROFILE,
                ridge=0.15, belly=0.25, edge=1.2, group="ruff", color_role="fur_white",
                bone="chest", meta={"color_back": "fur_shade"},
            )
            out.extend([spec] if lam == 0.0 else common.mirror_pair(spec))
    return out


def tuft_specs(bp, lod: int = 0) -> list[locks.LockSpec]:
    """Shoulder, elbow and haunch tufts."""
    sc = body.field(bp)
    out: list[locks.LockSpec] = []
    for t in TUFTS:
        spec = common.draped_lock(
            t["name"], np.asarray(t["path"]), sc, width=t["width"], thickness=t["thickness"],
            offset=0.002, free=True, width_profile=_TUFT_PROFILE, ridge=0.2, belly=0.3, edge=1.3,
            group="body_tuft", color_role="fur_white", bone=t["bone"],
            meta={"color_back": t.get("back", "fur_shade")},
        )
        out.extend(common.mirror_pair(spec))
    return out


def swirl_specs(bp, lod: int = 0) -> list[locks.LockSpec]:
    """The two haunch swirls."""
    sc = body.field(bp)
    h = HAUNCH_SWIRL
    vol = next(v for v in bp.BODY_VOLUMES if v.name == h["lobe"])
    spec = common.spiral_lock(
        "haunch_swirl", sc, vol.center, vol.radii, h["axis"], psi_start_deg=h["psi_start"],
        turns=h["turns"], alpha_start_deg=h["alpha_start"], decay=h["decay"], max_width=h["max_width"],
        thickness_ratio=h["thickness_ratio"], clockwise=False, center_lift=0.002, root_depth=0.004,
        group="haunch_swirl", color_role="fur_white", bone="thigh", segments=40,
        meta={"color_back": "light_blue"},
    )
    return common.mirror_pair(spec)


def specs(bp, lod: int = 0) -> list[locks.LockSpec]:
    """All body fur specs."""
    return ruff_specs(bp, lod) + tuft_specs(bp, lod) + swirl_specs(bp, lod)


def build(bp, lod: int = 0) -> list[Part]:
    """Chest ruff, body tufts and haunch swirl parts."""
    return common.lock_parts(specs(bp, lod), lod)
