// Idle loop seam check on the baked GLB: pose and velocity mismatch between the last and first keys.
import { NodeIO } from '../../tools/node_modules/@gltf-transform/core/dist/index.js';
import { ALL_EXTENSIONS } from '../../tools/node_modules/@gltf-transform/extensions/dist/index.js';
import { MeshoptDecoder } from '../../tools/node_modules/meshoptimizer/index.module.js';
await MeshoptDecoder.ready;
const doc = await new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder }).read(process.argv[2] || 'assets/lich.glb');
for (const a of doc.getRoot().listAnimations()) { if (a.getName() !== 'Idle') { console.log(a.getName(), 'channels', a.listChannels().length, 'keys', a.listSamplers()[0].getInput().getCount()); continue; }
  let maxPose = 0, maxVel = 0, worst = "", worstP = "";
  for (const c of a.listChannels()) { if (c.getTargetPath() !== 'rotation') continue; const o = c.getSampler().getOutput(), n = o.getCount(), q = (i) => o.getElement(i, []);
    const ang = (x, y) => 2 * Math.acos(Math.min(1, Math.abs(x[0] * y[0] + x[1] * y[1] + x[2] * y[2] + x[3] * y[3]) / (Math.hypot(...x) * Math.hypot(...y)))) * 57.3;
    const pose = ang(q(0), q(n - 1)), v0 = ang(q(0), q(1)), v1 = ang(q(n - 2), q(n - 1)); if (pose > maxPose) { maxPose = pose; worstP = c.getTargetNode().getName() + " " + n; } if (Math.abs(v0 - v1) > maxVel) { maxVel = Math.abs(v0 - v1); worst = c.getTargetNode().getName(); } }
  console.log("worst pose", worstP); console.log('Idle seam: max pose mismatch', maxPose.toFixed(4), 'deg; max per-key speed mismatch', maxVel.toFixed(3), 'deg/key at', worst); }
