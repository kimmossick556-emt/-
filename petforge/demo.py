"""petforge demo - builds a small test creature and renders contact sheets.

Run with::

    python3 -m petforge.demo                 # writes build/demo/*.png + demo.blend
    python3 -m petforge.demo --out some/dir --resolution 640

The scene exercises the whole toolkit: a smooth-blended SDF body (meshed,
quad-remeshed symmetric, re-projected), fur locks of several kinds (flat
spiral curls, a rolled curl, mirrored fans of ear feathers, a shingled chest
ruff row) and thin wind ribbons; then clay / wire / attribute renders from
several camera presets, an LOD strip and labeled contact sheets.

It doubles as the reference for how modelling scripts use the API.
"""
from __future__ import annotations

import argparse
import math
import os
import time

import numpy as np

from . import curves as cv
from . import locks, meshing, sdf


# ---------------------------------------------------------------------------
# scene description (numpy only)
# ---------------------------------------------------------------------------

def build_body_scene() -> sdf.Scene:
    """A chubby test body: torso, head, four stubby legs, tail core."""
    sc = sdf.Scene()
    sc.add("torso", sdf.ellipsoid((0.066, 0.082, 0.062)).at((0.0, 0.02, 0.078)))
    sc.add("head", sdf.ellipsoid((0.074, 0.066, 0.064)).at((0.0, -0.055, 0.168)), blend=0.035)
    sc.add("cheek", sdf.sphere(0.03).at((0.05, -0.07, 0.15)), blend=0.03, mirror=True)
    sc.add("leg_front", sdf.round_cone((0.036, -0.045, 0.06), (0.04, -0.06, 0.014), 0.024, 0.017),
           blend=0.02, mirror=True)
    sc.add("leg_hind", sdf.round_cone((0.05, 0.05, 0.05), (0.056, 0.03, 0.016), 0.03, 0.02),
           blend=0.025, mirror=True)
    sc.add("tail_core", sdf.spline_tube([(0, 0.08, 0.07), (0, 0.13, 0.10), (0, 0.15, 0.17)],
                                        [0.03, 0.034, 0.026]), blend=0.025)
    sc.add("eye_socket", sdf.sphere(0.014).at((0.034, -0.118, 0.172)), op="subtract",
           blend=0.006, mirror=True)
    return sc


def build_lock_specs() -> list[locks.LockSpec]:
    """Locks of every kind the toolkit offers."""
    specs: list[locks.LockSpec] = []

    # -- big tail plumes ending in flat spiral curls (flat faces look sideways)
    tail_main = locks.LockSpec(
        name="tail_curl_main", group="tail", color_role="tail",
        spine=[(0.0, 0.13, 0.14), (0.0, 0.20, 0.25), (0.0, 0.29, 0.31)],
        width=0.085, thickness=0.034, width_profile="plume", up=(1.0, 0.0, 0.0),
        curl=locks.Curl(turns=2.0, decay=0.42, direction=1, lift=0.008),
        bone="tail_main",
    )
    specs.append(tail_main)
    specs.append(locks.LockSpec(
        name="tail_curl_low.L", group="tail", color_role="tail",
        spine=[(0.03, 0.12, 0.10), (0.07, 0.20, 0.10), (0.10, 0.27, 0.07)],
        width=0.065, thickness=0.028, width_profile="plume", up=(0.55, 0.1, 0.8),
        curl=locks.Curl(turns=1.75, decay=0.42, direction=1, lift=0.006),
        bone="tail_low",
    ))
    # -- a lock that rolls up like a fern fiddlehead
    specs.append(locks.LockSpec(
        name="tail_roll", group="tail", color_role="tail",
        spine=[(0.0, 0.14, 0.17), (0.0, 0.17, 0.27), (0.0, 0.16, 0.36)],
        width=0.05, thickness=0.02, width_profile="plume", up=(0.0, 1.0, 0.0),
        curl=locks.Curl(turns=1.5, mode="roll", direction=-1, decay=0.5),
    ))

    # -- ear: fan of feather locks, built once on the left and mirrored
    feather = locks.LockSpec(
        name="ear_feather", group="ear", color_role="ear_back",
        spine=[(0.043, -0.045, 0.215), (0.060, -0.030, 0.262), (0.066, -0.004, 0.305)],
        width=0.036, width_profile="feather", up=(0.2, -1.0, 0.15), ridge=0.35,
    )
    ear = locks.fan(
        feather, 5, origin=(0.043, -0.045, 0.215), axis=(0.0, -1.0, 0.25),
        start_deg=-58.0, end_deg=36.0,
        scale=lambda u: 0.72 + 0.4 * math.sin(math.pi * (0.15 + 0.7 * u)),
        angle_jitter_deg=3.0, spine_jitter=0.004, seed=7, name="ear_feather",
    )
    specs.extend(ear)
    # centre crest: three darker tufts between the ears (on the mirror plane)
    crest = locks.LockSpec(
        name="crest", group="crest", color_role="crest",
        spine=[(0.0, -0.06, 0.225), (0.0, -0.045, 0.262), (0.0, -0.012, 0.288)],
        width=0.03, width_profile="leaf", up=(0.0, -1.0, 0.3),
    )
    specs.append(crest)

    # -- chest ruff: shingled row of tufts along an arc across the chest
    tuft = locks.LockSpec(
        name="ruff", group="ruff", color_role="fur_white",
        spine=cv.bent_spine(0.055, bend_up_deg=38.0), spine_kind="polyline",
        width=0.036, width_profile="tuft", belly=0.2,
    )
    guide = cv.arc((0.0, -0.01, 0.118), 0.062, -160.0, -20.0)
    centre = np.array([0.0, -0.01, 0.118])

    def outward(u, point, tangent):
        d = point - centre
        d[2] = 0.0
        return d / np.linalg.norm(d)

    ruff = locks.row(
        tuft, guide, 7,
        forward=lambda u, p, t: 0.35 * outward(u, p, t) + np.array([0.0, 0.0, -1.0]),
        up=outward, tilt_deg=14.0, stagger=0.003,
        scale=lambda u: 0.85 + 0.3 * math.sin(math.pi * u), spine_jitter=0.003, seed=3,
    )
    # mirror what was modelled on the left only (ear fan, low tail curl); centre
    # locks (main tail curl, roll, crest) are detected and stay single
    specs = locks.mirror_specs(specs)
    # the ruff row already spans both sides of the chest, so it is not mirrored
    specs.extend(ruff)

    # -- wind ribbons: thin translucent crescent blades (not mirrored)
    hub = np.array([0.0, 0.07, 0.13])

    def away_from_hub(points: np.ndarray) -> np.ndarray:
        return points - hub

    ring = cv.arc(hub, 0.2, -70.0, 190.0, normal=(0.25, -0.2, 1.0), n=64)
    specs.append(locks.LockSpec(
        name="wind_ring", group="wind", color_role="wind", spine=ring, spine_kind="polyline",
        width=0.04, ribbon=True, width_profile="blade", up=away_from_hub, up_mode="track",
        twist=math.radians(50.0),
    ))
    swoosh = cv.s_curve((-0.16, -0.05, 0.05), (0.14, 0.26, 0.30), 0.06, side=(0.3, -0.5, 1.0), n=64)
    specs.append(locks.LockSpec(
        name="wind_swoosh", group="wind", color_role="wind", spine=swoosh, spine_kind="polyline",
        width=0.034, ribbon=True, width_profile="blade", up=(-0.6, -0.6, 0.5),
        twist=math.radians(110.0),
    ))
    return specs


