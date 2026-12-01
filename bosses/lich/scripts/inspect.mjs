import { Rerig } from '../../tools/rerig.mjs';
const R = await Rerig.load(process.argv[2]);
for (const p of R.prims) {
  const per = new Map();
  for (let i = 0; i < p.n; i++) { let bj = -1, bw = 0; for (const [j, w] of p.w[i]) if (w > bw) { bw = w; bj = j; }
    let e = per.get(bj); if (!e) per.set(bj, e = { n: 0, mn: [1e9, 1e9, 1e9], mx: [-1e9, -1e9, -1e9] }); e.n++;
    for (let k = 0; k < 3; k++) { const v = p.rest[i * 3 + k]; if (v < e.mn[k]) e.mn[k] = v; if (v > e.mx[k]) e.mx[k] = v; } }
  console.log(p.mesh, p.n);
  for (const [j, e] of per) console.log('   ', R.joints[j].getName().padEnd(14), String(e.n).padStart(6), 'bbox', e.mn.map((v) => v.toFixed(2)).join(','), '..', e.mx.map((v) => v.toFixed(2)).join(','));
}
