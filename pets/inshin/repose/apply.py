import sys, json, numpy as np
sys.path.insert(0, sys.argv[1]); import posefield as pf
src, dst = sys.argv[2], sys.argv[3]
import os; os.makedirs(dst, exist_ok=True)
kinds = {'InshinBody': 'body', 'InshinVeils': 'veils', 'InshinHands': 'hands', 'InshinLegs': 'legs'}
for name, kind in kinds.items():
    Pp = np.fromfile(f'{src}/{name}.pos.bin', np.float32).reshape(-1, 3).astype(np.float64)
    N = np.fromfile(f'{src}/{name}.nrm.bin', np.float32).reshape(-1, 3).astype(np.float64)
    Q = pf.deform(Pp, kind); M = pf.transform_normals(Pp, N, kind)
    d = np.linalg.norm(Q - Pp, axis=1)
    print(f'{name:12s} moved max {d.max()*100:.2f} cm  mean {d.mean()*100:.2f} cm  bbox {Q.min(0).round(3)} {Q.max(0).round(3)}')
    Q.astype(np.float32).tofile(f'{dst}/{name}.pos.bin'); M.astype(np.float32).tofile(f'{dst}/{name}.nrm.bin')
