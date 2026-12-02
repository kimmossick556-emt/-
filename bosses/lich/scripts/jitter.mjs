// Largest key-to-key speed change per rotation channel (deg/key^2) — finds buzzing joints. node scripts/jitter.mjs [glb] [clip]
import { NodeIO } from '../../tools/node_modules/@gltf-transform/core/dist/index.js';
import { ALL_EXTENSIONS } from '../../tools/node_modules/@gltf-transform/extensions/dist/index.js';
import { MeshoptDecoder } from '../../tools/node_modules/meshoptimizer/index.module.js';
await MeshoptDecoder.ready;
const doc = await new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder }).read(process.argv[2] || 'assets/lich.glb');
const want = process.argv[3] || 'Idle';
for (const a of doc.getRoot().listAnimations()) { if (a.getName() !== want) continue; const rows = [];
  for (const c of a.listChannels()) { if (c.getTargetPath() !== 'rotation') continue; const o = c.getSampler().getOutput(), n = o.getCount(), q = (i) => o.getElement(i, []);
    const ang = (x, y) => 2 * Math.acos(Math.min(1, Math.abs(x[0] * y[0] + x[1] * y[1] + x[2] * y[2] + x[3] * y[3]) / (Math.hypot(...x) * Math.hypot(...y)))) * 57.3;
    let mx = 0, at = 0, pv = ang(q(0), q(1)), sum = 0; for (let i = 1; i < n - 1; i++) { const v = ang(q(i), q(i + 1)); if (Math.abs(v - pv) > mx) { mx = Math.abs(v - pv); at = i; } sum += Math.abs(v - pv); pv = v; }
    rows.push([c.getTargetNode().getName(), mx, at, sum / n]); }
  rows.sort((x, y) => y[1] - x[1]); console.log(want, 'worst speed changes (deg/key^2):'); for (const r of rows.slice(0, 6)) console.log('  ', r[0].padEnd(16), r[1].toFixed(2), 'at key', r[2], 'mean', r[3].toFixed(3)); }
