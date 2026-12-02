import { Rerig } from '../../tools/rerig.mjs';
const R = await Rerig.load(process.argv[2]);
const want = new RegExp(process.argv[3]);
for (const p of R.prims) { if (!want.test(p.mesh)) continue;
  const uv = p.prim.getAttribute('TEXCOORD_0'); const per = new Map(); const e2 = [];
  for (let i = 0; i < p.n; i++) { let bj = -1, bw = 0; for (const [j, w] of p.w[i]) if (w > bw) { bw = w; bj = j; }
    uv.getElement(i, e2); let e = per.get(bj); if (!e) per.set(bj, e = { n: 0, mn: [9, 9], mx: [-9, -9], hist: new Array(8).fill(0) }); e.n++;
    for (let k = 0; k < 2; k++) { if (e2[k] < e.mn[k]) e.mn[k] = e2[k]; if (e2[k] > e.mx[k]) e.mx[k] = e2[k]; } e.hist[Math.min(7, Math.max(0, Math.floor((1 - e2[1]) * 8)))]++; }
  console.log(p.mesh, 'tris', p.prim.getIndices().getCount() / 3);
  for (const [j, e] of per) console.log('   ', R.joints[j].getName().padEnd(12), e.n, 'u', e.mn[0].toFixed(2), e.mx[0].toFixed(2), 'v(gltf)', e.mn[1].toFixed(2), e.mx[1].toFixed(2), 'hist(1-v, 8 bins)', e.hist.join(','));
}
// body slices
for (const p of R.prims) if (p.mesh === 'Lich_Body') { const b = R.idx('body'); const sl = new Map();
  for (let i = 0; i < p.n; i++) { if ((p.w[i].get(b) || 0) < 0.5) continue; const y = p.rest[i * 3 + 1], k = Math.floor(y * 10); let e = sl.get(k); if (!e) sl.set(k, e = { n: 0, x: 0, z0: 9, z1: -9 }); e.n++; e.x = Math.max(e.x, Math.abs(p.rest[i * 3])); e.z0 = Math.min(e.z0, p.rest[i * 3 + 2]); e.z1 = Math.max(e.z1, p.rest[i * 3 + 2]); }
  for (const k of [...sl.keys()].sort((a, b) => a - b)) { const e = sl.get(k); console.log('  body y', (k / 10).toFixed(1), 'n', e.n, 'maxX', e.x.toFixed(2), 'z', e.z0.toFixed(2), e.z1.toFixed(2)); } }
