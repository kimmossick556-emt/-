import sys, os, time, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy import ndimage
import vox
name, work = sys.argv[1], sys.argv[2]
d = np.load(os.path.join(work, f"{name}_lo.npz")); v, f = d["v"], d["f"]
t = time.time()
h = 0.004
occ, lo, h = vox.voxelize(v, f, h)
print("vox", occ.shape, occ.sum(), "vol m3", occ.sum() * h**3, time.time() - t, flush=True)
occ = ndimage.binary_fill_holes(occ)
cost, dt = vox.medial_cost(occ, h)
np.savez_compressed(os.path.join(work, f"{name}_vox.npz"), occ=occ, lo=lo, h=h, dt=dt.astype(np.float32))
# paws: footprint components in the lowest 2 cm
foot = occ[:, :, : int(0.02 / h)].any(2)
lab, n = ndimage.label(foot)
sizes = ndimage.sum(foot, lab, range(1, n + 1))
order = np.argsort(sizes)[::-1]
print("footprint comps", n, sizes[order][:8] * h * h)
paws = []
for k in order[:4]:
    ij = np.argwhere(lab == k + 1)
    c = ij.mean(0)
    paws.append([*(lo[:2] + (c + 0.5) * h), float(sizes[k] * h * h)])
paws = np.array(paws)
print("paws (x,y,area)", np.round(paws, 3))
# extremities by geodesic distance from torso centre (max dt point)
ic = np.unravel_index(np.argmax(dt), dt.shape)
print("torso centre", vox.to_world(ic, lo, h), "max radius", dt.max())
g = vox.geodesic(occ, [ic])
g[~np.isfinite(g)] = -1
W = vox.to_world(np.argwhere(occ), lo, h)
gi = g[occ] * h
# local maxima of geodesic distance = extremities
from scipy.ndimage import maximum_filter
gm = np.where(occ, g, -1)
mx = (maximum_filter(gm, size=int(0.06 / h)) == gm) & occ & (gm * h > 0.15)
pk = np.argwhere(mx)
pw = vox.to_world(pk, lo, h)
pg = gm[mx] * h
o = np.argsort(pg)[::-1]
print("extremity peaks (x,y,z,geo):")
for k in o[:20]:
    print("  ", np.round(pw[k], 3), round(float(pg[k]), 3))
json.dump({"paws": paws.tolist(), "centre": vox.to_world(ic, lo, h).tolist(),
           "peaks": [[*pw[k].tolist(), float(pg[k])] for k in o[:30]]},
          open(os.path.join(work, f"{name}_landmarks.json"), "w"), indent=1)
print("done", time.time() - t)
