"""Weights from saved geodesic distances D (cheap to iterate) + ear-flap masking."""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from weights import adjacency

def smooth(W, A, deg, iters, mask=None):
    for _ in range(iters):
        S = 0.5 * W + 0.5 * (A @ W) / deg[:, None]
        W = S if mask is None else np.where(mask[:, None], S, W)
    return W

def finalize(W, max_inf=4, prune=0.015):
    W0 = W.copy()
    order = np.argsort(-W, axis=1)
    keep = np.zeros_like(W, dtype=bool)
    np.put_along_axis(keep, order[:, :max_inf], True, axis=1)
    W = np.where(keep & (W >= prune), W, 0.0)
    z = W.sum(1) == 0
    W[z, W0[z].argmax(1)] = 1.0
    return W / W.sum(1, keepdims=True)

def run(name, work, power=4.0, smooth_iters=4):
    m = np.load(os.path.join(work, f"{name}_lo.npz")); v, f = m["v"], m["f"]
    d = np.load(os.path.join(work, f"{name}_weights.npz"))
    D, names = d["D"].astype(float), [str(s) for s in d["names"]]
    bones = json.load(open(os.path.join(work, f"{name}_bones.json")))
    col = {n: k for k, n in enumerate(names)}
    W = 1.0 / np.maximum(D, 0.00075) ** power
    W /= W.sum(1, keepdims=True)
    A = adjacency(f, len(v))
    deg = np.maximum(np.asarray(A.sum(1)).ravel(), 1)
    W = smooth(W, A, deg, smooth_iters)
    # ears: only the ear flap itself follows the ear bones, the rest goes back to the head
    head = "skull" if "skull" in bones else "head"
    for sdn in ("L", "R"):
        e = f"ear.{sdn}"
        if e not in bones:
            continue
        B, T = np.array(bones[e][0]), np.array(bones[e][1])
        L = np.linalg.norm(T - B); a = (T - B) / L
        t = ((v - B) @ a) / L
        r = np.linalg.norm((v - B) - np.outer((v - B) @ a, a), axis=1)
        x = np.clip((t - 0.22) / 0.30, 0, 1); m_ax = x * x * (3 - 2 * x)
        y = np.clip((0.045 - r) / 0.015, 0, 1); m_r = y * y * (3 - 2 * y)
        keep = W[:, col[e]] * m_ax * m_r
        W[:, col[head]] += W[:, col[e]] - keep
        W[:, col[e]] = keep
    W = smooth(W, A, deg, 1, np.linalg.norm(v - np.array(bones[head][0]), axis=1) < 0.09)
    W = finalize(W)
    np.savez(os.path.join(work, f"{name}_weights.npz"), W=W, names=np.array(names), D=D.astype(np.float32))
    dom = np.array(names)[W.argmax(1)]
    u, c = np.unique(dom, return_counts=True)
    print(name, "dominant:", dict(zip(u.tolist(), c.tolist())))
    print("influences hist", np.bincount((W > 0).sum(1)), "max sum err", np.abs(W.sum(1) - 1).max())

if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2])
