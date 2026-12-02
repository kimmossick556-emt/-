// rerig_hrimvald.mjs — re-divide the Hrimvald skeleton (84 joints -> 154) and clean the cloth skinning.
//   node rerig_hrimvald.mjs [assets/hrimvald_orig.glb] [assets/hrimvald.glb]
//
// What it does, in order:
//   1. Cape surgery. The body is one fused shell, and the leg/hip/arm bones bled onto the cape sheet (it was glued to
//      the calves). The cape sheet is found by flood-filling over mesh connectivity, the few triangles that fuse it to
//      the legs/arms/tassets are cut and the holes capped, and the sheet is re-weighted to cape bones only (it keeps its
//      blend into the upper back plate at the collar).
//   2. Cape grid 3 x 5 -> 7 chains x 10 segments: two chains inserted between L|M and M|R, two outer chains along the
//      torn edges, every bone split in two lengthwise.
//   3. Tabard 3 -> 6, tassets 1 -> 2 each, chest joint (Spine3), second neck joint (Neck1).
//   4. Twist joints: upper arm (1), forearm (2), thigh (1), shin (1) per side — serial splits, driven by swing/twist
//      distribution in the viewer's solver.
// Original joints keep their names and rest transforms; every new joint rests at identity in its chain, so old poses
// still deform the mesh exactly as before until the new joints are driven.
import path from 'node:path';
import fs from 'node:fs';
import { fileURLToPath } from 'node:url';
import { Rerig } from '../tools/rerig.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const IN = path.resolve(here, process.argv[2] || 'assets/hrimvald_orig.glb');
const OUT = path.resolve(here, process.argv[3] || 'assets/hrimvald.glb');
const R = await Rerig.load(IN);
const log = (...a) => console.log(...a);
const J = (re) => R.joints.map((j) => re.test(j.getName()));
const smooth = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };

