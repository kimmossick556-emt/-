import { Rerig } from './rerig.mjs';
const R = await Rerig.load(process.argv[2]);
const s = R.stats();
console.log('verts', s.verts, 'joints', s.joints.length, 'over4', s.over4);
for (const p of R.prims) console.log(' prim', p.node, p.mesh, p.n);
if (process.argv[3]) console.log(s.joints.map((j) => `${j.name}:${j.influenced}/${j.dominant}`).join('  '));
// bbox
let mn = [1e9, 1e9, 1e9], mx = [-1e9, -1e9, -1e9];
for (const p of R.prims) for (let i = 0; i < p.n; i++) for (let k = 0; k < 3; k++) { const v = p.rest[i * 3 + k]; if (v < mn[k]) mn[k] = v; if (v > mx[k]) mx[k] = v; }
console.log('rest bbox', mn.map((v) => v.toFixed(2)), mx.map((v) => v.toFixed(2)));
