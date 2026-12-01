"""Head fur: ears (feather fans), inner-ear tufts, crest, brow tufts, cheek fluff.

All locks come from ``blueprint.EAR_LOCKS``, ``CREST_LOCKS`` and
``CHEEK_LOCKS``; symmetric ones are modelled on the creature's left and
mirrored exactly.

* Ear and crest feathers are free blades: only their roots are pushed below
  the head surface.
* Brow tufts, inner-ear tufts and cheek tufts are draped: they run just above
  the skin and their tips stick out (``common.draped_lock(..., free=True)``).

Groups: ``ear``, ``ear_tuft``, ``crest``, ``brow``, ``cheek``.
``specs(bp, lod=0)`` returns the ``LockSpec`` list, ``build(bp, lod=0)`` the parts.
"""
from __future__ import annotations

import numpy as np

from petforge import locks

from . import body, common
from .common import Part

#: cross-section tuning per group: (ridge, belly, edge)
_SECTION = {
    "ear": (0.5, 0.2, 1.6),
    "ear_tuft": (0.2, 0.3, 1.3),
    "crest": (0.45, 0.25, 1.5),
    "brow": (0.25, 0.2, 1.4),
    "cheek": (0.2, 0.3, 1.25),
}
#: groups whose lock tips are painted white in the flat preview: s where the tip starts
_WHITE_TIPS = {"ear": 0.74, "crest": 0.84}
#: groups that are draped over the head surface (offset above the skin, meters)
_DRAPED = {"brow": 0.0015, "cheek": 0.002, "ear_tuft": 0.0015}


def specs(bp, lod: int = 0) -> list[locks.LockSpec]:
    """Lock specs of the head fur (left / right pairs adjacent)."""
    sc = body.field(bp)
    out: list[locks.LockSpec] = []
    for lk in list(bp.EAR_LOCKS) + list(bp.CREST_LOCKS) + list(bp.CHEEK_LOCKS):
        ridge, belly, edge = _SECTION.get(lk.group, (0.2, 0.3, 1.4))
        meta = {"color_back": lk.color_back, "note": lk.note}
        if lk.group in _WHITE_TIPS and lk.color_front != "fur_white":
            meta.update({"color_tip": "fur_white", "tip_start": _WHITE_TIPS[lk.group]})
        if lk.group in _DRAPED:
            spec = common.draped_lock(
                lk.name, np.asarray(lk.spine), sc, width=lk.width, thickness=lk.thickness,
                offset=_DRAPED[lk.group], free=True, width_profile=lk.profile, ridge=ridge,
                belly=belly, edge=edge, group=lk.group, color_role=lk.color_front, bone=lk.bone,
                meta=meta,
            )
        else:
            spec = common.lock_spec(lk, ridge=ridge, belly=belly, edge=edge, meta=meta)
            spec = common.bury_root(spec, sc)
        out.extend(common.mirror_pair(spec) if lk.mirror else [spec])
    return out


def build(bp, lod: int = 0) -> list[Part]:
    """Ear, crest, brow and cheek lock parts."""
    return common.lock_parts(specs(bp, lod), lod)
