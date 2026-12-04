import sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
def font(s):
    return ImageFont.truetype("DejaVuSans.ttf", s)
def projection(occ, lo, h, axis, sel=None, scale=3, pts=None, lines=None, title=""):
    """axis: 'x' (side view: horizontal=Y, vertical=Z), 'y' (front: X,Z), 'z' (top: X horizontal, Y vertical)"""
    m = occ if sel is None else occ & sel
    if axis == 'x':
        img = m.any(0)  # (y,z)
        hor, ver = 1, 2
    elif axis == 'y':
        img = m.any(1)  # (x,z)
        hor, ver = 0, 2
    else:
        img = m.any(2)  # (x,y)
        hor, ver = 0, 1
    # depth shading: count
    cnt = m.sum({'x': 0, 'y': 1, 'z': 2}[axis]).astype(float)
    shade = np.where(img, 90 + 120 * cnt / max(cnt.max(), 1), 245)
    a = shade.T[::-1] if axis != 'z' else shade.T[::-1]
    W, H = a.shape[1] * scale, a.shape[0] * scale
    im = Image.fromarray(a.astype(np.uint8)).resize((W, H), Image.NEAREST).convert("RGB")
    d = ImageDraw.Draw(im)
    nh, nv = img.shape
    def px(p):
        x = (p[hor] - lo[hor]) / h * scale
        y = H - (p[ver] - lo[ver]) / h * scale
        return x, y
    f = font(11)
    # grid every 5 cm
    for val in np.arange(np.ceil(lo[hor] / 0.05) * 0.05, lo[hor] + nh * h, 0.05):
        x = (val - lo[hor]) / h * scale
        d.line([(x, 0), (x, H)], fill=(200, 220, 255) if abs(val) > 1e-6 else (120, 160, 255), width=1)
        d.text((x + 2, 2), f"{val:+.2f}", fill=(40, 60, 160), font=f)
    for val in np.arange(np.ceil(lo[ver] / 0.05) * 0.05, lo[ver] + nv * h, 0.05):
        y = H - (val - lo[ver]) / h * scale
        d.line([(0, y), (W, y)], fill=(200, 220, 255) if abs(val) > 1e-6 else (120, 160, 255), width=1)
        d.text((2, y - 13), f"{val:+.2f}", fill=(40, 60, 160), font=f)
    if lines:
        for seq, col in lines:
            d.line([px(p) for p in seq], fill=col, width=3)
            for p in seq:
                x, y = px(p); d.ellipse([x - 4, y - 4, x + 4, y + 4], outline=col, width=2)
    if pts:
        for p, lab, col in pts:
            x, y = px(p); d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=col)
            if lab: d.text((x + 6, y - 6), lab, fill=col, font=font(12))
    d.text((W - 300, H - 20), title, fill=(0, 0, 0), font=font(14))
    return im
