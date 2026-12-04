import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy import ndimage
import vox
from proj import projection
name, work = sys.argv[1], sys.argv[2]
d = np.load(os.path.join(work, f"{name}_vox.npz")); occ, lo, h, dt = d["occ"], d["lo"], float(d["h"]), d["dt"]
L = json.load(open(os.path.join(work, f"{name}_landmarks.json")))
pk = np.array(L["peaks"])
cost, _ = vox.medial_cost(occ, h, power=2.0)
ctr = vox.to_index(L["centre"], lo, h)
def pick(cond):
    c = [p for p in pk if cond(p)]
    c.sort(key=lambda p: -p[3])
    return np.array(c[0][:3])
tail = pick(lambda p: p[1] > 0.3 and p[2] > 0.15)
nose = min((p for p in pk if p[2] > 0.45), key=lambda p: p[1])[:3]
paws = {
  "front.L": pick(lambda p: p[2] < 0.03 and p[0] > 0 and p[1] < -0.1),
  "front.R": pick(lambda p: p[2] < 0.03 and p[0] < 0 and p[1] < -0.1),
  "hind.L": pick(lambda p: p[2] < 0.03 and p[0] > 0 and p[1] > -0.1),
  "hind.R": pick(lambda p: p[2] < 0.03 and p[0] < 0 and p[1] > -0.1),
}
print("tail", tail, "nose", nose); [print(k, v) for k, v in paws.items()]
def wpath(a, b):
    ia, ib = vox.to_index(a, lo, h), vox.to_index(b, lo, h)
    for q in (ia, ib):
        if not occ[tuple(q)]:
            # snap to nearest interior voxel
            idx = np.argwhere(occ); q[:] = idx[np.argmin(((idx - q) ** 2).sum(1))]
    p = vox.path(cost, ia, ib)
    w = vox.to_world(p, lo, h)
    r = dt[tuple(p.T)]
    # light smoothing
    ws = ndimage.gaussian_filter1d(w, 2.0, axis=0, mode="nearest")
    return ws, r
paths = {"spine": wpath(tail, nose)}
for k, p in paws.items():
    paths[k] = wpath(p, L["centre"])
out = {k: {"pts": v[0].tolist(), "r": v[1].tolist()} for k, v in paths.items()}
out.update(tail_tip=tail.tolist(), nose=list(nose), paws={k: v.tolist() for k, v in paws.items()})
json.dump(out, open(os.path.join(work, f"{name}_paths.json"), "w"))
X = lo[0] + (np.arange(occ.shape[0]) + 0.5) * h
cols = {"spine": (220, 30, 30), "front.L": (30, 150, 30), "hind.L": (30, 90, 220), "front.R": (200, 140, 0), "hind.R": (150, 40, 200)}
def ln(keys): return [(paths[k][0][::3], cols[k]) for k in keys]
projection(occ, lo, h, 'x', (X > 0)[:, None, None], lines=ln(["spine", "front.L", "hind.L"]), title=f"{name} L side").save(os.path.join(work, f"{name}_pL.png"))
projection(occ, lo, h, 'x', (X < 0)[:, None, None], lines=ln(["spine", "front.R", "hind.R"]), title=f"{name} R side").save(os.path.join(work, f"{name}_pR.png"))
projection(occ, lo, h, 'z', lines=ln(list(cols)), title=f"{name} top").save(os.path.join(work, f"{name}_pT.png"))
projection(occ, lo, h, 'y', lines=ln(list(cols)), title=f"{name} front").save(os.path.join(work, f"{name}_pF.png"))
# radius profile along spine path, every 10th sample: (y, z, r)
sp, r = paths["spine"]
for i in range(0, len(sp), 6):
    print(f"spine {i:4d} y={sp[i,1]:+.3f} z={sp[i,2]:.3f} x={sp[i,0]:+.3f} r={r[i]:.3f}")
