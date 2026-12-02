import { Rerig } from '../../tools/rerig.mjs';
const R = await Rerig.load(process.argv[2]);
const pat = new RegExp(process.argv[3] || '.');
for (const j of R.joints) { const n = j.getName(); if (!pat.test(n)) continue; const W = j.getWorldMatrix();
  const f = (a) => a.map((v) => v.toFixed(3)).join(',');
  console.log(n.padEnd(14), 'pos', f([W[12], W[13], W[14]]), ' X', f([W[0], W[1], W[2]]), ' Y', f([W[4], W[5], W[6]]), ' Z', f([W[8], W[9], W[10]]), ' parent', j.getParentNode()?.getName()); }
