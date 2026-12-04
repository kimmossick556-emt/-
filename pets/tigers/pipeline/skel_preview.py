"""Side/front x-ray of the anatomical skeleton over the reposed mesh, plus a delivery sheet."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")))
import bpy, numpy as np
from petforge import render
from PIL import Image, ImageDraw, ImageFont
name, work, out, prev = sys.argv[1:5]
bpy.ops.wm.open_mainfile(filepath=os.path.join(out, f"{name}_rigged.blend"))
mesh = [o for o in bpy.data.objects if o.type == "MESH"][0]
arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
arm.data.pose_position = "REST"
bones = {b.name: (np.array(b.head_local), np.array(b.tail_local)) for b in arm.data.bones if b.use_deform and b.name != "root"}
GROUPS = [("axial: pelvis/lumbar/thorax/cervical", ("pelvis", "lumbar", "thorax", "cervical"), (255, 214, 64)),
          ("skull + mandible", ("skull", "mandible"), (255, 120, 200)),
          ("tail: caudal_01-06", ("caudal",), (190, 140, 255)),
          ("forelimb: scapula/humerus/radius_ulna/metacarpus/phalanges", ("scapula", "humerus", "radius_ulna", "metacarpus", "phalanges_fore"), (80, 220, 255)),
          ("hindlimb: femur/tibia_fibula/metatarsus/phalanges", ("femur", "tibia_fibula", "metatarsus", "phalanges_hind"), (120, 255, 140))]
def color(bn):
    for _, keys, c in GROUPS:
        if bn.startswith(keys): return c
    return (255, 255, 255)
try:
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 15)
except Exception:
    font = ImageFont.load_default()
shots = []
for view, axis, sign, side in (("left", 1, 1, ".R"), ("front", 0, 1, None)):
    r = render.render_view([mesh], view, os.path.join(prev, f"{name}_xr_{view}.png"), mode="material", resolution=900, samples=10)
    s, c = r["ortho_scale"], np.array(r["center"])
    im = Image.open(r["path"]).convert("RGB")
    im = Image.blend(im, Image.new("RGB", im.size, (40, 42, 48)), 0.45)
    W, H = im.size
    def px(p):
        return (W / 2 + sign * (p[axis] - c[axis]) / s * W, H / 2 - (p[2] - c[2]) / s * W)
    d = ImageDraw.Draw(im)
    order = sorted(bones, key=lambda b: (side is not None and b.endswith(side)) * -1)  # far-side limbs first
    for bn in order:
        h, t = bones[bn]
        far = side is not None and bn.endswith(side)
        col = tuple(int(v * (0.45 if far else 1)) for v in color(bn))
        wdt = 4 if far else 7
        d.line([px(h), px(t)], fill=(15, 15, 18), width=wdt + 4)
        d.line([px(h), px(t)], fill=col, width=wdt)
        for p in (h, t):
            x, y = px(p); rr = 4 if far else 6
            d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=col, outline=(15, 15, 18), width=2)
    if view == "left":
        y0 = 12
        for label, _, col in GROUPS:
            d.rectangle([12, y0 + 3, 30, y0 + 15], fill=col); d.text((38, y0), label, fill=(240, 240, 240), font=font); y0 += 22
        d.text((12, H - 28), f"{len(bones) + 1} bones (root + {len(bones)} anatomical)", fill=(240, 240, 240), font=font)
    p = os.path.join(prev, f"{name}_skeleton_{view}.png"); im.save(p)
    shots.append((f"skeleton {view}", p))
shots.append(("natural stance", os.path.join(work, "viz", f"{name}_natural_hero_34.png")))
shots.append(("IK test", os.path.join(work, f"ik_front_34_r.png")))
sheet = os.path.join(prev, f"{name}_preview.png")
render.contact_sheet(shots, sheet, title=f"{name} - 20,000 tris, anatomical 32-bone rig, natural stance", columns=4)
Image.open(sheet).convert("RGB").save(sheet.replace(".png", ".jpg"), quality=90)
print("sheet", sheet)
