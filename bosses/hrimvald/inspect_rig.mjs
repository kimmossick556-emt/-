// inspect_rig.mjs <glb> — joint world rest positions + per-bone vertex extents along the bone axis
import { Rerig } from '/home/user/-/bosses/tools/rerig.mjs';
const R = await Rerig.load(process.argv[2]);
const f = (v) => v.map((x) => x.toFixed(3)).join(',');
for (const j of R.joints) {
  const n = j.getName(), p = R.pos(n), W = R.world(n);
  const y = [W[4], W[5], W[6]]; // local +Y axis in world
  // vertex extent along local Y and radial
  const b = R.idx(n); let mn = 1e9, mx = -1e9, rad = 0, cnt = 0;
  for (const pr of R.prims) for (let i = 0; i < pr.n; i++) { const w = pr.w[i].get(b); if (!w || w < 0.5) continue; cnt++;
    const d = [pr.rest[i * 3] - p[0], pr.rest[i * 3 + 1] - p[1], pr.rest[i * 3 + 2] - p[2]]; const u = d[0] * y[0] + d[1] * y[1] + d[2] * y[2];
    if (u < mn) mn = u; if (u > mx) mx = u; const r = Math.hypot(d[0] - u * y[0], d[1] - u * y[1], d[2] - u * y[2]); if (r > rad) rad = r; }
  console.log(n.padEnd(18), 'pos', f(p).padEnd(22), 'Y', f(y).padEnd(22), cnt ? `dom=${cnt} u=[${mn.toFixed(2)},${mx.toFixed(2)}] rad=${rad.toFixed(2)}` : '');
}