GROUP_COLORS = {
    "body": (0.86, 0.88, 0.95),
    "tail": (0.80, 0.86, 1.0),
    "ear": (0.32, 0.48, 0.92),
    "crest": (0.20, 0.32, 0.75),
    "ruff": (0.95, 0.96, 1.0),
    "wind": (0.45, 0.80, 1.0),
}


# ---------------------------------------------------------------------------
# Blender part
# ---------------------------------------------------------------------------

def run(out_dir: str = "build/demo", resolution: int = 640, samples: int = 12,
        cell: float = 0.0025, target_faces: int = 3000, verbose: bool = True) -> dict:
    """Build the demo scene in Blender, render everything, return a report dict."""
    from . import bl, render

    def log(msg: str) -> None:
        if verbose:
            print(f"[petforge.demo] {msg}", flush=True)

    t_all = time.perf_counter()
    out_dir = os.path.abspath(out_dir)
    shots = os.path.join(out_dir, "shots")
    os.makedirs(shots, exist_ok=True)
    report: dict = {"out_dir": out_dir, "timings": {}}
    bl.reset_scene()

    # ---- base body: SDF -> marching cubes -> symmetric quad remesh
    t0 = time.perf_counter()
    scene = build_body_scene()
    hi = meshing.mesh_sdf(scene, cell=cell, verbose=verbose)
    base = meshing.quad_remesh(hi, target_faces, field=scene, symmetric=True, verbose=verbose)
    base.attrs["part"] = scene.dominant_part(base.vertices).astype(np.int32)
    report["timings"]["body"] = time.perf_counter() - t0
    report["body"] = {"hi_tris": hi.n_tris, "base_quads": base.n_quads, "base_tris": base.n_tris,
                      "method": base.info["method"], "watertight": base.info["watertight"]}
    body_obj = bl.mesh_object("body", base, collection="body", color=GROUP_COLORS["body"])

    # ---- locks
    t0 = time.perf_counter()
    specs = build_lock_specs()
    lods = {lod: locks.build_locks(specs, lod=lod) for lod in range(locks.LOD_COUNT)}
    report["timings"]["locks_all_lods"] = time.perf_counter() - t0
    report["locks"] = {
        "count": len(specs),
        "triangles_per_lod": [int(sum(m.triangle_count for m in lods[l])) for l in range(locks.LOD_COUNT)],
    }
    log(f"{len(specs)} locks, triangles per LOD: {report['locks']['triangles_per_lod']}")

    lock_objs = {}
    for lod, meshes in lods.items():
        objs = []
        for m in meshes:
            name = m.name if lod == 0 else f"{m.name}_lod{lod}"
            coll = m.group if lod == 0 else f"lod{lod}"
            objs.append(bl.mesh_object(name, m, collection=coll, color=GROUP_COLORS.get(m.group)))
        lock_objs[lod] = objs
    by_name = {o.name: o for o in lock_objs[0]}
    everything = [body_obj] + lock_objs[0]
    bl.save_blend(os.path.join(out_dir, "demo.blend"))

    # ---- renders
    t0 = time.perf_counter()
    res = (resolution, resolution)
    kw = dict(resolution=res, samples=samples)
    sheets: dict[str, str] = {}

    clay = render.render_views(everything, ["front", "left", "back", "top", "hero_34", "back_34"],
                               shots, prefix="demo", mode="clay", masks=True, **kw)
    sheets["clay"] = render.contact_sheet(
        [(f"{k} - clay", v) for k, v in clay.items()], os.path.join(out_dir, "demo_clay.png"),
        columns=3, title="petforge demo - clay",
    )

    wire = render.render_views(everything, ["hero_34", "left"], shots, prefix="demo", mode="wire", **kw)
    flat = render.render_view(everything, "hero_34", os.path.join(shots, "demo_hero_34_flat.png"),
                              mode="flat", **kw)
    side = render.render_view(lock_objs[0], "hero_34", os.path.join(shots, "demo_hero_34_side.png"),
                              mode="attr:side", **kw)
    body_wire = render.render_view([body_obj], "hero_34", os.path.join(shots, "demo_body_wire.png"),
                                   mode="wire", **kw)
    body_front = render.render_view([body_obj], "front", os.path.join(shots, "demo_body_front_wire.png"),
                                    mode="wire", **kw)
    sheets["wire"] = render.contact_sheet(
        [("hero_34 - wire", wire["hero_34"]), ("left - wire", wire["left"]),
         ("hero_34 - flat palette", flat["path"]),
         ("base mesh - wire", body_wire["path"]), ("base mesh front - wire", body_front["path"]),
         ("locks - attr:side (top white / underside blue)", side["path"])],
        os.path.join(out_dir, "demo_wire.png"), columns=3, title="petforge demo - wire / palette / attributes",
    )

    # close-ups of single locks
    close = []
    wide = (int(resolution * 1.25), resolution)
    targets = [
        ("flat spiral curl", [by_name["tail_curl_main"]], "left"),
        ("flat spiral curl 3/4", [by_name["tail_curl_main"]], render.camera_preset("q", 62.0, 20.0)),
        ("rolled curl", [by_name["tail_roll"]], "left"),
        ("ear feather fan", [o for n, o in by_name.items() if n.startswith("ear_feather") and n.endswith(".L")], "front"),
        ("chest ruff row", [o for n, o in by_name.items() if n.startswith("ruff")], "front"),
        ("wind ribbons", [o for n, o in by_name.items() if n.startswith("wind")], "hero_34"),
    ]
    for i, (label, objs, view) in enumerate(targets):
        for mode in ("clay", "wire"):
            r = render.render_view(objs, view, os.path.join(shots, f"close_{i}_{mode}.png"),
                                   mode=mode, resolution=wide, samples=samples)
            close.append((f"{label} - {mode}", r["path"]))
    sheets["closeups"] = render.contact_sheet(
        close, os.path.join(out_dir, "demo_closeups.png"), columns=4, title="petforge demo - lock close-ups",
    )

    # LOD strip (locks only)
    lod_items = []
    framing = {}
    for lod in range(locks.LOD_COUNT):
        tri = report["locks"]["triangles_per_lod"][lod]
        for mode in ("clay", "wire"):
            r = render.render_view(lock_objs[lod], "hero_34", os.path.join(shots, f"lod{lod}_{mode}.png"),
                                   mode=mode, resolution=res, samples=samples, **framing)
            if not framing:
                framing = {"center": r["center"]}
            lod_items.append((f"LOD{lod} {mode} - {tri} tris", r["path"]))
    sheets["lods"] = render.contact_sheet(
        lod_items[0::2] + lod_items[1::2], os.path.join(out_dir, "demo_lods.png"),
        columns=4, title="petforge demo - lock LODs",
    )
    report["timings"]["renders"] = time.perf_counter() - t0
    report["timings"]["total"] = time.perf_counter() - t_all
    report["sheets"] = sheets
    log(f"timings: { {k: round(v, 2) for k, v in report['timings'].items()} }")
    for k, v in sheets.items():
        log(f"sheet {k}: {v}")
    return report


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", default="build/demo", help="output directory (default build/demo)")
    ap.add_argument("--resolution", type=int, default=640, help="pixels per view")
    ap.add_argument("--samples", type=int, default=12, help="Cycles samples (denoised)")
    args = ap.parse_args(argv)
    run(args.out, args.resolution, args.samples)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
