import os, json, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
F = lambda s: ImageFont.truetype("DejaVuSans.ttf", s)
SIDE_COL = {"L": (20, 170, 40), "R": (200, 60, 200), "C": (230, 40, 30)}

def side_of(name):
    return "L" if name.endswith(".L") else "R" if name.endswith(".R") else "C"

def proj(info, p, size):
    x, y, z = [np.array(a) for a in info["axes"]]
    c = np.array(info["center"]); S = info["ortho_scale"]
    p = np.asarray(p, float)
    return ((p @ x - c @ x) / S + 0.5) * size, (0.5 - (p @ y - c @ y) / S) * size

def draw(work, view, bones=None, points=None, grid=0.05, out=None, label=True, crop=None):
    B = json.load(open(os.path.join(work, "basis.json")))
    info = B[view]
    im = Image.open(os.path.join(work, f"basis_{view}.png")).convert("RGB")
    N = im.width
    d = ImageDraw.Draw(im, "RGBA")
    x, y, z = [np.array(a) for a in info["axes"]]
    c = np.array(info["center"]); S = info["ortho_scale"]
    if grid:
        for axis, vec, horiz in ((x, x, True), (y, y, False)):
            lo_v = c @ vec - S / 2; hi_v = c @ vec + S / 2
            for val in np.arange(np.ceil(lo_v / grid) * grid, hi_v, grid):
                t = ((val - c @ vec) / S + 0.5) * N if horiz else (0.5 - (val - c @ vec) / S) * N
                col = (90, 120, 255, 120) if abs(val) > 1e-9 else (40, 60, 255, 200)
                if horiz:
                    d.line([(t, 0), (t, N)], fill=col, width=1); d.text((t + 2, 2), f"{val:+.2f}", fill=(20, 30, 140), font=F(12))
                else:
                    d.line([(0, t), (N, t)], fill=col, width=1); d.text((2, t - 14), f"{val:+.2f}", fill=(20, 30, 140), font=F(12))
        axn = lambda v: "XYZ"[int(np.argmax(np.abs(v)))] + ("+" if v[np.argmax(np.abs(v))] > 0 else "-")
        d.text((N - 260, N - 22), f"{view}: right={axn(x)} up={axn(y)}", fill=(0, 0, 0), font=F(15))
    if bones:
        # draw far side first (depth = along camera back axis, smaller = farther)
        order = sorted(bones.items(), key=lambda kv: (np.asarray(kv[1][0]) @ z + np.asarray(kv[1][1]) @ z))
        for n, (hd, tl) in order:
            col = SIDE_COL[side_of(n)]
            a = proj(info, hd, N); b = proj(info, tl, N)
            L = np.hypot(b[0] - a[0], b[1] - a[1]) + 1e-9
            # octahedral bone glyph
            ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
            w = min(9, 0.12 * L + 2)
            m = (a[0] + ux * 0.15 * L, a[1] + uy * 0.15 * L)
            poly = [a, (m[0] - uy * w, m[1] + ux * w), b, (m[0] + uy * w, m[1] - ux * w)]
            d.polygon(poly, fill=col + (90,), outline=col + (255,))
            d.ellipse([a[0] - 3, a[1] - 3, a[0] + 3, a[1] + 3], fill=(0, 0, 0, 255))
            if label:
                d.text((m[0] + 6, m[1] - 6), n, fill=col + (255,), font=F(11))
    if points:
        for p, lab in points:
            q = proj(info, p, N)
            d.ellipse([q[0] - 5, q[1] - 5, q[0] + 5, q[1] + 5], outline=(255, 0, 0, 255), width=2)
            d.text((q[0] + 6, q[1] + 2), lab, fill=(180, 0, 0, 255), font=F(12))
    if crop:
        im = im.crop(crop)
    if out:
        im.save(out)
    return im

def sheet(ims, out, cols=2):
    w, h = ims[0].width, ims[0].height
    rows = (len(ims) + cols - 1) // cols
    s = Image.new("RGB", (w * cols, h * rows), (60, 60, 60))
    for i, im in enumerate(ims):
        s.paste(im.resize((w, h)), ((i % cols) * w, (i // cols) * h))
    s.save(out)
