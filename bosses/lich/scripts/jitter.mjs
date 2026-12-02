// Robe motion report: for the cloak strand joints of every clip in a GLB —
//   max angular speed (deg/s), max angular acceleration (deg/key^2), max deviation from the rest rotation (deg),
//   and how many direction reversals come faster than 8 Hz (two velocity sign flips of a swing component < 62.5 ms apart).
//   node scripts/jitter.mjs [glb] [--json out.json]
import fs from 'node:fs';
import { NodeIO } from '../../tools/node_modules/@gltf-transform/core/dist/index.js';
import { ALL_EXTENSIONS } from '../../tools/node_modules/@gltf-transform/extensions/dist/index.js';
import { MeshoptDecoder } from '../../tools/node_modules/meshoptimizer/index.module.js';
await MeshoptDecoder.ready;
const args = process.argv.slice(2), ji = args.indexOf('--json'), jout = ji >= 0 ? args.splice(ji, 2)[1] : null;
const doc = await new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder }).read(args[0] || 'assets/lich.glb');
const norm = (q) => { const l = Math.hypot(...q); return q.map((v) => v / l); };
const mul = (a, b) => [a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1], a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0], a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3], a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2]];
const conj = (q) => [-q[0], -q[1], -q[2], q[3]];
const logv = (q) => { if (q[3] < 0) q = q.map((v) => -v); const s = Math.hypot(q[0], q[1], q[2]), a = 2 * Math.atan2(s, q[3]) * 57.2958; return s < 1e-9 ? [0, 0, 0] : [q[0] / s * a, q[1] / s * a, q[2] / s * a]; };
const ang = (a, b) => { const d = Math.min(1, Math.abs(a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3])); return 2 * Math.acos(d) * 57.2958; };
const out = {};
console.log('clip'.padEnd(20), 'max speed deg/s'.padStart(16), 'max accel deg/key2'.padStart(19), 'max dev deg'.padStart(12), 'reversals >8Hz'.padStart(15), '  worst joint (speed)');
for (const a of doc.getRoot().listAnimations()) {
  let mSpeed = 0, mAcc = 0, mDev = 0, rev = 0, worst = '', fps = 0;
  for (const c of a.listChannels()) { const node = c.getTargetNode(); if (c.getTargetPath() !== 'rotation' || !/^cloak/.test(node.getName())) continue;
    const s = c.getSampler(), o = s.getOutput(), inp = s.getInput(), n = o.getCount(), dt = (inp.getElement(n - 1, [])[0] - inp.getElement(0, [])[0]) / (n - 1); fps = 1 / dt;
    const rest = norm(node.getRotation()), ri = conj(rest), Q = []; for (let i = 0; i < n; i++) Q.push(norm(o.getElement(i, [])));
    const R = Q.map((q) => logv(mul(ri, q)));                      // rotation vector relative to rest
    let pv = null, lastFlip = [-9, -9, -9], pd = [0, 0, 0];
    for (let i = 0; i < n; i++) { mDev = Math.max(mDev, Math.hypot(...R[i])); if (i === 0) continue;
      const v = ang(Q[i - 1], Q[i]); if (v / dt > mSpeed) { mSpeed = v / dt; worst = node.getName(); } if (pv !== null) mAcc = Math.max(mAcc, Math.abs(v - pv)); pv = v;
      for (let k = 0; k < 3; k++) { const d = R[i][k] - R[i - 1][k]; if (Math.abs(d) > 0.25 && pd[k] !== 0 && Math.sign(d) !== Math.sign(pd[k])) { const t = i * dt; if (t - lastFlip[k] < 0.0625) rev++; lastFlip[k] = t; } if (Math.abs(d) > 0.25) pd[k] = d; } } }
  out[a.getName()] = { fps: Math.round(fps), maxSpeed: +mSpeed.toFixed(1), maxAccel: +mAcc.toFixed(2), maxDev: +mDev.toFixed(1), reversals: rev };
  console.log(a.getName().padEnd(20), mSpeed.toFixed(1).padStart(16), mAcc.toFixed(2).padStart(19), mDev.toFixed(1).padStart(12), String(rev).padStart(15), '  ' + worst);
}
if (jout) fs.writeFileSync(jout, JSON.stringify(out, null, 1));
