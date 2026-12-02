// rerig_lich.mjs — re-divide the Flame Lich skeleton (110 -> 188 joints) and re-weight what was rigid.
//   node rerig_lich.mjs <in.glb> <out.glb>
// Every change is a refinement of the original rig: old joints keep name, rest transform and parent chain order,
// new joints rest at identity inside the bone they refine, so the rest pose is bit-for-bit the same shape.
//
//   torso   spine | chest | neck  each split in two  (+spine_1, chest_1, neck_1)        narrow blends: armour
//   crest   head_spike split in two                  (+head_spike_1)                    springy tip
//   wings   shoulder.* keeps the inner pauldron, arm.* (was unweighted) takes the outer ridge = a real "elbow",
//           claw.* (was unweighted) takes the blade roots = a "wrist", each blade becomes a 3-joint talon
//           (+claw.*.up_1/_2, +claw.*.low_1/_2)
//   cloak   22 strands x 3 joints -> 22 x 6 (+<name>b after every joint)                 smooth cloth blends
import { Rerig } from '../tools/rerig.mjs';

const [inp, out] = process.argv.slice(2);
const R = await Rerig.load(inp);
const smooth = (x) => { x = Math.min(1, Math.max(0, x)); return x * x * (3 - 2 * x); };
const before = R.joints.length;
const log = [];

// ---- torso: more joints along the column so a bend reads as a curve, not a hinge
log.push(['spine', R.splitBone('spine', { n: 2, names: ['spine_1'], blend: 0.7 }).verts]);
log.push(['chest', R.splitBone('chest', { n: 2, names: ['chest_1'], tail: 'neck', blend: 0.6 }).verts]);
log.push(['neck', R.splitBone('neck', { n: 2, names: ['neck_1'], tail: 'head', blend: 0.9 }).verts]);
log.push(['head_spike', R.splitBone('head_spike', { n: 2, names: ['head_spike_1'], tail: 'auto', blend: 0.9 }).verts]);

// ---- wings: geometric re-weighting. `arm.*` and `claw.*` carried no vertices at all.
for (const s of ['L', 'R']) {
  const sh = R.idx(`shoulder.${s}`), arm = R.idx(`arm.${s}`), claw = R.idx(`claw.${s}`);
  const pArm = R.pos(`arm.${s}`), pClaw = R.pos(`claw.${s}`);
  const sx = Math.sign(pArm[0]);
  // (1) pauldron: everything outboard of the arm joint follows arm.* (narrow blend, it is armour)
  let nArm = 0;
  for (const p of R.prims) for (let i = 0; i < p.n; i++) {
    const m = p.w[i], w = m.get(sh); if (!w) continue;
    const u = smooth(((p.rest[i * 3] - pArm[0]) * sx + 0.045) / 0.09);          // 0 inboard .. 1 outboard of the joint
    if (u <= 1e-4) continue;
    m.set(sh, w * (1 - u)); if (w * (1 - u) < 1e-5) m.delete(sh);
    m.set(arm, (m.get(arm) || 0) + w * u); nArm++;
  }
  // (2) blades: root -> arm.* (welded to the pauldron end), then claw.* (wrist), then a 3-joint talon per blade
  for (const blade of ['up', 'low']) {
    const name = `claw.${s}.${blade}`, b = R.idx(name), h = R.pos(name);
    // tip = farthest bound vertex from the blade joint
    let tip = null, far = 0;
    for (const p of R.prims) for (let i = 0; i < p.n; i++) { if ((p.w[i].get(b) || 0) < 0.5) continue;
      const d = Math.hypot(p.rest[i * 3] - h[0], p.rest[i * 3 + 1] - h[1], p.rest[i * 3 + 2] - h[2]); if (d > far) { far = d; tip = [p.rest[i * 3], p.rest[i * 3 + 1], p.rest[i * 3 + 2]]; } }
    const r = R.splitBone(name, { n: 3, names: [`${name}_1`, `${name}_2`], tail: tip, cuts: [0.36, 0.68], blend: 0.75 });
    // root region: by distance from the wrist joint; split between arm (inboard) and claw (wrist)
    let nRoot = 0;
    for (const p of R.prims) for (let i = 0; i < p.n; i++) {
      const m = p.w[i], w = m.get(b); if (!w) continue;
      const x = p.rest[i * 3], y = p.rest[i * 3 + 1], z = p.rest[i * 3 + 2];
      const d = Math.hypot(x - pClaw[0], y - pClaw[1], z - pClaw[2]);
      const root = 1 - smooth((d - 0.10) / 0.16);                                // 1 at the wrist, 0 from 0.26 out
      const inboard = 1 - smooth(((x - pClaw[0]) * sx + 0.15) / 0.12);          // 1 where it touches the pauldron
      const k = Math.max(root, inboard);
      if (k <= 1e-4) continue;
      const wArm = w * k * inboard / Math.max(1e-6, Math.max(root, inboard)) , wClaw = w * k - wArm;
      m.set(b, w * (1 - k)); if (w * (1 - k) < 1e-5) m.delete(b);
      if (wArm > 1e-5) m.set(arm, (m.get(arm) || 0) + wArm);
      if (wClaw > 1e-5) m.set(claw, (m.get(claw) || 0) + wClaw);
      nRoot++;
    }
    log.push([name, r.verts, 'len', r.len.toFixed(2), 'root verts', nRoot]);
  }
  log.push([`arm.${s}`, nArm]);
}

// ---- cloak: every strand joint split in two with full cloth blends (3 -> 6 joints per strand)
let cloakVerts = 0;
for (const side of ['F', 'B']) for (let i = 0; i < 12; i++) {
  const base = `cloak${side}_${String(i).padStart(2, '0')}`;
  if (!R.byName.has(base + '_0')) continue;
  for (let k = 0; k < 3; k++) {
    const nm = `${base}_${k}`;
    cloakVerts += R.splitBone(nm, { n: 2, names: [nm + 'b'], blend: 1, ...(k === 2 ? { tail: 'auto' } : {}) }).verts;
  }
}
log.push(['cloak strands', cloakVerts]);

const st = R.stats();
for (const l of log) console.log(' ', l.join(' '));
console.log(`joints ${before} -> ${R.joints.length}; verts ${st.verts}; >4 influences before pruning: ${st.over4}`);
const unused = st.joints.filter((j) => j.influenced === 0).map((j) => j.name);
console.log('joints without vertices:', unused.join(', '));
const res = await R.save(out);
console.log('saved', out, res);
