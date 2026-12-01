# petforge

Procedural modelling toolkit for stylized game pets: smooth plush bodies from
signed-distance fields plus explicit anime-hair "lock" meshes for fur, feathers,
tails and wind ribbons.  Plain Python + numpy; Blender 5.x (`import bpy`) is
only needed for remeshing, `.blend` output and renders.

```
python3 -m pytest -q tests        # ~6 s, Blender tests are skipped without bpy
python3 -m petforge.demo          # ~2 min: build/demo/*.png + demo.blend
```

## Conventions

* Meters.  Z up, the creature faces **-Y**, its left side is **+X**, feet on Z=0.
* Frames along a lock: `(T, N, B)`, `B = T x N`.  `N` = normal of the flat *top*
  face (aim it with `LockSpec.up`), `B` = width direction.
* Canonical lock space (prototypes for `place` / `row`): root at the origin,
  length along +Y, top face +Z, width along X.
* Everything is deterministic: random variation always takes a `seed`.
* One Blender job = one `python3` process, started with `bl.reset_scene()`.
  Only Cycles on CPU works here (EEVEE / Workbench crash headless).

## Modules

| module | needs | what |
|---|---|---|
| `curves` | numpy | splines, arc-length resampling, rotation-minimizing frames, arcs, S-curves, spirals, jitter |
| `locks` | numpy | `LockSpec` -> watertight lock mesh at 4 LODs, fans / rows / mirrors |
| `sdf` | numpy | primitives, transforms, smooth booleans, `Scene` with part weights |
| `mesh` | numpy | `MeshData` container, merge, watertight / volume / degenerate checks |
| `meshing` | scikit-image (+bpy) | `mesh_sdf` marching cubes, `quad_remesh` (QuadriFlow / voxel), `reproject` |
| `bl` | bpy | numpy <-> Blender meshes, materials, collections, save |
| `render` | bpy + Pillow | Cycles verification renders, contact sheets, reference comparison + IoU |

## Body: SDF -> quad base mesh

```python
from petforge import sdf, meshing, bl

sc = sdf.Scene()
sc.add("torso", sdf.ellipsoid((0.066, 0.082, 0.062)).at((0, 0.02, 0.078)))
sc.add("head",  sdf.ellipsoid((0.074, 0.066, 0.064)).at((0, -0.055, 0.168)), blend=0.035)
sc.add("leg_front", sdf.round_cone((0.036, -0.045, 0.06), (0.04, -0.06, 0.014), 0.024, 0.017),
       blend=0.02, mirror=True)                     # -> parts "leg_front.L" (+X) and "leg_front.R"
sc.add("eye_socket", sdf.sphere(0.014).at((0.034, -0.118, 0.172)),
       op="subtract", blend=0.006, mirror=True)

hi   = meshing.mesh_sdf(sc, cell=0.002)                         # watertight triangles, exact surface
base = meshing.quad_remesh(hi, 6000, field=sc, symmetric=True)  # all-quad, X-symmetric, re-projected
w    = sc.weights(base.vertices)                                # (V, n_parts), columns = sc.part_names
obj  = bl.mesh_object("body", base, collection="body")
```

* Primitives: `sphere(r)`, `ellipsoid(radii)`, `capsule(a, b, r)`, `round_cone(a, b, r1, r2)`,
  `spline_tube(points, radii)`, `rounded_box(half, radius)`, `torus(major, minor, axis=)`.
* Chain transforms in reading order: `.scaled(s).rotated((rx, ry, rz)).at(pos)` (Euler degrees, XYZ),
  `.mirrored_x()`, `.symmetric_x(k)`, `.offset(d)`; compound nodes `sdf.blend(a, b, k=)`,
  `sdf.subtract(a, b, k=)`, `sdf.intersect(a, b, k=)`.
* `blend` = fillet radius in meters (surfaces whose distances differ by less than it are rounded,
  at most `blend / 4` deep).  Parts combine in the order they are added.
* Queries on any node: `sc(points)`, `sc.gradient`, `sc.normal`, `sc.project(points)` (Newton onto
  the surface), `sc.raycast(origin, direction)` (find the skin point for a lock root), `sc.bounds()`.
  On a `Scene`: `evaluate(points, weights=True)`, `weights`, `dominant_part`, `part_names`.

## Fur: locks

```python
from petforge import locks, curves as cv

tail = locks.LockSpec(
    name="tail_curl_01", group="tail", color_role="tail_white", bone="tail_a",
    spine=[(0, 0.13, 0.14), (0, 0.20, 0.25), (0, 0.29, 0.31)],   # Catmull-Rom control points
    width=0.085, thickness=0.034, width_profile="plume",
    up=(1, 0, 0),                                   # flat face looks toward +X
    curl=locks.Curl(turns=2.0, decay=0.42, direction=1, lift=0.008),
)
mesh = locks.build_lock(tail, lod=0)                # LockMesh (a MeshData)
locks.lock_triangle_count(tail, lod=0)              # without building

ear = locks.fan(feather, 5, origin=ear_root, axis=(0, -1, 0.25), start_deg=-58, end_deg=36,
                scale=lambda u: 0.7 + 0.4 * math.sin(math.pi * u), spine_jitter=0.004, seed=7)
ruff = locks.row(tuft_proto, guide_curve, 7, forward=down_and_out, up=outward, tilt_deg=14)
specs = locks.mirror_specs(ear + ruff + [tail])     # adds .L/.R pairs, centre locks stay single
meshes = locks.build_locks(specs, lod=0)            # ids assigned in list order (L = n, R = n + 1)
merged = locks.merge_locks(meshes)                  # one MeshData, info["locks"] = table
```

`LockSpec` fields (all lengths in meters):

