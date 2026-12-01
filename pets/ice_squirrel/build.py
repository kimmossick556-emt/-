"""Command line for the ice squirrel build.

::

    python3 -m pets.ice_squirrel.build blockout [--lod N] [--out-dir build/ice_squirrel/blockout]
    python3 -m pets.ice_squirrel.build compare  [--out-dir ...] [--tag final]
    python3 -m pets.ice_squirrel.build stats

``blockout`` assembles the creature, renders the standard view set in flat
palette mode and in clay mode (Cycles CPU), writes contact sheets
(``sheet_palette.png``, ``sheet_clay.png``), silhouette masks, a ``.blend`` and
``report.json``, and prints triangle counts per group.

``compare`` builds side-by-side sheets "ours | reference | silhouette overlay"
against the private reference images and prints silhouette IoU scores.  The
sheets contain reference art, so they are written OUTSIDE the repository
(``--compare-dir``, default: the session scratch directory) - never into it.

``stats`` prints triangle counts for all four LODs without rendering.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DEFAULT_OUT = os.path.join("build", "ice_squirrel", "blockout")
_SCRATCH = "/tmp/claude-0/-home-user--/c5422796-0e4e-5c21-9936-7659def706e0/scratchpad"
DEFAULT_REF_DIR = os.environ.get("ICE_SQUIRREL_REF_DIR", os.path.join(_SCRATCH, "ref"))
DEFAULT_COMPARE_DIR = os.environ.get("ICE_SQUIRREL_COMPARE_DIR", os.path.join(_SCRATCH, "blockout", "compare"))

VIEWS = ("front", "back", "left", "right", "top", "bottom", "hero_34", "back_34")

#: reference panels per view: (label, source image, crop box in source pixels, rotate_deg)
REFERENCES: dict[str, list[tuple[str, str, tuple[int, int, int, int] | None, int]]] = {
    "front": [("REF2 front", "ref2_model.png", (578, 38, 746, 248), 0),
              ("REF1 front (slight 3/4)", "ref1_sheet.png", (511, 41, 693, 212), 0)],
    "back": [("REF2 back", "ref2_model.png", (753, 37, 930, 248), 0),
             ("REF1 back", "ref1_sheet.png", (704, 43, 871, 215), 0)],
    "left": [("REF1 left", "ref1_sheet.png", (506, 237, 685, 419), 0),
             ("REF2 left (stretched pose)", "ref2_model.png", (946, 39, 1245, 250), 0)],
    "right": [("REF2 right", "ref2_model.png", (1257, 42, 1491, 249), 0)],
    # REF2 top view is drawn with the nose to the viewer's left: turn it nose-down
    "top": [("REF2 top (rotated)", "ref2_model.png", (580, 290, 766, 510), 90)],
    "bottom": [("REF2 bottom", "ref2_model.png", (789, 291, 954, 511), 0)],
    "hero_34": [("REF2 hero", "ref2_model.png", (22, 42, 557, 523), 0),
                ("REF2 3/4 view", "ref2_model.png", (987, 287, 1228, 512), 0),
                ("REF1 hero", "ref1_sheet.png", (5, 40, 492, 486), 0),
                ("REF3 concept", "ref3_concept.png", None, 0)],
    "back_34": [("REF2 back 3/4", "ref2_model.png", (1244, 288, 1507, 514), 0)],
}


def _log(msg: str) -> None:
    print(f"[ice_squirrel] {msg}", flush=True)


def _inside_repo(path: str) -> bool:
    path = os.path.realpath(path)
    return os.path.commonpath([path, os.path.realpath(REPO)]) == os.path.realpath(REPO)


def key_dimensions(asm) -> dict[str, float]:
    """Measured key dimensions of an assembly (meters)."""
    lo_all, hi_all = asm.bounds()
    lo_s, hi_s = asm.bounds(exclude=("ribbon",))
    lo_b, hi_b = asm.bounds(["body"])
    dims = {
        "height_total_no_ribbons": float(hi_s[2]),
        "height_with_ribbons": float(hi_all[2]),
        "width_no_ribbons": float(hi_s[0] - lo_s[0]),
        "width_with_ribbons": float(hi_all[0] - lo_all[0]),
        "length_no_ribbons": float(hi_s[1] - lo_s[1]),
        "length_with_ribbons": float(hi_all[1] - lo_all[1]),
        "body_mesh_height": float(hi_b[2]),
        "ground_min_z": float(lo_all[2]),
    }
    groups = asm.groups()
    for name, sel in (("ear", ["ear"]), ("cheek", ["cheek"]), ("ruff", ["ruff"]),
                      ("tail", ["tail_curl", "tail_lock"]), ("crest", ["crest"])):
        if all(g in groups for g in sel):
            lo, hi = asm.bounds(sel)
            dims[f"{name}_span_x"] = float(hi[0] - lo[0])
            dims[f"{name}_top_z"] = float(hi[2])
            dims[f"{name}_back_y"] = float(hi[1])
    return dims


def print_counts(asm) -> dict[str, int]:
    counts = asm.triangle_counts()
    _log(f"LOD{asm.lod}: {len(asm.parts)} parts, {asm.total_triangles} triangles")
    for g, n in counts.items():
        members = asm.groups()[g]
        _log(f"    {g:13s} {n:6d} tris   {len(members):3d} parts")
    return counts


def cmd_blockout(args) -> int:
    from petforge import bl, render

    from . import assemble as asm_mod
    from . import body, common

    t0 = time.perf_counter()
    out_dir = os.path.abspath(args.out_dir)
    shots = os.path.join(out_dir, "shots")
    os.makedirs(shots, exist_ok=True)
    asm = asm_mod.assemble(args.lod)
    counts = print_counts(asm)
    bad = common.roots_report(asm.parts, body.field(asm.bp))
    if bad:
        _log("locks with roots outside the body: " + ", ".join(f"{n} ({d * 1000:.1f} mm)" for n, d in bad))
    objs = asm_mod.to_blender(asm)
    everything = list(objs.values())
    blend = bl.save_blend(os.path.join(out_dir, f"ice_squirrel_blockout_lod{args.lod}.blend"))
    _log(f"assembled in {time.perf_counter() - t0:.1f}s; saved {blend}")

    views = [v for v in args.views.split(",") if v]
    kw = dict(resolution=args.resolution, samples=args.samples)
    t1 = time.perf_counter()
    palette = render.render_views(everything, views, shots, prefix="blockout", mode="material",
                                  masks=True, **kw)
    sheets = {}
    sheets["palette"] = render.contact_sheet(
        [(f"{k} - palette", v) for k, v in palette.items()], os.path.join(out_dir, "sheet_palette.png"),
        columns=4, cell=args.sheet_cell, title=f"ice squirrel blockout LOD{args.lod} - flat palette "
        f"({asm.total_triangles} tris)")
    clay = {}
    if not args.no_clay:
        clay = render.render_views(everything, views, shots, prefix="blockout", mode="clay", **kw)
        sheets["clay"] = render.contact_sheet(
            [(f"{k} - clay", v) for k, v in clay.items()], os.path.join(out_dir, "sheet_clay.png"),
            columns=4, cell=args.sheet_cell, title=f"ice squirrel blockout LOD{args.lod} - clay")
    _log(f"rendered {len(palette) + len(clay)} views in {time.perf_counter() - t1:.1f}s")

    report = {
        "lod": args.lod,
        "triangles": counts,
        "triangles_total": asm.total_triangles,
        "parts": len(asm.parts),
        "dimensions": key_dimensions(asm),
        "roots_outside_body": bad,
        "palette": palette,
        "clay": clay,
        "masks": {k: os.path.join(shots, f"blockout_{k}_mask.png") for k in palette},
        "sheets": sheets,
        "blend": blend,
    }
    with open(os.path.join(out_dir, "report.json"), "w") as f:
        json.dump(report, f, indent=1)
    for k, v in sheets.items():
        _log(f"sheet {k}: {v}")
    for k, v in report["dimensions"].items():
        _log(f"    {k:28s} {v:.4f}")
    return 0


def cmd_compare(args) -> int:
    from PIL import Image

    from petforge import render

    out_dir = os.path.abspath(args.out_dir)
    cmp_dir = os.path.abspath(args.compare_dir)
    if _inside_repo(cmp_dir):
        _log("refusing to write comparison sheets inside the repository (reference art is private)")
        return 2
    rep_path = os.path.join(out_dir, "report.json")
    if not os.path.exists(rep_path):
        _log(f"no report at {rep_path}; run the 'blockout' command first")
        return 2
    with open(rep_path) as f:
        report = json.load(f)
    ref_cache = os.path.join(cmp_dir, "_ref")
    os.makedirs(ref_cache, exist_ok=True)
    scores: dict[str, float] = {}
    for view, refs in REFERENCES.items():
        ours = report["palette"].get(view)
        if ours is None or not os.path.exists(ours):
            continue
        items = []
        for label, src, box, rot in refs:
            src_path = os.path.join(args.ref_dir, src)
            if not os.path.exists(src_path):
                _log(f"missing reference {src_path}; skipped")
                continue
            ref = Image.open(src_path).convert("RGB")
            if box is not None:
                ref = ref.crop(box)
            if rot:
                ref = ref.rotate(rot, expand=True)
            tmp = os.path.join(ref_cache, f"{view}_{len(items)}.png")
            ref.save(tmp)
            items.append((f"{view} vs {label}", ours, tmp, report["masks"][view]))
        if not items:
            continue
        res = render.comparison_sheet(items, os.path.join(cmp_dir, f"{args.tag}_{view}.png"),
                                      height=args.height, title=f"ice squirrel blockout - {view}")
        scores.update(res["iou"])
        _log(f"{view}: " + ", ".join(f"{k.split(' vs ')[1]} IoU {v:.3f}" for k, v in res["iou"].items()))
    with open(os.path.join(cmp_dir, f"{args.tag}_iou.json"), "w") as f:
        json.dump(scores, f, indent=1)
    _log(f"comparison sheets: {cmp_dir}/{args.tag}_*.png")
    return 0


def cmd_stats(args) -> int:
    from . import assemble as asm_mod

    for lod in range(4):
        asm = asm_mod.assemble(lod)
        print_counts(asm)
        budget = asm.bp.TRI_BUDGETS[f"LOD{lod}"]
        _log(f"    budget {budget}: {'ok' if asm.total_triangles <= budget else 'OVER'}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m pets.ice_squirrel.build", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="command", required=True)

    b = sub.add_parser("blockout", help="assemble, render view sets, write sheets + .blend")
    b.add_argument("--lod", type=int, default=0, choices=range(4))
    b.add_argument("--out-dir", default=DEFAULT_OUT)
    b.add_argument("--resolution", type=int, default=768)
    b.add_argument("--samples", type=int, default=12)
    b.add_argument("--views", default=",".join(VIEWS))
    b.add_argument("--sheet-cell", type=int, default=512)
    b.add_argument("--no-clay", action="store_true", help="skip the clay render set")
    b.set_defaults(func=cmd_blockout)

    c = sub.add_parser("compare", help="comparison sheets against the reference images (outside the repo)")
    c.add_argument("--out-dir", default=DEFAULT_OUT, help="blockout output directory to compare")
    c.add_argument("--compare-dir", default=DEFAULT_COMPARE_DIR)
    c.add_argument("--ref-dir", default=DEFAULT_REF_DIR)
    c.add_argument("--tag", default="final", help="file name prefix of the sheets")
    c.add_argument("--height", type=int, default=420)
    c.set_defaults(func=cmd_compare)

    s = sub.add_parser("stats", help="triangle counts for all LODs")
    s.set_defaults(func=cmd_stats)

    args = ap.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
