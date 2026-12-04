import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")))
import bpy
from petforge import render
name, work = sys.argv[1], sys.argv[2]
out = {}
for tag, fn in [("orig", f"{name}_lo.blend"), ("baked", f"{name}_lo_baked.blend"), ("hi", f"{name}_lo.blend")]:
    bpy.ops.wm.open_mainfile(filepath=os.path.join(work, fn))
    o = bpy.data.objects[name + ("_hi" if tag == "hi" else "")]
    o.hide_render = False
    cam = render.camera_preset("face", -35, 8, ortho=True)
    r = render.render_view([o], cam, os.path.join(work, f"cmp_{tag}.png"), mode="material", resolution=700, samples=16, ortho_scale=0.3, center=(0.0, -0.40, 0.50))
    out[tag] = r["path"]
render.contact_sheet([(k, out[k]) for k in ("hi", "orig", "baked")], os.path.join(work, f"{name}_normal_cmp.png"), title=name + ": 2M original | 20k + original normal | 20k + baked normal")