| field | meaning |
|---|---|
| `name`, `group`, `color_role`, `bone`, `meta`, `lock_id` | bookkeeping tags |
| `spine`, `spine_kind` | control points; `"catmull"` (default), `"bezier"` (3k+1 points) or `"polyline"` (ready curve) |
| `width`, `thickness` | maximum full width / thickness (`thickness=None`: 30 % of width, ribbons 5 %) |
| `width_profile`, `thickness_profile` | name from `locks.PROFILES` (`leaf`, `feather`, `tuft`, `plume`, `blade`, `needle`, `constant`), callable `f(s)`, constant or `[(s, value), ...]`; `locks.leaf_profile(root, peak, tip_power)` builds custom ones |
| `ridge`, `belly`, `edge` | lens cross-section: top crease 0..1, share of thickness below the spine (0 = flat underside), edge sharpness |
| `up`, `up_mode`, `up_end` | top-face hint: vector, per-key vectors or callable (`locks.away_from(centre)`); `"root"` = rotation-minimizing, `"ends"` = also match the end, `"track"` = follow everywhere |
| `twist` | extra roll about the spine: total radians or `[(s, radians), ...]` |
| `curl` | `Curl(turns, decay, mode="flat"|"roll", direction=+1|-1, start_radius, end_radius, plane_normal, kind="log"|"archimedean", lift, fill, tip_fraction, profile_end)` |
| `root`, `tip` | `"auto"`, `"cap"` (flat closed cap) or `"point"` |
| `segments`, `detail`, `ring`, `ring_bottom` | LOD0 resolution: spans (`None` = automatic), accuracy multiplier, ring vertices (even, default 8) |
| `ribbon` | thin wind-ribbon blade: still a closed shell, diamond section with 4 ring vertices |

Output (`LockMesh`): `vertices`, `quads`, `tris` (fans at the ends), smooth `normals`, attributes
`lock_id`, `s` (0 root .. 1 tip), `t` (0..1 around; 0 = underside centre = UV seam, 0.25 = +B edge,
0.5 = top centre), `side` (+1 top .. -1 underside), per-corner UVs `quad_uv` / `tri_uv` (`u = t`,
`v = s`: one unit rectangle per lock, `rect_size` = true girth x length), plus `stations`, `spine`,
`spine_tangents/normals/binormals`, `half_width` for rigging.

Curls: `mode="flat"` winds the lock like a snail shell in the plane of its flat face (the design's
big spiral curls); `mode="roll"` rolls it up like a fern fiddlehead.  Width inside the curl follows
the spiral so neighbouring turns just touch (`fill=1`); `fill<=0.9` leaves a clean gap, `lift` turns
it into a cone.  Use `width_profile="plume"` (or any profile that is still wide at `profile_end`).

LODs: 100 / 60 / 35 / 20 % of the spans and 8 / 6 / 4 / 4 ring vertices, stations placed for equal
silhouette error.  Typical triangle counts LOD0..3: simple lock 208 / 96 / 40 / 24, two-turn curl
lock 720 / 324 / 128 / 96, long wind ribbon 200-330 / 130-200 / 70-110 / 40-64.

Limits: rings never fold (half-width is clamped to 85 % of the bend radius, so very tight bends
come out narrower than asked).  Touching curl turns (`fill=1`) interpenetrate by a hair; LOD2/3
widen the band on purpose.  Locks may freely intersect each other and the body.

## Blender helpers and renders

```python
from petforge import bl, render

bl.reset_scene()
objs = [bl.mesh_object(m.name, m, collection=m.group) for m in meshes] + [body_obj]
shots = render.render_views(objs, ["front", "left", "back", "top", "hero_34"], "build/shots",
                            prefix="blockout", mode="clay", masks=True)
render.contact_sheet([(k, v) for k, v in shots.items()], "build/shots/sheet.png", title="blockout")

# reference comparison - write OUTSIDE the repository (reference art is private)
res = render.comparison_sheet(
    [("front", shots["front"], ("/path/ref_sheet.png", (578, 40, 752, 246))),   # (path, crop box)
     ("hero_34", shots["hero_34"], "/path/concept.png")],
    "/tmp/scratch/compare.png")
res["iou"]            # {"front": 0.55, ...} silhouette IoU after aligning bounding boxes
bl.save_blend("build/blockout.blend")
```

* Views: `front back left right top bottom` (orthographic, shared scale in `render_views`),
  `hero_34`, `back_34`, `front_34_r` (perspective), or `render.camera_preset(name, azimuth, elevation)`.
* Modes: `clay`, `wire` (real polygon edges), `flat` (object colours), `material` (own materials),
  `attr:NAME` (float attribute ramp, e.g. `attr:side`), `silhouette` (alpha mask).
* Defaults: 768 px, 12 samples + OpenImageDenoise, gray design-sheet backdrop, fast 2D ground
  shadow (`ground="catcher"` ray-traces it instead), `transparent=True` keeps alpha.
* `bl`: `mesh_object`, `read_mesh`, `join_objects`, `duplicate_object`, `delete_objects`,
  `flat_material`, `attribute_material`, `assign_material`, `ensure_collection`, `save_blend`.

## Timings (4 CPU cores)

| step | time |
|---|---|
| `build_locks` | about 2 ms per lock and LOD (100 locks x 4 LODs < 1 s) |
| `mesh_sdf`, 0.3 m creature at 2 mm (≈ 90k triangles) | 2.5 s |
| `quad_remesh` QuadriFlow to 3k / 5k / 12k faces | 1-2 s (symmetric) / 4 s / 10 s |
| `quad_remesh` voxel fallback, 5k faces | 0.6 s |
| `render_view` 768 px clay or wire | about 5 s (silhouette 0.3 s) |