// ------------------------------------------------------------------ 1. cape surgery
const body = R.prims.find((p) => p.node === 'Hrimvald_Body');
{
  const p = body, n0 = p.n;
  const isCape = J(/^Cape/), isTorso = J(/^(Spine|Spine1|Spine2|Neck|Head|LeftShoulder|RightShoulder|LeftPauldron|RightPauldron)$/);
  const cs = new Float32Array(n0);
  for (let i = 0; i < n0; i++) for (const [j, w] of p.w[i]) if (isCape[j]) cs[i] += w;
  const idxAcc = p.prim.getIndices(), idx = Array.from(idxAcc.getArray());
  // weld duplicated (UV seam) vertices by position
  const key = new Map(), rep = new Int32Array(n0);
  for (let i = 0; i < n0; i++) { const k = `${Math.round(p.rest[i * 3] * 2e4)},${Math.round(p.rest[i * 3 + 1] * 2e4)},${Math.round(p.rest[i * 3 + 2] * 2e4)}`; if (!key.has(k)) key.set(k, i); rep[i] = key.get(k); }
  const adj = new Map(); const link = (a, b) => { if (a !== b) (adj.get(a) || adj.set(a, new Set()).get(a)).add(b); };
  for (let t = 0; t < idx.length; t += 3) { const a = rep[idx[t]], b = rep[idx[t + 1]], c = rep[idx[t + 2]]; link(a, b); link(b, a); link(b, c); link(c, b); link(a, c); link(c, a); }
  // flood fill the sheet from confidently-cape vertices through anything that still carries cape weight
  const inC = new Uint8Array(n0), q = [];
  for (const i of key.values()) if (cs[i] > 0.9) { inC[i] = 1; q.push(i); }
  while (q.length) { const a = q.pop(); for (const b of adj.get(a) || []) if (!inC[b] && cs[b] >= 0.1) { inC[b] = 1; q.push(b); } }
  const cape = (i) => inC[rep[i]] === 1;
  // junction triangles: keep the collar (cape <-> upper back/shoulders), cut everything else (legs, tassets, arms, hips)
  const torsoW = (i) => { let s = 0; for (const [j, w] of p.w[i]) if (isTorso[j] || isCape[j]) s += w; return s; };
  const keep = [], cut = [];
  for (let t = 0; t < idx.length; t += 3) {
    const v = [idx[t], idx[t + 1], idx[t + 2]], c = v.map(cape), nC = c[0] + c[1] + c[2];
    if (nC === 0 || nC === 3) { keep.push(t); continue; }
    const others = v.filter((_, k) => !c[k]);
    const y = (p.rest[v[0] * 3 + 1] + p.rest[v[1] * 3 + 1] + p.rest[v[2] * 3 + 1]) / 3;
    const collar = y > 1.9 && others.every((o) => torsoW(o) > 0.75);
    (collar ? keep : cut).push(t);
  }
  // boundary edges opened by the cut, on welded ids, with the winding of the surviving neighbour
  const ekey = (a, b) => (a < b ? a * 200000 + b : b * 200000 + a);
  const cutEdges = new Set();
  for (const t of cut) for (let k = 0; k < 3; k++) cutEdges.add(ekey(rep[idx[t + k]], rep[idx[t + (k + 1) % 3]]));
  const use = new Map();
  for (const t of keep) for (let k = 0; k < 3; k++) { const a = idx[t + k], b = idx[t + (k + 1) % 3], e = ekey(rep[a], rep[b]); if (!cutEdges.has(e)) continue; (use.get(e) || use.set(e, []).get(e)).push([a, b]); }
  const open = [...use.entries()].filter(([, u]) => u.length === 1).map(([, u]) => u[0]);       // [a, b] in the neighbour's order
  // group the open edges into loops (connected over welded vertices)
  const par = new Map(); const find = (a) => { let r = a; while (par.get(r) !== r) r = par.get(r); par.set(a, r); return r; };
  for (const [a, b] of open) { for (const v of [rep[a], rep[b]]) if (!par.has(v)) par.set(v, v); par.set(find(rep[a]), find(rep[b])); }
  const loops = new Map();
  for (const e of open) { const r = find(rep[e[0]]); (loops.get(r) || loops.set(r, []).get(r)).push(e); }
  // cap each loop with a fan around its centroid (new vertex), appended to every attribute
  const sem = p.prim.listSemantics().filter((s) => s !== 'JOINTS_0' && s !== 'WEIGHTS_0');
  const accs = sem.map((s) => p.prim.getAttribute(s));
  const extra = { rows: sem.map(() => []), w: [], rest: [] };
  const newIdx = []; for (const t of keep) newIdx.push(idx[t], idx[t + 1], idx[t + 2]);
  let caps = 0, capTris = 0;
  const inCextra = new Set();                              // cap vertices that belong to the sheet
  for (const edges of loops.values()) {
    if (edges.length < 3) continue;
    const vs = [...new Set(edges.flat())];
    const c = n0 + extra.w.length;
    sem.forEach((s, si) => {
      const el = [], acc = new Array(accs[si].getElementSize()).fill(0);
      for (const v of vs) { accs[si].getElement(v, el); for (let k = 0; k < acc.length; k++) acc[k] += el[k] / vs.length; }
      if (s === 'NORMAL') { const l = Math.hypot(...acc) || 1; for (let k = 0; k < 3; k++) acc[k] /= l; }
      extra.rows[si].push(acc);
    });
    const wm = new Map(); for (const v of vs) for (const [j, w] of p.w[v]) wm.set(j, (wm.get(j) || 0) + w / vs.length);
    extra.w.push(wm);
    const r = [0, 0, 0]; for (const v of vs) for (let k = 0; k < 3; k++) r[k] += p.rest[v * 3 + k] / vs.length;
    extra.rest.push(r);
    for (const [a, b] of edges) { newIdx.push(b, a, c); capTris++; }
    caps++;
    if (edges.every(([a]) => cape(a))) inCextra.add(c);
  }
  function grow(acc, rows) {
    const es = acc.getElementSize(), old = acc.getArray(), arr = new old.constructor((n0 + rows.length) * es); arr.set(old);
    acc.setArray(arr); rows.forEach((r, i) => acc.setElement(n0 + i, r));
  }
  accs.forEach((a, si) => grow(a, extra.rows[si]));
  const nN = n0 + extra.w.length;
  idxAcc.setArray(nN > 65535 ? new Uint32Array(newIdx) : new Uint16Array(newIdx));
  const rest = new Float32Array(nN * 3); rest.set(p.rest); extra.rest.forEach((r, i) => rest.set(r, (n0 + i) * 3));
  p.rest = rest; p.w.push(...extra.w); p.n = nN;
  log(`cape sheet: ${[...key.values()].filter((i) => inC[i]).length} welded verts; cut ${cut.length} fused triangles, capped ${caps} holes with ${capTris} triangles (+${extra.w.length} verts)`);

  // weights: the sheet follows cape bones only (plus the upper-back blend at the collar); the body drops cape bones
  let fixedC = 0, fixedB = 0;
  const isCapeV = (i) => (i < n0 ? cape(i) : inCextra.has(i));
  for (let i = 0; i < nN; i++) {
    const m = p.w[i], y = p.rest[i * 3 + 1];
    if (isCapeV(i)) {
      const f = smooth(2.02, 2.3, y); let ch = false;
      for (const [j, w] of [...m]) { if (isCape[j]) continue; const nw = isTorso[j] ? w * f : 0; if (nw < 1e-4) m.delete(j); else m.set(j, nw); ch = true; }
      let cw = 0; for (const [j, w] of m) if (isCape[j]) cw += w;
      if (cw < 1e-4) throw new Error('cape vertex without cape weight');
      if (ch) fixedC++;
    } else {
      let had = false; for (const [j] of [...m]) if (isCape[j]) { m.delete(j); had = true; }
      if (m.size === 0) throw new Error('body vertex bound only to the cape at y=' + y.toFixed(2));
      if (had) fixedB++;
    }
    let s = 0; for (const w of m.values()) s += w; for (const [j, w] of m) m.set(j, w / s);
  }
  log(`weights: ${fixedC} cape verts freed from body bones, ${fixedB} body verts freed from cape bones`);
  p.capeMask = new Uint8Array(nN); for (let i = 0; i < nN; i++) p.capeMask[i] = isCapeV(i) ? 1 : 0;
}

