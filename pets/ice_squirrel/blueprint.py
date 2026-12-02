"""Ice squirrel / wind spirit - numeric blueprint (single source of truth).

Pure data plus a few small numpy helpers.  No Blender import.  Everything a
modeler needs to block the creature out lives here: dimensions, anchors, base
body volumes (for SDF blending), hero lock definitions (ears, crest, cheek
fluff, ruff, tufts, tail, wind ribbons), rune placements, palette and
triangle budgets.  The written art direction is in ``ART_BIBLE.md``.

Conventions
-----------
* Units: meters.  Z up, the creature faces -Y, its LEFT side is +X.
* Feet rest on Z = 0, the origin is on the ground under the body centre.
* ``HEIGHT`` = 0.28 m = ground to the tips of the ear sickles.
* Symmetric parts are defined once for the +X (left) side with
  ``mirror=True``; :func:`expand_locks` / :func:`expand_volumes` create the
  ``_L`` / ``_R`` instances.  The tail is defined explicitly per side because
  it is not symmetric.
* BIND POSE = "paws-down sit" (all four paws on the ground, compact body), the
  pose of the orthographic sheets.  The hero pose of the concept (forepaws
  lifted in front of the chest) is an animation pose, see ``POSES``.

Lock semantics (compatible with ``petforge.locks.LockSpec``)
------------------------------------------------------------
* ``spine``: control points, root first.  The curve is a centripetal
  Catmull-Rom spline through all points.
* ``width`` / ``thickness``: maximum full width / thickness of the lens-shaped
  cross-section.  ``profile`` names the width falloff along the lock.
* ``up``: normal of the broad (visible) face at the root; the frame is then
  rotation-minimizing along the spine.  The width direction is ``T x up``.
* ``curl``: optional spiral appended tangent-continuously after the last
  control point.  It winds counter-clockwise when seen from the tip of
  ``plane_normal`` (right-hand rule) and shrinks from ``start_radius`` to
  ``end_radius`` over ``turns`` revolutions.  ``lift`` pushes the spiral centre
  out along ``plane_normal`` flipped toward ``up`` (shallow snail-shell cone).
* ``color_front`` / ``color_back``: palette roles of the broad outer face and
  of the underside.

Run ``python3 pets/ice_squirrel/blueprint.py`` to print the key proportions.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field, replace
from typing import Iterable, Optional, Sequence

import numpy as np

Vec3 = tuple[float, float, float]

# ---------------------------------------------------------------------------
# 1. scale and overall dimensions (meters)
# ---------------------------------------------------------------------------

#: Blueprint units per meter.  All numbers in this file are already meters.
SCALE: float = 1.0
#: Ground to the tips of the ear sickles (design sheet: "about 25-30 cm").
HEIGHT: float = 0.280

#: Proportion table.  Every value is in meters, bind pose.
DIM: dict[str, float] = {
    # --- overall -----------------------------------------------------------
    "height_ear_tips": 0.280,       # ear sickle tips (definition of scale)
    "height_ear_feathers": 0.265,   # tallest regular ear feather (blade / first fan feather)
    "height_crest": 0.258,          # centre crest flame tip
    "height_tail_core": 0.272,      # top of the fused tail volume
    "height_tail_locks": 0.292,     # flame tip of the top tail lock
    "height_ribbon_tips": 0.304,    # tallest wind ribbon crescent
    "length_nose_to_tail_core": 0.311,
    "length_nose_to_tail_tips": 0.334,
    "width_tail_core": 0.168,
    "width_with_ribbons": 0.250,
    # --- head --------------------------------------------------------------
    "skull_width": 0.128,           # widest at cheek level, no fluff
    "skull_height": 0.105,          # chin to skull top
    "skull_depth": 0.108,           # nose to occiput (0.092 without muzzle)
    "chin_height": 0.0975,          # ground to chin
    "skull_top_height": 0.2025,
    "cheek_fluff_span": 0.194,      # fused cheek tuft tip to tuft tip (art direction: 0.185-0.20; mane 0.205)
    "ear_span": 0.211,              # outermost ear feather tips
    "ear_main_length": 0.094,       # root to tip of the tallest feather
    "ear_sickle_length": 0.115,
    "crest_height_above_skull": 0.056,
    # --- face --------------------------------------------------------------
    "eye_spacing": 0.060,           # centre to centre
    "eye_width": 0.034,             # inner corner to outer corner (no wing)
    "eye_height": 0.026,            # default opening (front-view bounding box)
    "eye_center_height": 0.133,
    "iris_width": 0.0262,
    "iris_height": 0.0286,
    "nose_width": 0.0070,
    "nose_height": 0.0045,
    "nose_center_height": 0.1175,
    "mouth_width": 0.015,
    "mouth_height_z": 0.1090,
    # --- body --------------------------------------------------------------
    "torso_width": 0.114,           # trunk without haunches
    "hip_width": 0.132,             # across the haunches
    "torso_length": 0.128,          # chest front (no ruff) to rump
    "body_length_with_ruff": 0.145,
    "belly_clearance": 0.010,
    "ruff_width": 0.115,
    "ruff_height": 0.058,           # chin down to the lowest ruff tip
    "ruff_protrusion": 0.020,       # in front of the chest volume
    "foreleg_length": 0.050,        # shoulder to wrist (hidden mostly by fur)
    "foreleg_visible": 0.040,       # below the ruff
    "foreleg_thickness": 0.034,
    "forepaw_width": 0.028,
    "forepaw_length": 0.033,
    "forepaw_height": 0.019,
    "hindpaw_width": 0.029,
    "hindpaw_length": 0.039,
    "hindpaw_height": 0.019,
    "haunch_diameter": 0.070,
    "haunch_swirl_diameter": 0.045,
    # --- tail --------------------------------------------------------------
    "tail_root_height": 0.050,
    "tail_length_behind_rump": 0.155,   # rump (y=0.058) to tail core back
    "tail_upper_lobe_width": 0.140,
    "tail_lower_lobe_width": 0.168,
    "tail_curl_upper_diameter": 0.104,
    "tail_curl_lower_diameter": 0.104,
    "tail_curl_back_diameter": 0.100,
    # --- extras ------------------------------------------------------------
    "ribbon_width_max": 0.028,
    "ribbon_thickness": 0.0015,
    "rune_ear_size": 0.021,
    "rune_tail_size": 0.040,
}

#: Fractions of HEIGHT measured in the reference panels (pixel measurements
#: divided by the ground-to-ear-sickle height of the same panel).  Used by
#: :func:`check_against_reference`.  ``None`` = not measurable in that panel.
#: Columns: REF1 sheet, REF2 model sheet, chosen blueprint value.
REFERENCE_RATIOS: dict[str, tuple[Optional[float], Optional[float], float]] = {
    "chin_height":        (0.35, 0.37, 0.348),   # R1 front 0.28 / left 0.42; R2 front 0.38 / left 0.36
    "skull_height":       (0.40, 0.365, 0.375),  # R1 62/152, 60/152; R2 70/197, 70/186
    "skull_width":        (0.51, 0.40, 0.457),   # R1 78/152; R2 78/197
    "cheek_fluff_span":   (0.63, 0.47, 0.586),   # R1 96/152; R2 92/197
    "skull_depth":        (0.36, 0.30, 0.386),   # R1 55/152; R2 55/186 (nose to occiput)
    "eye_spacing":        (0.224, 0.198, 0.207), # R1 34/152; R2 39/197
    "eye_width":          (0.13, 0.112, 0.121),  # R1 20/152; R2 22/197
    "eye_center_height":  (0.42, 0.487, 0.468),  # R1 64/152; R2 96/197
    "ear_span":           (None, 0.74, 0.771),   # R2 146/197
    "height_tail_locks":  (1.03, 1.03, 1.036),   # R1 157/152; R2 192/186 (side views, lock tips)
    "height_tail_core":   (0.92, 0.965, 0.971),  # R1 front 140/152; R2 front 190/197 (dome behind the crest)
    "length_nose_to_tail_tips": (1.09, 1.22, 1.19),  # R1 left 166/152; R2 right 217/178 (R2 left 1.53 = outlier)
    "tail_curl_upper_diameter": (0.36, 0.34, 0.371), # whole spiral lobe: R1 ~55/152, R2 ~63/186 (inner whorl 0.26-0.30)
    "ruff_width":         (None, 0.345, 0.379),  # R2 68/197
    "foreleg_thickness":  (None, 0.117, 0.121),  # R2 23/197
}

# ---------------------------------------------------------------------------
# 2. anchors (meters).  Paired anchors are given for the LEFT (+X) side.
# ---------------------------------------------------------------------------

ANCHORS: dict[str, Vec3] = {
    "ground": (0.0, 0.0, 0.0),
    "head_center": (0.0, -0.038, 0.147),
    "skull_top": (0.0, -0.038, 0.200),
    "occiput": (0.0, 0.016, 0.150),
    "chin": (0.0, -0.070, 0.100),
    "nose": (0.0, -0.0945, 0.118),
    "mouth": (0.0, -0.0925, 0.110),
    "brow_center": (0.0, -0.087, 0.170),      # lower point of the forehead blaze
    "crest_line_front": (0.0, -0.058, 0.196),  # crest roots run from here ...
    "crest_line_back": (0.0, -0.018, 0.197),   # ... back to here
    "neck": (0.0, -0.030, 0.104),              # head / chest joint (no visible neck)
    "chest": (0.0, -0.030, 0.076),
    "ruff_root": (0.0, -0.064, 0.100),
    "spine_mid": (0.0, 0.000, 0.066),
    "hips": (0.0, 0.026, 0.048),
    "tail_root": (0.0, 0.050, 0.050),
    "tail_upper_center": (0.0, 0.102, 0.196),
    "tail_lower_center": (0.0, 0.122, 0.075),
    "tail_top": (0.0, 0.102, 0.272),
    # paired (left side)
    "eye_L": (0.030, -0.085, 0.133),
    "cheek_L": (0.062, -0.050, 0.118),
    "ear_root_L": (0.052, -0.024, 0.190),
    "ear_tip_L": (0.064, 0.000, 0.258),
    "ear_sickle_tip_L": (0.040, 0.018, 0.280),
    "shoulder_L": (0.030, -0.042, 0.066),
    "elbow_L": (0.030, -0.043, 0.043),
    "wrist_L": (0.030, -0.044, 0.018),
    "forepaw_L": (0.030, -0.049, 0.0100),
    "hip_L": (0.041, 0.020, 0.046),
    "knee_L": (0.048, -0.002, 0.036),
    "ankle_L": (0.052, 0.004, 0.014),
    "hindpaw_L": (0.054, -0.002, 0.0100),
    "haunch_swirl_L": (0.067, 0.020, 0.048),
}

# ---------------------------------------------------------------------------
# 3. base body volumes (smooth-blended SDF primitives)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Volume:
    """One SDF primitive of the fused plush base body.

    kind "ellipsoid": ``center``, ``radii`` (and optional ``rot_deg`` XYZ Euler).
    kind "capsule":   ``p0``, ``p1`` with end radii ``r0``, ``r1`` (round cone).
    ``blend`` is the smooth-union radius (meters) to use when this primitive is
    merged into the body.  ``mirror=True`` means: defined for +X, also build
    the X-mirrored copy.
    """

    name: str
    kind: str
    group: str
    center: Optional[Vec3] = None
    radii: Optional[Vec3] = None
    rot_deg: Vec3 = (0.0, 0.0, 0.0)
    p0: Optional[Vec3] = None
    p1: Optional[Vec3] = None
    r0: float = 0.0
    r1: float = 0.0
    blend: float = 0.012
    mirror: bool = False
    note: str = ""
    pair_blend: Optional[float] = None   # blend between the two mirrored copies (None = blend)


def _ell(name: str, group: str, center: Vec3, radii: Vec3, blend: float = 0.012,
         mirror: bool = False, note: str = "", pair_blend: Optional[float] = None) -> Volume:
    return Volume(name, "ellipsoid", group, center=center, radii=radii, blend=blend,
                  mirror=mirror, note=note, pair_blend=pair_blend)


def _cap(name: str, group: str, p0: Vec3, p1: Vec3, r0: float, r1: float,
         blend: float = 0.012, mirror: bool = False, note: str = "",
         pair_blend: Optional[float] = None) -> Volume:
    return Volume(name, "capsule", group, p0=p0, p1=p1, r0=r0, r1=r1, blend=blend,
                  mirror=mirror, note=note, pair_blend=pair_blend)


BODY_VOLUMES: list[Volume] = [
    # --- head: wide soft "mochi" - widest at cheek level, flat-ish face ------
    _ell("skull", "head", (0.0, -0.038, 0.147), (0.060, 0.054, 0.053), 0.014,
         note="the face bun: one round ball, top at z=0.200; the eyes wrap round its front"),
    _ell("cheek", "head", (0.039, -0.048, 0.116), (0.034, 0.036, 0.025), 0.016, True,
         "puffy jowl: makes the face widest (0.145) at mouth / nose level, below the eyes"),
    _ell("muzzle", "head", (0.0, -0.077, 0.117), (0.028, 0.017, 0.016), 0.014,
         note="soft muzzle pad without a snout (about 5 mm proud of the face curve)"),
    # --- torso: short egg leaning forward, head sits directly on it ----------
    _ell("neck", "torso", (0.0, -0.034, 0.104), (0.042, 0.036, 0.024), 0.016,
         note="fills the gap under the head: there is no visible neck"),
    _ell("chest", "torso", (0.0, -0.028, 0.075), (0.052, 0.044, 0.044), 0.020),
    _ell("ruff_pad", "torso", (0.0, -0.052, 0.073), (0.044, 0.024, 0.030), 0.018,
         note="puffy bib volume under the chin; the fused ruff tufts are sculpted on it (fur_body.sculpt)"),
    _ell("belly", "torso", (0.0, 0.008, 0.054), (0.057, 0.052, 0.044), 0.020,
         note="round belly, 1 cm ground clearance"),
    _ell("haunch", "torso", (0.041, 0.020, 0.044), (0.026, 0.036, 0.034), 0.014, True,
         "round fluffy thigh ball; carries the haunch swirl on its outer face"),
    # --- legs: short and stubby -------------------------------------------
    _cap("foreleg", "leg", (0.030, -0.042, 0.066), (0.030, -0.044, 0.018), 0.0175, 0.0165,
         0.010, True, "straight short fluffy column under the chest ruff"),
    _ell("forepaw", "leg", (0.030, -0.049, 0.0100), (0.0150, 0.0150, 0.0100), 0.006, True,
         "tiny mitten paw, 3 toe bumps"),
    _cap("hindleg", "leg", (0.046, 0.014, 0.030), (0.052, 0.004, 0.014), 0.015, 0.013,
         0.010, True, "hidden shank between haunch and foot"),
    _ell("hindfoot", "leg", (0.054, -0.002, 0.0100), (0.0155, 0.0190, 0.0100), 0.006, True,
         "flat little foot pointing forward, blue toes"),
    # --- tail core: ONE big cloud (exactly X-symmetric) ----------------------
    # A forward-leaning egg, the upper plume dome and two low ground lobes, all
    # fused with large blend radii.  The spiral swirls, their cushions and the
    # plume ridges are sculpted on top of it by ``tail.sculpt`` (see tail.py).
    _cap("tail_stem", "tail", (0.0, 0.048, 0.050), (0.0, 0.100, 0.120), 0.036, 0.046,
         0.022, note="thick stem from the rump up into the cloud"),
    Volume("tail_core", "ellipsoid", "tail", center=(0.0, 0.146, 0.116), radii=(0.090, 0.090, 0.100),
           rot_deg=(10.0, 0.0, 0.0), blend=0.030,
           note="main egg of the cloud; leans forward at the top"),
    _ell("tail_plume", "tail", (0.0, 0.094, 0.203), (0.064, 0.060, 0.067), 0.032,
         note="upper plume dome leaning over the back; its head-facing front is the dark blue rune face"),
    _ell("tail_lobe_low", "tail", (0.042, 0.126, 0.048), (0.046, 0.066, 0.048), 0.026, True,
         "low ground lobe; makes the bottom outline softly scalloped and carries the lower side swirl",
         pair_blend=0.014),
]

# ---------------------------------------------------------------------------
# 4. face features (bind pose, left side where paired)
# ---------------------------------------------------------------------------

#: Eye construction numbers (meters / degrees).  2D offsets are in the eye's
#: own plane: +u toward the creature's left (+X side of the plane), +v up.
EYE: dict[str, object] = {
    "center_L": ANCHORS["eye_L"],        # centre of the opening's bounding box
    "view_yaw_deg": 12.0,                # the eye plane is turned this far outward (0 = pure front design)
    "front_width": 0.0340,               # width of the opening as measured in the orthographic FRONT view
    "width": 0.0349,                     # design width, inner to outer corner along the eye's own (tilted) axis
    "height": 0.0250,                    # lid to lid, perpendicular to that axis
    "upper_share": 0.36,                 # share of the height above the corner line (gently arched lid)
    "tilt_deg": 13.0,                    # outer corner higher than inner corner
    "inset": 0.0012,                     # eye shell sits this far below the fur surface
    "iris_size": (0.0262, 0.0286),       # w, h: nearly round; only its very top hides under the lid
    "iris_center_uv": (0.0004, 0.0009),  # relative to the eye centre: iris touches the lower lid
    "iris_rim_width": 0.0008,
    "iris_hidden_top": 0.14,             # fraction of the iris height under the upper lid
    "pupil_size": (0.0086, 0.0132),      # vertical oval, darker blue (not black)
    "pupil_center_uv": (0.0, 0.0002),    # relative to the iris centre
    "highlight_main_size": (0.0092, 0.0072),
    # highlights sit on the VIEWER-LEFT upper side of BOTH irises (not mirrored):
    # viewer-left = creature right = -X.
    "highlight_main_offset_xz": (-0.0054, 0.0054),
    "highlight_small_size": (0.0032, 0.0032),
    "highlight_small_offset_xz": (0.0056, -0.0066),
    "lash_thickness_inner": 0.0008,       # hairline at the inner corner
    "lash_thickness_outer": 0.0043,      # full thickness over the outer third of the lid
    "lash_overlap": 0.0007,              # the band dips this far into the opening (cuts the iris top)
    "lash_wing_length": 0.0060,          # beyond the outer corner
    "lash_wing_rise_deg": 32.0,          # above the horizontal (direction of the wing tip)
    "lash_outer_bar_length": 0.40,       # share of the lower lid (from the outer corner) drawn as the bracket
    "lash_outer_bar_thickness": 0.0010,
    "lower_lid_line": 0.0006,
    "sclera_sliver": 0.12,               # visible white = slivers at the corners only
}

NOSE: dict[str, object] = {
    "center": ANCHORS["nose"],
    "width": 0.0070,
    "height": 0.0045,
    "protrusion": 0.0025,
    "shape": "rounded inverted triangle (wide top, soft point down)",
}

MOUTH: dict[str, object] = {
    "center": ANCHORS["mouth"],
    "width": 0.015,
    "philtrum_length": 0.0050,           # nose point down to the mouth
    "curve_depth": 0.0022,
    "shape": "cat mouth: short philtrum, then two shallow upward-curving strokes ('w')",
    "line_width": 0.0007,
}

#: Painted fur markings on the base body (texture work, not geometry).
MARKINGS: dict[str, dict[str, object]] = {
    "forehead_blaze": {
        "role": "mid_blue", "top_role": "crest_blue",
        "bottom_point": ANCHORS["brow_center"],   # sharp point between the brows
        "top_center": ANCHORS["crest_line_front"],
        "width_top": 0.040, "width_mid": 0.022,
        "note": "tapering flame from the crest down to a point between the eyes; "
                "jagged zig-zag edges; continues into the crest locks",
    },
    "hind_socks": {"role": "toe_blue", "height": 0.016,
                   "note": "whole hind foot blue up to the ankle, zig-zag white fur edge on top"},
    "fore_toes": {"role": "toe_blue_light", "height": 0.008,
                  "note": "only the toe tips of the forepaws are soft blue"},
    "tail_inner_face": {"role": "deep_blue",
                        "note": "front (head-facing) and under faces of the tail lobes"},
    "belly_shade": {"role": "fur_shade",
                    "note": "cool lavender-white occlusion shade under ruff, chin, belly, between legs"},
    "cheek_blush": {"role": "blush", "center_L": (0.040, -0.079, 0.119), "size": (0.016, 0.008),
                    "note": "barely visible pink-lavender oval under each eye"},
}

PAW_PADS: dict[str, object] = {
    "main_pad_size": (0.0135, 0.0105),     # w, l: three-lobed heart/trapezoid
    "toe_bean_size": (0.0054, 0.0062),
    "toe_bean_count": 4,
    "claw_length": 0.003,                # tiny icy-blue claws, 3 visible per paw, LOD0 only
    "toes_visible": 3,
}

# ---------------------------------------------------------------------------
# 5. locks
# ---------------------------------------------------------------------------

#: Width multipliers along a lock as (s, value) keyframes.  The names match
#: ``petforge.locks.PROFILES``; these keyframes are a close approximation used
#: for extents checks in this module.
PROFILE_KEYS: dict[str, list[tuple[float, float]]] = {
    "leaf":    [(0.0, 0.30), (0.20, 0.82), (0.38, 1.00), (0.70, 0.66), (0.90, 0.28), (1.0, 0.0)],
    "feather": [(0.0, 0.50), (0.25, 0.90), (0.45, 1.00), (0.75, 0.68), (0.92, 0.30), (1.0, 0.0)],
    "tuft":    [(0.0, 0.90), (0.12, 1.00), (0.50, 0.70), (0.85, 0.26), (1.0, 0.0)],
    "plume":   [(0.0, 0.35), (0.30, 0.80), (0.60, 1.00), (0.85, 0.72), (1.0, 0.0)],
    "blade":   [(0.0, 0.00), (0.20, 0.62), (0.50, 1.00), (0.80, 0.62), (1.0, 0.0)],
    "needle":  [(0.0, 0.60), (0.15, 1.00), (0.50, 0.55), (0.85, 0.18), (1.0, 0.0)],
}


@dataclass(frozen=True)
class Curl:
    """Spiral curl appended after the last spine control point."""

    turns: float = 1.5
    start_radius: float = 0.026
    end_radius: float = 0.004
    plane_normal: Vec3 = (1.0, 0.0, 0.0)
    lift: float = 0.0
    fill: float = 1.0


@dataclass(frozen=True)
class Lock:
    """One hero lock (fur chunk, feather or wind ribbon).  See module docstring."""

    name: str
    group: str
    spine: tuple[Vec3, ...]
    width: float
    thickness: float
    profile: str = "leaf"
    up: Vec3 = (0.0, -1.0, 0.0)
    curl: Optional[Curl] = None
    color_front: str = "fur_white"
    color_back: str = "light_blue"
    bone: str = "spine"
    mirror: bool = False
    ribbon: bool = False
    side: str = "C"
    note: str = ""

    @property
    def root(self) -> Vec3:
        """Root position (first spine control point)."""
        return self.spine[0]

    @property
    def length(self) -> float:
        """Arc length of the full spine including the curl (meters)."""
        pts = sample_spine(self)
        return float(np.linalg.norm(np.diff(pts, axis=0), axis=1).sum())

    @property
    def tip(self) -> Vec3:
        """End point of the full spine (after the curl)."""
        p = sample_spine(self)[-1]
        return (float(p[0]), float(p[1]), float(p[2]))


def _lk(name: str, group: str, spine: Sequence[Vec3], width: float, thickness: float,
        profile: str = "leaf", up: Vec3 = (0.0, -1.0, 0.0), curl: Optional[Curl] = None,
        front: str = "fur_white", back: str = "light_blue", bone: str = "spine",
        mirror: bool = False, ribbon: bool = False, note: str = "") -> Lock:
    return Lock(name, group, tuple(tuple(float(c) for c in p) for p in spine), width,
                thickness, profile, up, curl, front, back, bone, mirror, ribbon, "C", note)


# --- head locks: AS-BUILT RECORD of the free-standing head feathers ----------
# The art tables and the builder live in ``fur_head.py`` (EAR_BLADE, EAR_FAN,
# EAR_SICKLE, EAR_BASE_TUFTS, TEMPLE_TUFTS, CREST, MANE_LOCKS); the entries below
# are sampled from the built locks (4 points on the centre line, left side) so
# that bounds, rig and texture phases see the real layout.  Cheek fluff, mane
# swell, brow / temple swells and the ear / crest mounds are NOT locks: they are
# fused into the body (``fur_head.sculpt``).
# --- ears: per side a cupped blade (rune) with two white rim rolls, a wing-like
# fan of five layered feather clumps behind / outside it (34 .. 111 degrees from
# vertical), one thin inward-curving sickle (highest point) and white tufts at
# the inner ear base and on the temple.
EAR_LOCKS: list[Lock] = [
    _lk("ear_main", "ear", [(0.050, -0.024, 0.183), (0.060, -0.013, 0.209), (0.069, -0.009, 0.236), (0.077, -0.010, 0.265)],
        0.0450, 0.0135, "leaf", (0.21, -0.96, 0.18), front="mid_blue", back="ear_back",
        bone="ear", mirror=True, note="big cupped ear leaf; its blue front face carries the rune"),
    _lk("ear_rim_outer", "ear", [(0.063, -0.024, 0.185), (0.079, -0.013, 0.208), (0.083, -0.010, 0.236), (0.077, -0.012, 0.264)],
        0.0155, 0.0077, "leaf", (-0.29, -0.93, 0.24), front="fur_white", back="light_blue",
        bone="ear", mirror=True, note="fluffy white border of the ear leaf"),
    _lk("ear_rim_inner", "ear", [(0.045, -0.026, 0.191), (0.045, -0.018, 0.219), (0.058, -0.014, 0.244), (0.077, -0.012, 0.264)],
        0.0135, 0.0067, "leaf", (0.62, -0.78, -0.07), front="fur_white", back="light_blue",
        bone="ear", mirror=True, note="fluffy white border of the ear leaf"),
    _lk("ear_fan_1", "ear", [(0.052, -0.015, 0.181), (0.075, 0.002, 0.201), (0.089, 0.010, 0.231), (0.092, 0.019, 0.264)],
        0.0370, 0.0129, "feather", (0.28, -0.95, 0.09), front="mid_blue", back="ear_back",
        bone="ear", mirror=True, note="layered feather clump; tip fur_white from 0.76"),
    _lk("ear_fan_2", "ear", [(0.047, -0.020, 0.184), (0.072, -0.002, 0.184), (0.092, 0.009, 0.202), (0.100, 0.023, 0.228)],
        0.0410, 0.0143, "feather", (0.32, -0.92, 0.20), front="light_blue", back="ear_back",
        bone="ear", mirror=True, note="layered feather clump; tip fur_white from 0.76"),
    _lk("ear_fan_3", "ear", [(0.031, -0.018, 0.173), (0.063, -0.009, 0.173), (0.089, 0.006, 0.180), (0.102, 0.026, 0.200)],
        0.0360, 0.0126, "feather", (0.45, -0.85, 0.28), front="mid_blue", back="ear_back",
        bone="ear", mirror=True, note="layered feather clump; tip fur_white from 0.76"),
    _lk("ear_fan_4", "ear", [(0.048, -0.015, 0.162), (0.073, -0.009, 0.163), (0.091, 0.007, 0.163), (0.103, 0.026, 0.174)],
        0.0380, 0.0133, "feather", (0.59, -0.77, 0.25), front="light_blue", back="ear_back",
        bone="ear", mirror=True, note="layered feather clump; tip fur_white from 0.76"),
    _lk("ear_fan_5", "ear", [(0.052, -0.020, 0.160), (0.069, -0.014, 0.150), (0.081, 0.000, 0.146), (0.090, 0.018, 0.149)],
        0.0300, 0.0105, "feather", (0.71, -0.69, 0.12), front="fur_white", back="ear_back",
        bone="ear", mirror=True, note="layered feather clump; tip fur_white from 0.76"),
    _lk("ear_sickle", "ear", [(0.054, -0.010, 0.186), (0.069, -0.003, 0.221), (0.077, 0.007, 0.257), (0.052, 0.015, 0.281)],
        0.0170, 0.0071, "needle", (0.35, -0.90, 0.25), front="light_blue", back="crest_blue",
        bone="ear", mirror=True, note="thin crescent curving inward; highest point; tip fur_white from 0.86"),
    _lk("ear_tuft_a", "ear_tuft", [(0.040, -0.041, 0.179), (0.040, -0.045, 0.189), (0.037, -0.048, 0.199), (0.036, -0.049, 0.210)],
        0.0210, 0.0097, "tuft", (0.14, -0.96, -0.23), front="fur_white", back="fur_shade",
        bone="head", mirror=True, note=""),
    _lk("ear_tuft_b", "ear_tuft", [(0.042, -0.042, 0.176), (0.048, -0.049, 0.191), (0.050, -0.055, 0.207), (0.051, -0.058, 0.224)],
        0.0320, 0.0147, "tuft", (-0.06, -0.94, -0.34), front="fur_white", back="fur_shade",
        bone="head", mirror=True, note=""),
    _lk("ear_tuft_c", "ear_tuft", [(0.045, -0.035, 0.173), (0.055, -0.043, 0.183), (0.062, -0.047, 0.195), (0.066, -0.049, 0.210)],
        0.0250, 0.0115, "tuft", (-0.21, -0.97, -0.16), front="fur_white", back="fur_shade",
        bone="head", mirror=True, note=""),
    _lk("temple_tuft_a", "ear_tuft", [(0.055, -0.052, 0.160), (0.063, -0.049, 0.168), (0.067, -0.046, 0.177), (0.070, -0.044, 0.188)],
        0.0210, 0.0097, "tuft", (0.08, -0.94, 0.34), front="fur_white", back="fur_shade",
        bone="head", mirror=True, note=""),
    _lk("temple_tuft_b", "ear_tuft", [(0.055, -0.055, 0.157), (0.070, -0.050, 0.162), (0.080, -0.044, 0.172), (0.089, -0.039, 0.185)],
        0.0310, 0.0143, "tuft", (0.23, -0.90, 0.38), front="fur_white", back="fur_shade",
        bone="head", mirror=True, note=""),
    _lk("temple_tuft_c", "ear_tuft", [(0.054, -0.054, 0.153), (0.069, -0.053, 0.153), (0.081, -0.047, 0.157), (0.091, -0.043, 0.166)],
        0.0240, 0.0110, "tuft", (0.33, -0.90, 0.29), front="fur_white", back="fur_shade",
        bone="head", mirror=True, note=""),
]

# --- crest: three broad flames between the ears (centre the biggest), leaning
# back with S-curved tips, plus shorter ones behind for the side view
CREST_LOCKS: list[Lock] = [
    _lk("crest_center", "crest", [(0.000, -0.061, 0.174), (-0.006, -0.053, 0.207), (0.000, -0.036, 0.235), (0.013, -0.015, 0.258)],
        0.0520, 0.0192, "feather", (0.00, -0.93, 0.36), front="crest_blue", back="deep_blue",
        bone="head", mirror=False, note="tip light_blue from 0.62"),
    _lk("crest_side", "crest", [(0.025, -0.058, 0.175), (0.028, -0.052, 0.203), (0.041, -0.040, 0.224), (0.057, -0.026, 0.242)],
        0.0400, 0.0148, "feather", (-0.03, -0.95, 0.32), front="mid_blue", back="deep_blue",
        bone="head", mirror=True, note="tip fur_white from 0.74"),
    _lk("crest_rear_center", "crest", [(0.000, -0.030, 0.186), (0.002, -0.018, 0.209), (-0.000, -0.002, 0.228), (-0.005, 0.017, 0.244)],
        0.0400, 0.0148, "feather", (0.00, -0.80, 0.60), front="mid_blue", back="deep_blue",
        bone="head", mirror=False, note="tip light_blue from 0.62"),
    _lk("crest_rear", "crest", [(0.013, -0.017, 0.183), (0.017, -0.005, 0.197), (0.021, 0.009, 0.208), (0.029, 0.025, 0.210)],
        0.0330, 0.0122, "feather", (0.12, -0.61, 0.78), front="mid_blue", back="deep_blue",
        bone="head", mirror=True, note="tip light_blue from 0.62"),
]

# --- mane feathers (group "cheek"): a few clumps growing out of the fused mane
# behind the cheek fluff; they continue the ear fan down the side of the head.
CHEEK_LOCKS: list[Lock] = [
    _lk("mane_feather_a", "cheek", [(0.059, -0.007, 0.144), (0.077, 0.003, 0.140), (0.089, 0.017, 0.141), (0.097, 0.034, 0.149)],
        0.0350, 0.0140, "feather", (0.67, -0.71, 0.23), front="light_blue", back="fur_shade",
        bone="head", mirror=True, note="layered feather clump; tip fur_white from 0.76"),
    _lk("mane_feather_b", "cheek", [(0.059, -0.010, 0.131), (0.070, -0.002, 0.119), (0.079, 0.011, 0.115), (0.085, 0.027, 0.118)],
        0.0310, 0.0124, "feather", (0.77, -0.63, 0.07), front="fur_white", back="fur_shade",
        bone="head", mirror=True, note="layered feather clump"),
    _lk("mane_feather_c", "cheek", [(0.052, -0.013, 0.119), (0.059, -0.008, 0.107), (0.065, 0.004, 0.104), (0.068, 0.017, 0.107)],
        0.0270, 0.0108, "feather", (0.82, -0.58, -0.01), front="fur_white", back="fur_shade",
        bone="head", mirror=True, note="layered feather clump"),
    _lk("mane_feather_d", "cheek", [(0.048, -0.001, 0.153), (0.059, 0.011, 0.148), (0.067, 0.024, 0.153), (0.068, 0.038, 0.162)],
        0.0320, 0.0128, "feather", (0.69, -0.64, 0.33), front="light_blue", back="fur_shade",
        bone="head", mirror=True, note="layered feather clump; tip fur_white from 0.76"),
]

#: Explicit (free-form) lock definitions kept in this blueprint: the head fur.
#: The chest ruff, body tufts, haunch swirls, tail locks / curls and the wind
#: ribbons are generated on the body surface by the part modules; their art
#: parameters live in ``fur_body.py``, ``tail.py`` and ``ribbons.py``.
LOCK_DEFS: list[Lock] = EAR_LOCKS + CREST_LOCKS + CHEEK_LOCKS

# ---------------------------------------------------------------------------
# 6. runes (glowing wind-swirl glyphs; emissive decals in texture space)
# ---------------------------------------------------------------------------

#: Glyph outline in a unit box (x right, y up, both -0.5..0.5) as stroke centre
#: lines with widths; see ART_BIBLE.md "Runes" for the description.
RUNE_GLYPH: dict[str, object] = {
    "strokes": [
        # upper comma: thin flick at top right, swelling round the left bowl,
        # ending in a barbed hook that points right at the centre
        {"points": [(0.46, 0.44), (0.20, 0.34), (-0.08, 0.36), (-0.30, 0.22),
                    (-0.34, -0.02), (-0.20, -0.16), (0.00, -0.10), (0.10, 0.04)],
         "widths": [0.00, 0.07, 0.13, 0.17, 0.17, 0.13, 0.09, 0.00]},
        # lower crescent: from under the hook sweeping down-left to a long thin tail
        {"points": [(0.20, 0.02), (0.14, -0.20), (-0.08, -0.36), (-0.44, -0.46)],
         "widths": [0.00, 0.12, 0.10, 0.00]},
    ],
    "aspect": 0.82,   # width / height of the glyph box
}

RUNES: list[dict[str, object]] = [
    {"name": "rune_ear_L", "on": "ear_main_L", "s": 0.50,
     "center": (0.0665, -0.021, 0.222), "normal": (0.21, -0.96, 0.16), "up": (0.33, 0.22, 0.92),
     "size": (0.014, 0.019), "color": "rune_core", "glow": "rune_glow"},
    {"name": "rune_ear_R", "on": "ear_main_R", "s": 0.50,
     "center": (-0.0665, -0.021, 0.222), "normal": (-0.21, -0.96, 0.16), "up": (-0.33, 0.22, 0.92),
     "size": (0.014, 0.019), "color": "rune_core", "glow": "rune_glow",
     "note": "same glyph, NOT mirrored (reads the same way on both ears in the sheets)"},
    {"name": "rune_tail", "on": "tail_upper", "s": None,
     "center": (0.036, 0.063, 0.240), "normal": (0.50, -0.69, 0.52), "up": (-0.20, 0.40, 0.90),
     "size": (0.032, 0.040), "color": "rune_core", "glow": "rune_glow",
     "note": "on the dark front face of the upper tail lobe, left of centre, "
             "visible above the left ear from the hero camera"},
]

# ---------------------------------------------------------------------------
# 7. palette (sRGB hex; linear floats are derived)
# ---------------------------------------------------------------------------

PALETTE: dict[str, str] = {
    # fur
    "fur_white": "#f8f9ff",        # lit white fur (paper white in the concept)
    "fur_shade": "#dbe3fb",        # cool lavender-white shade on white fur
    "light_blue": "#bfd3fa",       # secondary fur / pale stripes
    "sky_blue": "#9cc0f8",         # sky accent, bright rim light on blue areas
    "mid_blue": "#8ea6e6",         # periwinkle markings (blaze, feather centres)
    "deep_blue": "#6f88cf",        # shadow blue: tail inner faces, deep folds
    "crest_blue": "#6c88d8",       # crest and ear backs
    "ear_back": "#6583d4",         # darkest face of the ear feathers
    "navy_shadow": "#5262a6",      # deepest occlusion accents (use sparingly)
    # paws
    "toe_blue": "#8aa5ea",         # hind feet and toes
    "toe_blue_light": "#a9b9ee",   # forepaw toe tips
    "toe_line": "#5a66b4",         # toe separation lines
    "pad_blue": "#7898e1",         # paw pads
    "pad_rim": "#5f7fd0",
    "pad_highlight": "#bbccf9",
    "claw": "#a9c6f6",
    # face
    "nose": "#6a6fa8",             # indigo-mauve
    "nose_highlight": "#dae1f6",
    "mouth_line": "#6e74a6",
    "lash_navy": "#2b3158",        # upper lash band and wing
    "lash_fade": "#5a6aae",        # wing tip / thin outer bar
    "outline_navy": "#5364a6",     # line-art colour of the concept (lower lid, toe lines)
    "blush": "#f6e9f6",
    # eye
    "iris_top": "#3f74cf",         # under the lash shadow
    "iris_upper": "#4a86de",
    "iris_mid": "#7bacf5",
    "iris_lower": "#add7fd",
    "iris_bottom": "#e4f8fd",      # bright faceted lower crescent
    "iris_rim": "#2a60be",         # thin outer ring and pupil outline
    "pupil": "#4f8fe6",            # blue vertical oval, not black
    "eye_highlight": "#ffffff",
    "eye_highlight_small": "#dff3ff",
    "sclera": "#eef1fc",
    "sclera_shade": "#d3daf3",
    # effects
    "rune_core": "#f0fcff",        # glyph body (also emissive)
    "rune_glow": "#9fd4ff",        # halo around the glyph
    "ribbon": "#cfe2fe",           # ribbon body (alpha about 0.5)
    "ribbon_stripe": "#9eb9ec",    # darker painted patches inside ribbons
    "ribbon_rim": "#eaf7ff",       # bright rim line (emissive)
    "ribbon_rim_glow": "#a8dcff",
    # scene
    "ground_shadow": "#50535b",    # contact shadow on the sheets' gray (#6f7177)
    "ground_shadow_tint": "#5b6480",   # cool tint for a blob shadow, alpha about 0.35
    "background_gray": "#6f7177",
}

#: Alpha / emission hints for the two materials.
MATERIAL_HINTS: dict[str, dict[str, float]] = {
    "fur": {"roughness": 0.85, "metallic": 0.0, "alpha": 1.0},
    "pads_nose_eyes": {"roughness": 0.35, "metallic": 0.0, "alpha": 1.0},
    "wind": {"roughness": 0.4, "metallic": 0.0, "alpha_body": 0.50, "alpha_rim": 0.95,
             "emission_rim": 1.2, "emission_rune": 1.6},
}

#: Iris gradient as (v, colour role): v = 0 at the top of the iris, 1 at the bottom.
IRIS_GRADIENT: list[tuple[float, str]] = [
    (0.00, "iris_top"), (0.35, "iris_upper"), (0.60, "iris_mid"),
    (0.85, "iris_lower"), (1.00, "iris_bottom"),
]

# ---------------------------------------------------------------------------
# 8. LODs
# ---------------------------------------------------------------------------

TRI_BUDGETS: dict[str, int] = {"LOD0": 50000, "LOD1": 24000, "LOD2": 9000, "LOD3": 3000}

#: Suggested split of each budget (triangles).
TRI_SPLIT: dict[str, dict[str, int]] = {
    "LOD0": {"base_body": 13000, "fur_locks": 29000, "eyes_face": 2500, "ribbons": 3500, "slack": 2000},
    "LOD1": {"base_body": 7000, "fur_locks": 13500, "eyes_face": 1200, "ribbons": 1800, "slack": 500},
    "LOD2": {"base_body": 3200, "fur_locks": 4800, "eyes_face": 400, "ribbons": 600, "slack": 0},
    "LOD3": {"base_body": 1400, "fur_locks": 1500, "eyes_face": 100, "ribbons": 0, "slack": 0},
}

#: Lock tessellation per LOD: (segments along, ring vertices) and which groups survive.
LOD_LOCK_RULES: dict[str, dict[str, object]] = {
    "LOD0": {"segments_scale": 1.0, "ring": 8, "drop_groups": []},
    "LOD1": {"segments_scale": 0.6, "ring": 6, "drop_groups": []},
    "LOD2": {"segments_scale": 0.35, "ring": 4, "drop_groups": ["ear_tuft", "brow", "body_tuft"],
             "keep_ribbons": ["ribbon_tall_L", "ribbon_mid_L", "ribbon_mid_R", "ribbon_low_wrap"]},
    "LOD3": {"segments_scale": 0.2, "ring": 4,
             "drop_groups": ["ear_tuft", "brow", "body_tuft", "haunch_swirl", "ribbon", "cheek", "ruff"],
             "keep_locks": ["ear_main", "ear_fan_2", "ear_fan_4", "crest_center",
                            "tail_swirl_back", "tail_lotus_C", "tail_lotus_a_L", "tail_lotus_a_R",
                            "tail_crown_C", "tail_wreath_up_L", "tail_wreath_up_R"]},
}

# ---------------------------------------------------------------------------
# 9. poses, expressions, skeleton hint (data for later phases)
# ---------------------------------------------------------------------------

POSES: dict[str, dict[str, object]] = {
    "bind": {"note": "paws-down sit: all four paws on the ground, compact body (ortho sheets)"},
    "hero_idle": {
        "note": "concept pose: body rocked back on the haunches, forepaws lifted and "
                "dangling in front of the lower chest, head level",
        "spine_pitch_deg": -14.0,            # chest rotates up/back about the hips
        "head_lift": 0.011,                  # chin rises to about 0.108 m
        "forepaw_L": (0.026, -0.076, 0.056), # paw centre, wrist limp (toes point down)
        "foreleg_swing_deg": 62.0,           # upper arm forward from vertical
    },
    "sit": {"note": "same as bind but haunches fully down, forepaws between the hind paws, "
                    "tail lobes spread slightly wider"},
    "sleep": {
        "note": "curled loaf: chin on the forepaws on the ground, eyes closed (downward arcs), "
                "ears folded back ~35 deg, tail wrapped forward along the left flank, "
                "upper curl stays the highest point",
        "head_center": (0.0, -0.060, 0.062), "max_height": 0.200, "ear_fold_deg": 35.0,
    },
}

#: Expression targets (blendshape design data).  Lid values are fractions of the
#: default eye height; tilt > 0 lowers the inner lash end (angry), < 0 raises it.
EXPRESSIONS: dict[str, dict[str, object]] = {
    "default":   {"upper_lid": 0.14, "lower_lid": 0.00, "lash_tilt_deg": 0.0, "eye_scale": 1.00,
                  "iris_scale": 1.00, "mouth": "w_neutral", "blush": 0.3},
    "joy":       {"upper_lid": 1.00, "lower_lid": 0.00, "lash_tilt_deg": 0.0, "eye_scale": 1.00,
                  "iris_scale": 1.00, "mouth": "w_smile", "blush": 0.8,
                  "closed_shape": "upward arc (n-shaped), thick, outer end with two lash ticks"},
    "angry":     {"upper_lid": 0.45, "lower_lid": 0.10, "lash_tilt_deg": 22.0, "eye_scale": 0.95,
                  "iris_scale": 0.95, "mouth": "small_frown", "blush": 0.2},
    "surprised": {"upper_lid": -0.10, "lower_lid": -0.06, "lash_tilt_deg": -4.0, "eye_scale": 1.12,
                  "iris_scale": 0.86, "mouth": "open_o", "blush": 0.3,
                  "note": "sclera visible all round the top of the iris, second highlight larger"},
    "sleepy":    {"upper_lid": 0.55, "lower_lid": 0.05, "lash_tilt_deg": -8.0, "eye_scale": 1.00,
                  "iris_scale": 1.00, "mouth": "flat", "blush": 0.4,
                  "asymmetry": "creature-left eye closes to 0.78"},
    "pain":      {"upper_lid": 0.50, "lower_lid": 0.22, "lash_tilt_deg": -16.0, "eye_scale": 0.95,
                  "iris_scale": 0.95, "mouth": "wavy_frown", "blush": 0.5,
                  "asymmetry": "creature-right eye squeezes to 0.70"},
}

#: Non-binding first-pass skeleton: (bone, head, tail, parent).  Left side only for pairs.
SKELETON_HINT: list[tuple[str, Vec3, Vec3, Optional[str]]] = [
    ("root", (0.0, 0.0, 0.0), (0.0, 0.0, 0.03), None),
    ("hips", (0.0, 0.026, 0.048), (0.0, 0.000, 0.066), "root"),
    ("spine", (0.0, 0.000, 0.066), (0.0, -0.026, 0.086), "hips"),
    ("chest", (0.0, -0.026, 0.086), (0.0, -0.030, 0.104), "spine"),
    ("head", (0.0, -0.030, 0.104), (0.0, -0.036, 0.2025), "chest"),
    ("ear.L", (0.044, -0.030, 0.186), (0.064, 0.000, 0.258), "head"),
    ("upper_arm.L", (0.028, -0.040, 0.068), (0.027, -0.040, 0.044), "chest"),
    ("forearm.L", (0.027, -0.040, 0.044), (0.026, -0.042, 0.019), "upper_arm.L"),
    ("forepaw.L", (0.026, -0.042, 0.019), (0.026, -0.062, 0.006), "forearm.L"),
    ("thigh.L", (0.040, 0.018, 0.044), (0.048, -0.002, 0.036), "hips"),
    ("shin.L", (0.048, -0.002, 0.036), (0.047, 0.004, 0.014), "thigh.L"),
    ("hindpaw.L", (0.047, 0.004, 0.014), (0.047, -0.024, 0.006), "shin.L"),
    ("tail_root", (0.0, 0.050, 0.050), (0.0, 0.072, 0.130), "hips"),
    ("tail_upper", (0.0, 0.072, 0.130), (0.0, 0.102, 0.226), "tail_root"),
    ("tail_upper_tip", (0.0, 0.102, 0.226), (0.0, 0.158, 0.196), "tail_upper"),
    ("tail_lower", (0.0, 0.060, 0.060), (0.0, 0.140, 0.075), "tail_root"),
    ("tail_lower_tip", (0.0, 0.140, 0.075), (0.0, 0.212, 0.060), "tail_lower"),
]

# ---------------------------------------------------------------------------
# 10. helpers
# ---------------------------------------------------------------------------


def mirror_point(p: Sequence[float]) -> Vec3:
    """Mirror a position or direction (polar vector) across the YZ plane."""
    return (-float(p[0]), float(p[1]), float(p[2]))


def mirror_axis(a: Sequence[float]) -> Vec3:
    """Mirror a rotation axis (axial vector) across the YZ plane."""
    return (float(a[0]), -float(a[1]), -float(a[2]))


def mirror_name(name: str) -> str:
    """``foo_L`` <-> ``foo_R``."""
    if name.endswith("_L"):
        return name[:-2] + "_R"
    if name.endswith("_R"):
        return name[:-2] + "_L"
    return name


def anchor(name: str) -> Vec3:
    """Anchor lookup that also resolves ``*_R`` names by mirroring ``*_L``."""
    if name in ANCHORS:
        return ANCHORS[name]
    if name.endswith("_R") and mirror_name(name) in ANCHORS:
        return mirror_point(ANCHORS[mirror_name(name)])
    raise KeyError(name)


def mirror_lock(lock: Lock, name: Optional[str] = None) -> Lock:
    """X-mirrored copy of a lock (spine, up hint and curl axis are mirrored)."""
    curl = lock.curl
    if curl is not None:
        curl = replace(curl, plane_normal=mirror_axis(curl.plane_normal))
    side = {"L": "R", "R": "L"}.get(lock.side, "C")
    return replace(lock, name=name or mirror_name(lock.name),
                   spine=tuple(mirror_point(p) for p in lock.spine),
                   up=mirror_point(lock.up), curl=curl, side=side, mirror=False)


def expand_locks(defs: Iterable[Lock] = None) -> list[Lock]:
    """All lock instances: mirrored definitions become ``name_L`` and ``name_R``."""
    out: list[Lock] = []
    for lk in (LOCK_DEFS if defs is None else defs):
        if lk.mirror:
            left = replace(lk, name=lk.name + "_L", side="L", mirror=False)
            out.append(left)
            out.append(mirror_lock(left))
        else:
            side = "L" if lk.name.endswith("_L") else "R" if lk.name.endswith("_R") else "C"
            out.append(replace(lk, side=side))
    return out


def mirror_volume(v: Volume) -> Volume:
    """X-mirrored copy of a volume."""
    return replace(
        v, name=v.name + "_R", mirror=False,
        center=None if v.center is None else mirror_point(v.center),
        p0=None if v.p0 is None else mirror_point(v.p0),
        p1=None if v.p1 is None else mirror_point(v.p1),
        rot_deg=(v.rot_deg[0], -v.rot_deg[1], -v.rot_deg[2]),
    )


def expand_volumes(vols: Iterable[Volume] = None) -> list[Volume]:
    """All volume instances: mirrored definitions become ``name_L`` and ``name_R``."""
    out: list[Volume] = []
    for v in (BODY_VOLUMES if vols is None else vols):
        if v.mirror:
            out.append(replace(v, name=v.name + "_L", mirror=False))
            out.append(mirror_volume(v))
        else:
            out.append(v)
    return out


def hex_to_srgb(h: str) -> tuple[float, float, float]:
    """'#rrggbb' -> sRGB floats 0..1."""
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def srgb_to_linear(c: Sequence[float]) -> tuple[float, float, float]:
    """sRGB 0..1 -> linear 0..1 (IEC 61966-2-1)."""
    a = np.asarray(c, dtype=np.float64)
    lin = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    return tuple(float(x) for x in lin)


#: Palette as sRGB float tuples and as linear float tuples (for Blender / glTF factors).
PALETTE_SRGB: dict[str, tuple[float, float, float]] = {k: hex_to_srgb(v) for k, v in PALETTE.items()}
PALETTE_LINEAR: dict[str, tuple[float, float, float]] = {
    k: srgb_to_linear(v) for k, v in PALETTE_SRGB.items()}


def _unit(v: Sequence[float]) -> np.ndarray:
    a = np.asarray(v, dtype=np.float64)
    n = float(np.linalg.norm(a))
    if n < 1e-12:
        raise ValueError("zero-length vector")
    return a / n


def catmull_rom(points: Sequence[Sequence[float]], samples_per_segment: int = 16) -> np.ndarray:
    """Centripetal Catmull-Rom polyline through all control points (ends reflected)."""
    p = np.asarray(points, dtype=np.float64)
    if len(p) == 2:
        u = np.linspace(0.0, 1.0, samples_per_segment + 1)[:, None]
        return p[0] * (1.0 - u) + p[1] * u
    ext = np.concatenate([(2.0 * p[0] - p[1])[None], p, (2.0 * p[-1] - p[-2])[None]], axis=0)
    out = []
    u = np.linspace(0.0, 1.0, samples_per_segment + 1)[:-1]
    for i in range(len(p) - 1):
        p0, p1, p2, p3 = ext[i], ext[i + 1], ext[i + 2], ext[i + 3]
        t0 = 0.0
        t1 = t0 + max(float(np.linalg.norm(p1 - p0)) ** 0.5, 1e-9)
        t2 = t1 + max(float(np.linalg.norm(p2 - p1)) ** 0.5, 1e-9)
        t3 = t2 + max(float(np.linalg.norm(p3 - p2)) ** 0.5, 1e-9)
        t = (t1 + (t2 - t1) * u)[:, None]
        a1 = (t1 - t) / (t1 - t0) * p0 + (t - t0) / (t1 - t0) * p1
        a2 = (t2 - t) / (t2 - t1) * p1 + (t - t1) / (t2 - t1) * p2
        a3 = (t3 - t) / (t3 - t2) * p2 + (t - t2) / (t3 - t2) * p3
        b1 = (t2 - t) / (t2 - t0) * a1 + (t - t0) / (t2 - t0) * a2
        b2 = (t3 - t) / (t3 - t1) * a2 + (t - t1) / (t3 - t1) * a3
        out.append((t2 - t) / (t2 - t1) * b1 + (t - t1) / (t2 - t1) * b2)
    out.append(p[-1][None])
    return np.concatenate(out, axis=0)


def spiral_points(start: Sequence[float], tangent: Sequence[float], curl: Curl,
                  up: Optional[Sequence[float]] = None,
                  samples_per_turn: int = 32) -> tuple[np.ndarray, np.ndarray]:
    """Tangent-continuous log spiral leaving ``start`` along ``tangent``.

    Returns ``(points, center)``.  Winds counter-clockwise seen from the tip of
    ``curl.plane_normal`` (same construction as ``petforge.curves.spiral_arm``).
    """
    s = np.asarray(start, dtype=np.float64)
    t = _unit(tangent)
    nrm = np.asarray(curl.plane_normal, dtype=np.float64)
    nrm = _unit(nrm - np.dot(nrm, t) * t)
    m = np.cross(nrm, t)
    total = 2.0 * math.pi * curl.turns
    theta = np.linspace(0.0, total, max(int(samples_per_turn * curl.turns), 8) + 1)
    k = math.log(curl.start_radius / curl.end_radius) / total
    r = curl.start_radius * np.exp(-k * theta)
    delta = math.atan2(k * curl.start_radius, curl.start_radius)
    e1 = -math.cos(delta) * m - math.sin(delta) * t
    e2 = math.cos(delta) * t - math.sin(delta) * m
    center = s - curl.start_radius * e1
    pts = center + r[:, None] * (np.cos(theta)[:, None] * e1 + np.sin(theta)[:, None] * e2)
    if curl.lift:
        w = theta / total
        out_dir = nrm if up is None or np.dot(nrm, np.asarray(up, dtype=np.float64)) >= 0 else -nrm
        pts = pts + (curl.lift * w * w * (3.0 - 2.0 * w))[:, None] * out_dir
    pts[0] = s
    return pts, center


def sample_spine(lock: Lock, samples_per_segment: int = 16) -> np.ndarray:
    """Dense polyline of the whole lock spine (control spline + optional curl)."""
    base = catmull_rom(lock.spine, samples_per_segment)
    if lock.curl is None:
        return base
    tangent = base[-1] - base[-2]
    arm, _ = spiral_points(base[-1], tangent, lock.curl, lock.up)
    return np.concatenate([base, arm[1:]], axis=0)


def curl_center(lock: Lock) -> Optional[Vec3]:
    """World position of the spiral centre of a curled lock (``None`` if no curl)."""
    if lock.curl is None:
        return None
    base = catmull_rom(lock.spine, 16)
    _, c = spiral_points(base[-1], base[-1] - base[-2], lock.curl, lock.up)
    return (float(c[0]), float(c[1]), float(c[2]))


def curl_disc_diameter(lock: Lock) -> Optional[float]:
    """Visible outer diameter of a flat curl: spiral radius plus half the lock width there."""
    if lock.curl is None:
        return None
    c = lock.curl
    decay = (c.end_radius / c.start_radius) ** (1.0 / c.turns)   # radius ratio per turn
    half_w = 0.5 * c.fill * c.start_radius * (1.0 - decay) * 2.0 / (1.0 + decay)
    return 2.0 * (c.start_radius + half_w)


def profile_value(profile: str, s: np.ndarray) -> np.ndarray:
    """Width multiplier 0..1 of a named profile at normalized arc length ``s``."""
    keys = np.asarray(PROFILE_KEYS[profile], dtype=np.float64)
    return np.interp(s, keys[:, 0], keys[:, 1])


def lock_bounds(lock: Lock) -> tuple[np.ndarray, np.ndarray]:
    """Approximate axis-aligned bounds (min, max) of a lock: spine padded by half its width."""
    pts = sample_spine(lock)
    seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    s = np.concatenate([[0.0], np.cumsum(seg)]) / max(float(seg.sum()), 1e-12)
    half = 0.5 * lock.width * profile_value(lock.profile, s)
    if lock.curl is not None:
        # inside the curl the lock narrows with the spiral radius
        n_arm = len(pts) - len(catmull_rom(lock.spine, 16))
        if n_arm > 0:
            d = curl_disc_diameter(lock)
            scale = np.linspace(1.0, 0.1, n_arm)
            half[-n_arm:] = np.minimum(half[-n_arm:], (0.5 * d - lock.curl.start_radius) * scale)
    pad = half[:, None]
    return (pts - pad).min(axis=0), (pts + pad).max(axis=0)


def volume_bounds(v: Volume) -> tuple[np.ndarray, np.ndarray]:
    """Axis-aligned bounds (min, max) of a base volume (rotation ignored)."""
    if v.kind == "ellipsoid":
        c, r = np.asarray(v.center), np.asarray(v.radii)
        return c - r, c + r
    a, b = np.asarray(v.p0), np.asarray(v.p1)
    return np.minimum(a - v.r0, b - v.r1), np.maximum(a + v.r0, b + v.r1)


def group_bounds(groups: Optional[Sequence[str]] = None, include_locks: bool = True,
                 include_volumes: bool = True) -> tuple[np.ndarray, np.ndarray]:
    """Bounds of all volumes and locks whose ``group`` is in ``groups`` (all if None)."""
    lo, hi = [], []
    if include_volumes:
        for v in expand_volumes():
            if groups is None or v.group in groups:
                a, b = volume_bounds(v)
                lo.append(a)
                hi.append(b)
    if include_locks:
        for lk in expand_locks():
            if groups is None or lk.group in groups:
                a, b = lock_bounds(lk)
                lo.append(a)
                hi.append(b)
    if not lo:
        raise ValueError(f"no parts in groups {groups}")
    return np.min(lo, axis=0), np.max(hi, axis=0)


def lock_spec_kwargs(lock: Lock) -> dict[str, object]:
    """Plain-dict view of a lock using ``petforge.locks.LockSpec`` field names.

    ``curl`` is returned as a dict of ``petforge.locks.Curl`` keyword arguments
    (or ``None``); the caller wraps it: ``LockSpec(**kw, curl=Curl(**curl_kw))``.
    """
    curl = None
    if lock.curl is not None:
        c = lock.curl
        curl = {"turns": c.turns, "start_radius": c.start_radius, "end_radius": c.end_radius,
                "plane_normal": c.plane_normal, "lift": c.lift, "fill": c.fill, "mode": "flat"}
    return {
        "name": lock.name, "spine": [list(p) for p in lock.spine], "width": lock.width,
        "thickness": lock.thickness, "group": lock.group, "width_profile": lock.profile,
        "up": lock.up, "curl": curl, "ribbon": lock.ribbon, "color_role": lock.color_front,
        "bone": lock.bone, "meta": {"color_back": lock.color_back, "side": lock.side,
                                    "note": lock.note},
    }


def check_against_reference(tolerance: float = 0.25) -> list[tuple[str, float, float, float, bool]]:
    """Compare DIM against the mean of the measured reference ratios.

    Returns rows ``(name, blueprint_ratio, reference_mean, relative_error, ok)``.
    """
    rows = []
    for name, (r1, r2, _chosen) in REFERENCE_RATIOS.items():
        refs = [r for r in (r1, r2) if r is not None]
        ref = float(np.mean(refs))
        mine = DIM[name] / HEIGHT
        err = (mine - ref) / ref
        rows.append((name, mine, ref, err, abs(err) <= tolerance))
    return rows


def summary() -> str:
    """Print (and return) the key proportions and sanity checks."""
    lines: list[str] = []
    add = lines.append
    locks = expand_locks()
    vols = expand_volumes()
    add("ICE SQUIRREL BLUEPRINT  (meters, Z up, faces -Y, left = +X)")
    add(f"  height to ear sickle tips : {HEIGHT:.3f}")
    lo, hi = group_bounds(None)
    add(f"  full bounds  x [{lo[0]:+.3f}, {hi[0]:+.3f}]  y [{lo[1]:+.3f}, {hi[1]:+.3f}]  "
        f"z [{lo[2]:+.3f}, {hi[2]:+.3f}]")
    lo, hi = group_bounds(None, include_locks=False)
    add(f"  base body    x [{lo[0]:+.3f}, {hi[0]:+.3f}]  y [{lo[1]:+.3f}, {hi[1]:+.3f}]  "
        f"z [{lo[2]:+.3f}, {hi[2]:+.3f}]")
    add("")
    add("  group bounds (size x, y, z | z range):")
    groups = [("head volumes", ["head"], False, True), ("torso volumes", ["torso"], False, True),
              ("leg volumes", ["leg"], False, True), ("tail volumes", ["tail"], False, True),
              ("ears", ["ear", "ear_tuft"], True, False), ("crest+brow", ["crest", "brow"], True, False),
              ("cheek fluff", ["cheek"], True, False)]
    for label, grp, inc_l, inc_v in groups:
        lo, hi = group_bounds(grp, include_locks=inc_l, include_volumes=inc_v)
        sz = hi - lo
        add(f"    {label:14s} {sz[0]:.3f} {sz[1]:.3f} {sz[2]:.3f} | z {lo[2]:.3f}..{hi[2]:.3f} "
            f"| y {lo[1]:+.3f}..{hi[1]:+.3f}")
    add("")
    add("  key proportions (fraction of height):")
    for key in ("chin_height", "skull_height", "skull_width", "cheek_fluff_span", "ear_span",
                "eye_spacing", "eye_width", "eye_center_height", "torso_width", "hip_width",
                "foreleg_visible", "length_nose_to_tail_core", "height_tail_core",
                "tail_curl_upper_diameter"):
        add(f"    {key:28s} {DIM[key]:.4f} m   {DIM[key] / HEIGHT:.3f} H")
    add(f"    head : body height          {DIM['skull_height']:.3f} : {DIM['chin_height']:.3f}"
        f"  (ratio {DIM['skull_height'] / DIM['chin_height']:.2f})")
    add(f"    head width : torso width    {DIM['cheek_fluff_span']:.3f} : {DIM['torso_width']:.3f}")
    add("")
    add("  blueprint vs reference measurements:")
    for name, mine, ref, err, ok in check_against_reference():
        add(f"    {name:28s} bp {mine:.3f} H  ref {ref:.3f} H  {err * 100:+5.1f}%  "
            f"{'ok' if ok else 'CHECK'}")
    add("")
    add("  curls (centre, visible diameter):")
    for lk in locks:
        if lk.curl is not None:
            c = curl_center(lk)
            add(f"    {lk.name:20s} centre ({c[0]:+.3f}, {c[1]:+.3f}, {c[2]:+.3f})  "
                f"dia {curl_disc_diameter(lk):.3f}  turns {lk.curl.turns}")
    add("")
    counts: dict[str, int] = {}
    for lk in locks:
        counts[lk.group] = counts.get(lk.group, 0) + 1
    add(f"  locks: {len(locks)} total  " + ", ".join(f"{g} {n}" for g, n in counts.items()))
    add(f"  volumes: {len(vols)}   runes: {len(RUNES)}   palette roles: {len(PALETTE)}")
    add("  triangle budgets: " + ", ".join(f"{k} {v}" for k, v in TRI_BUDGETS.items()))
    text = "\n".join(lines)
    print(text)
    return text


if __name__ == "__main__":
    summary()
