"""Render registered orthographic clay views once; overlays are drawn later with PIL."""
import sys, os, json
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")))
import bpy, numpy as np
from petforge import render
name, work = sys.argv[1], sys.argv[2]
bpy.ops.wm.open_mainfile(filepath=os.path.join(work, f"{name}_lo_baked.blend"))
o = bpy.data.objects[name]
views = {}
for v in ["left", "right", "front", "top", "back"]:
    r = render.render_view([o], v, os.path.join(work, f"basis_{v}.png"), mode="clay", resolution=1000, samples=6, ground=False)
    views[v] = r
for v, c, s in [("left", (0, -0.40, 0.53), 0.30), ("front", (0, -0.40, 0.53), 0.30), ("top", (0, -0.40, 0.53), 0.30)]:
    r = render.render_view([o], v, os.path.join(work, f"basis_head_{v}.png"), mode="clay", resolution=1000, samples=6, ground=False, ortho_scale=s, center=c)
    views["head_" + v] = r
for k, r in views.items():
    p = render._resolve_view(r["view"])
    x, y, z = render._camera_axes(p)
    r["axes"] = [x.tolist(), y.tolist(), z.tolist()]
json.dump(views, open(os.path.join(work, "basis.json"), "w"), indent=1)