// ------------------------------------------------------------------ 2. cape grid: 7 chains x 10 segments
const lv = [1, 2, 3, 4, 5], ch = (c) => lv.map((k) => `Cape${c}_0${k}`);
log('insert LM', R.insertChain(ch('L'), ch('M'), ch('LM')).verts, 'insert MR', R.insertChain(ch('M'), ch('R'), ch('MR')).verts);
// outer chains along the torn edges: the part of the L/R weight lying outside the chain line moves to a new chain there
function outerChain(inner, names, sign, edgeX) {
  const P = inner.map((n) => R.pos(n));                       // joint heads, top to bottom
  const xo = edgeX;                                           // |x| of the new chain at each level
  P.forEach((p, k) => { const W = new Float32Array(R.world(inner[k])); W[12] = sign * xo[k]; R.addBone(names[k], k === 0 ? R.joints[R.idx(inner[0])].getParentNode().getName() : names[k - 1], W, inner[k]); });
  const at = (arr, y) => { if (y >= P[0][1]) return arr[0]; for (let k = 0; k < P.length - 1; k++) if (y >= P[k + 1][1]) { const t = (P[k][1] - y) / (P[k][1] - P[k + 1][1]); return arr[k] + (arr[k + 1] - arr[k]) * t; } return arr[arr.length - 1]; };
  const xi = P.map((p) => Math.abs(p[0]));
  let moved = 0;
  for (const p of R.prims) for (let i = 0; i < p.n; i++) {
    const m = p.w[i], x = sign * p.rest[i * 3], y = p.rest[i * 3 + 1];
    for (let k = 0; k < inner.length; k++) {
      const a = R.idx(inner[k]), w = m.get(a); if (!w) continue;
      const x0 = at(xi, y), x1 = at(xo, y), s = Math.min(1, Math.max(0, (x - x0) / Math.max(0.02, x1 - x0)));
      if (s <= 1e-4) continue;
      if (s >= 1 - 1e-4) m.delete(a); else m.set(a, w * (1 - s));
      const b = R.idx(names[k]); m.set(b, (m.get(b) || 0) + w * s); moved++;
    }
  }
  return moved;
}
const EDGE_X = [0.34, 0.47, 0.59, 0.69, 0.77];
log('outer L', outerChain(ch('L'), ch('LO'), 1, EDGE_X), 'outer R', outerChain(ch('R'), ch('RO'), -1, EDGE_X));
const CHAINS = ['RO', 'R', 'MR', 'M', 'LM', 'L', 'LO'];             // by ascending x
const HEM_Y = 0.2;                                                  // the torn hem ends about here on every chain
const capeTail = {};
for (const c of CHAINS) for (const k of lv) {
  const nm = `Cape${c}_0${k}`;
  if (k < 5) { R.splitBone(nm, { n: 2, names: [nm + 'b'] }); continue; }
  const W = R.world(nm), t = (W[13] - HEM_Y) / -W[5];               // run the last bone along its own axis down to the hem
  capeTail[c] = [W[12] + W[4] * t * 0.3, HEM_Y, W[14] + W[6] * t];   // (keep most of the sideways splay out of it: the hem is no wider)
  R.splitBone(nm, { n: 2, tail: capeTail[c], names: [nm + 'b'] });
}
// geometric skinning of the sheet on the 7 x 10 grid: lateral hat functions between neighbouring chains (by x at the
// vertex's height), smooth cross-fades at every joint along the chain (by height). Independent of the old weights.
{
  const p = body, isCape = J(/^Cape/);
  const names = CHAINS.map((c) => lv.flatMap((k) => [`Cape${c}_0${k}`, `Cape${c}_0${k}b`]));
  const ids = names.map((ns) => ns.map((n) => R.idx(n)));
  const pts = names.map((ns, ci) => [...ns.map((n) => R.pos(n)), capeTail[CHAINS[ci]]]);        // 11 points per chain, top to bottom
  const xAt = (ci, y) => { const P = pts[ci]; if (y >= P[0][1]) return P[0][0]; for (let k = 0; k < 10; k++) if (y >= P[k + 1][1]) { const t = (P[k][1] - y) / (P[k][1] - P[k + 1][1]); return P[k][0] + (P[k + 1][0] - P[k][0]) * t; } return P[10][0]; };
  const sm = (x) => { x = Math.min(1, Math.max(0, x)); return x * x * (3 - 2 * x); };
  const along = (ci, y, out) => {                                    // out[k] = weight of segment k of chain ci
    const P = pts[ci]; let prev = 1;
    for (let s = 0; s < 10; s++) {
      let next = 0;
      if (s < 9) { const yj = P[s + 1][1], hw = 0.5 * Math.min(P[s][1] - yj, yj - P[s + 2][1]); next = sm((yj - y) / (2 * hw) + 0.5); }
      out[s] = prev - next; prev = next;
    }
  };
  const la = new Array(10), cnt = new Array(7).fill(0);
  let done = 0;
  for (let i = 0; i < p.n; i++) {
    if (!p.capeMask[i]) continue;
    const m = p.w[i], x = p.rest[i * 3], y = p.rest[i * 3 + 1];
    let other = 0; for (const [j, w] of [...m]) { if (isCape[j]) m.delete(j); else other += w; }
    const xs = CHAINS.map((_, ci) => xAt(ci, y));
    let c0 = 0; while (c0 < 5 && x > xs[c0 + 1]) c0++;
    const a = Math.min(1, Math.max(0, (x - xs[c0]) / Math.max(1e-4, xs[c0 + 1] - xs[c0])));
    for (const [ci, wl] of [[c0, 1 - a], [c0 + 1, a]]) {
      if (wl < 1e-4) continue; along(ci, y, la); cnt[ci]++;
      for (let s = 0; s < 10; s++) if (la[s] > 1e-4) m.set(ids[ci][s], (m.get(ids[ci][s]) || 0) + la[s] * wl * (1 - other));
    }
    done++;
  }
  log(`cape grid weights: ${done} verts on 7 x 10 joints; per chain`, cnt.join(','));
}

// ------------------------------------------------------------------ 3. tabard, tassets, chest, neck
for (const k of [1, 2, 3]) { const nm = `Tabard_0${k}`; R.splitBone(nm, k === 3 ? { n: 2, tail: 'auto', names: [nm + 'b'] } : { n: 2, names: [nm + 'b'] }); }
for (const s of ['Left', 'Right']) log(s + 'Tasset', R.splitBone(s + 'Tasset', { cuts: [0.46], tail: 'auto', names: [s + 'Tasset2'], blend: 0.45 }).len.toFixed(2));
R.splitBone('Spine2', { n: 2, tail: 'Neck', names: ['Spine3'] });
R.splitBone('Neck', { n: 2, tail: 'Head', names: ['Neck1'] });

// ------------------------------------------------------------------ 4. twist joints
for (const s of ['Left', 'Right']) {
  R.splitBone(s + 'Arm', { n: 2, tail: s + 'ForeArm', names: [s + 'ArmTwist'] });
  R.splitBone(s + 'ForeArm', { cuts: [0.34, 0.67], tail: s + 'Hand', names: [s + 'ForeArmTwist1', s + 'ForeArmTwist2'] });
  R.splitBone(s + 'UpLeg', { n: 2, tail: s + 'Leg', names: [s + 'UpLegTwist'] });
  R.splitBone(s + 'Leg', { n: 2, tail: s + 'Foot', names: [s + 'LegTwist'] });
}

const st = R.stats();
log('joints', st.joints.length, 'verts', st.verts, 'verts with >4 influences before pruning', st.over4);
const unused = st.joints.filter((j) => j.influenced === 0).map((j) => j.name);
log('joints without vertices:', unused.join(', '));
log('saved', path.relative(here, OUT), await R.save(OUT), (fs.statSync(OUT).size / 1e6).toFixed(2) + ' MB');
// bone map for the README / the viewer
const parentOf = (j) => { const p = j.getParentNode(); return p && R.byName.has(p.getName()) ? p.getName() : null; };
fs.writeFileSync(path.resolve(here, 'assets/bones.json'), JSON.stringify(R.joints.map((j) => ({ name: j.getName(), parent: parentOf(j) })), null, 0));
