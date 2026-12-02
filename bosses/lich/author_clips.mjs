// author_clips.mjs — procedural authoring of the six Flame Lich clips, baked into the GLB.
//   node author_clips.mjs [assets/lich_rig.glb] [assets/lich.glb]
// Every clip is a set of timed parameter tracks (authoring intent: anticipation, release, impact, recovery) pushed
// through second-order dynamics (overshoot / settle), layered with drag terms so motion travels down each chain
// (hips -> spine -> chest -> neck -> head -> crest, shoulder -> arm -> wrist -> talons), with the cloak solved as
// 22 simulated strands. The result is sampled to keys (LINEAR) for every joint that moves. Also writes src/meta.json
// (clip lengths + event times) so the viewer's effects stay locked to the motion.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { NodeIO } from '../tools/node_modules/@gltf-transform/core/dist/index.js';
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '../tools/node_modules/@gltf-transform/extensions/dist/index.js';
import { prune, reorder, quantize } from '../tools/node_modules/@gltf-transform/functions/dist/index.js';
import { MeshoptDecoder, MeshoptEncoder as Enc } from '../tools/node_modules/meshoptimizer/index.module.js';
import { Rig, Cloak, SOD, tr, bump, sstep, lerp, clamp, DEG, qEuler, qAxis, quat, vec3, mat4, mulberry } from './author/core.mjs';
import { CLIPS, TARGET } from './author/clips.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const inp = path.resolve(here, process.argv[2] || 'assets/lich_rig.glb'), out = path.resolve(here, process.argv[3] || 'assets/lich.glb');
const only = process.env.ONLY ? process.env.ONLY.split(',') : null;
await MeshoptDecoder.ready; await Enc.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': Enc });
const doc = await io.read(inp);
const rig = new Rig(doc);

// ---------------------------------------------------------------- rig description
const STRANDS = [];
for (const side of ['F', 'B']) for (let i = 0; i < 12; i++) { const b = `cloak${side}_${String(i).padStart(2, '0')}`; if (rig.has(b + '_0')) STRANDS.push([0, 1, 2].flatMap((k) => [`${b}_${k}`, `${b}_${k}b`])); }
const SPINE = ['spine', 'spine_1', 'chest', 'chest_1'], NECK = ['neck', 'neck_1', 'head'], NECK_W = [0.2, 0.25, 0.55];
const SHARDS = ['shard_00', 'shard_01', 'shard_02', 'shard_03', 'shard_04'];
const FX = ['fx_orb_0', 'fx_orb_1', 'fx_orb_2', 'fx_slash', 'fx_ring', 'fx_halo2a', 'fx_halo2b', 'fx_sun', 'fx_burst', 'fx_vines', ...[0, 1, 2, 3, 4, 5, 6].map((i) => 'fx_spike_' + i)];
const CORE_LIST = ['root', 'body', ...SPINE, ...NECK].map((n) => rig.id(n));

// parameters: everything the clips may drive. [filter Hz, damping, response] or null = used as authored
const F = { pos: [3.3, 0.72, 0], hip: [3.6, 0.7, 0.1], torso: [3.8, 0.58, 0.25], head: [4.0, 0.62, 0.2], wing: [4.2, 0.5, 0.35], claw: [5.4, 0.48, 0.3], halo: [1.5, 0.32, 0] };
const LEAD = 0.045;      // the filters trail their targets by about this much; authoring times are impact times
const PARAMS = { px: F.pos, py: F.pos, pz: F.pos, hp: F.hip, hy: F.hip, hr: F.hip, tp: F.torso, ty: F.torso, tr: F.torso, np: F.head, ny: F.head, nr: F.head, look: [2, 1, 0],
  hhx: F.halo, hhz: F.halo, hbx: F.halo, hbz: F.halo, hhs: null, hbs: null, sho: null, shr: [1.4, 0.5, 0], shy: [1.4, 0.5, 0], ra: null, rs: null, rsc: [3, 0.5, 0], core: [5, 0.5, 0] };
for (const s of ['L', 'R']) Object.assign(PARAMS, { [s + 'sr']: F.wing, [s + 'ss']: F.wing, [s + 'st']: F.wing, [s + 'ar']: F.wing, [s + 'as']: F.wing, [s + 'at']: F.wing,
  [s + 'cr']: F.claw, [s + 'cs']: F.claw, [s + 'ct']: F.claw, [s + 'sn']: F.claw, [s + 'cu']: F.claw });
const KEYS = Object.keys(PARAMS);

// what "alive" means when nothing else is asked of him: all terms are whole cycles of the 8 s idle loop
const TAU = Math.PI * 2, w8 = TAU / 8;
function life(t, k = 1) {
  const s = Math.sin, p = {};
  p.py = (0.075 * s(2 * w8 * t) + 0.03 * s(3 * w8 * t + 1.3)) * k; p.px = 0.05 * s(w8 * t + 0.6) * k; p.pz = 0.035 * s(2 * w8 * t + 2.1) * k;
  p.hr = 1.6 * s(w8 * t + 1.1) * k; p.hy = 2.5 * s(w8 * t + 2.0) * k; p.hp = 1.2 * s(2 * w8 * t + 1.0) * k;
  p.tp = 2.2 * s(2 * w8 * t - 0.6) * k; p.ty = 3.5 * s(w8 * t + 1.2) * k; p.tr = 1.5 * s(w8 * t - 0.3) * k; p.nr = 3 * s(w8 * t + 0.9) * k;
  p.Lsr = (5 * s(2 * w8 * t - 1.0) + 2 * s(3 * w8 * t)) * k; p.Rsr = (5 * s(2 * w8 * t - 1.5) + 2 * s(3 * w8 * t + 2)) * k;
  p.Lss = 4 * s(w8 * t + 0.4) * k; p.Rss = 4 * s(w8 * t + 1.4) * k; p.Lst = 3 * s(2 * w8 * t) * k; p.Rst = 3 * s(2 * w8 * t + 0.8) * k;
  p.Lsn = 0.12 * s(2 * w8 * t + 0.3) * k; p.Rsn = 0.12 * s(2 * w8 * t + 1.1) * k; p.Lcu = 0.1 * s(3 * w8 * t) * k; p.Rcu = 0.1 * s(3 * w8 * t + 1.7) * k;
  p.hhx = 5 * s(w8 * t); p.hhz = 5 * Math.cos(w8 * t); p.hbx = 4 * s(w8 * t + 2); p.hbz = 4 * Math.cos(w8 * t + 2);
  p.hhs = -45 * t; p.hbs = 45 * t; p.sho = 45 * t; p.ra = 14 * s(w8 * t); p.rs = -45 * t;
  const beat = Math.pow(0.5 + 0.5 * s(4 * w8 * t), 6); p.core = 0.07 * beat; p.look = 0.85;
  return p;
}

// ---------------------------------------------------------------- pose from parameters (stateful: lag filters)
function makeState(P0, fm = 1) {
  const lp = (x0 = 0) => new SOD(2.1, 0.42, 0, x0);
  return { f: Object.fromEntries(KEYS.map((k) => [k, PARAMS[k] ? new SOD(PARAMS[k][0] * fm, PARAMS[k][1], PARAMS[k][2], P0[k] || 0) : null])),
    pos: [lp(P0.px), lp(P0.py), lp(P0.pz)], hy: lp(P0.hy), tor: [0, 1, 2].map(() => [lp(), lp(), lp()]), head: [0, 1].map(() => [lp(), lp(), lp()]),
    wing: { L: [0, 1].map(() => [lp(), lp(), lp()]), R: [0, 1].map(() => [lp(), lp(), lp()]) }, lookF: [new SOD(3.0, 0.8, 0), new SOD(3.0, 0.8, 0)] };
}
const _d = vec3.create(), _q = quat.create(), _h = vec3.create();
function pose(P, st, dt, clip, t) {
  const R = rig, f = (k) => P[k] || 0;
  R.move('body', f('px'), f('py'), f('pz')); R.turn('body', qEuler(f('hp') * DEG, f('hy') * DEG, f('hr') * DEG));
  // inertia of the hover: where the body was a moment ago
  const lx = st.pos[0].step(dt, f('px')), ly = st.pos[1].step(dt, f('py')), lz = st.pos[2].step(dt, f('pz'));
  const dragP = clamp((lz - f('pz')) * 46, -22, 22), dragR = clamp((f('px') - lx) * 46, -22, 22), dragY = clamp((f('py') - ly) * 60, -30, 30);
  const lhy = st.hy.step(dt, f('hy')), dragYaw = clamp(lhy - f('hy'), -40, 40) * 0.45;
  // spine: each joint takes a quarter of the bend, and each hears about it a little later than the one below
  let y = [f('tp') + dragP, f('ty') + dragYaw, f('tr') + dragR]; const tors = [y];
  for (let k = 0; k < 3; k++) { y = y.map((v, i) => st.tor[k][i].step(dt, v)); tors.push(y); }
  SPINE.forEach((n, k) => R.turn(n, qEuler(tors[k][0] * 0.25 * DEG, tors[k][1] * 0.25 * DEG, tors[k][2] * 0.25 * DEG)));
  // head: aim at the target from where the chest currently faces, then let it trail the torso
  R.fk(CORE_LIST);
  const ic = quat.invert(_q, R.WR[R.id('chest_1')]); vec3.sub(_d, clip.lookAt ? clip.lookAt(t) : TARGET_EYE, R.wpos(R.id('head'), _h)); vec3.normalize(_d, _d); vec3.transformQuat(_d, _d, ic);
  const lk = f('look'), yawN = st.lookF[0].step(dt, clamp(Math.atan2(_d[0], _d[2]) / DEG, -80, 80) * lk), pitN = st.lookF[1].step(dt, clamp(Math.atan2(-_d[1], Math.hypot(_d[0], _d[2])) / DEG, -45, 50) * lk);
  const trail = [(tors[3][0] - tors[0][0]) * 0.5, (tors[3][1] - tors[0][1]) * 0.5, (tors[3][2] - tors[0][2]) * 0.5];
  let h = [f('np') + pitN + trail[0], f('ny') + yawN + trail[1], f('nr') + trail[2]]; const heads = [h];
  for (let k = 0; k < 2; k++) { h = h.map((v, i) => st.head[k][i].step(dt, v)); heads.push(h); }
  NECK.forEach((n, k) => R.turn(n, qEuler(heads[k][0] * NECK_W[k] * DEG, heads[k][1] * NECK_W[k] * DEG, heads[k][2] * NECK_W[k] * DEG)));
  // crest: whips against what the head just did
  const cw = [(heads[2][0] - heads[0][0]) * 0.9 - dragP * 0.3, (heads[2][2] - heads[0][2]) * 0.9];
  R.turn('head_spike', qEuler(clamp(cw[0], -25, 25) * DEG, 0, clamp(cw[1], -25, 25) * DEG)); R.turn('head_spike_1', qEuler(clamp(cw[0] * 1.5, -32, 32) * DEG, 0, clamp(cw[1] * 1.5, -32, 32) * DEG));
  // wings. params are in "left wing" terms: raise (+ up), sweep (+ forward), twist (+ blades tip forward); mirrored for the right
  for (const s of ['L', 'R']) {
    const m = s === 'L' ? 1 : -1, g = (k) => f(s + k);
    const W = (ra, sw, tw) => { const q = quat.create(); quat.rotateZ(q, q, m * ra * DEG); quat.rotateY(q, q, -m * sw * DEG); quat.rotateX(q, q, tw * DEG); return q; };
    const sh = [g('sr') - dragY * 0.55, g('ss') + dragP * 0.6 * 1 - m * dragYaw * 0.7, g('st')];
    const l1 = sh.map((v, i) => st.wing[s][0][i].step(dt, v)), l2 = l1.map((v, i) => st.wing[s][1][i].step(dt, v));
    const lagA = l1.map((v, i) => clamp((v - sh[i]) * 0.55, -35, 35)), lagC = l2.map((v, i) => clamp((v - l1[i]) * 0.75, -35, 35));
    R.turn(`shoulder.${s}`, W(sh[0], sh[1], sh[2]));
    R.turn(`arm.${s}`, W(g('ar') + lagA[0], g('as') + lagA[1], g('at') + lagA[2]));
    R.turn(`claw.${s}`, W(g('cr') + lagC[0], g('cs') + lagC[1], g('ct') + lagC[2]));
    const sn = g('sn'), cu = g('cu'), whip = clamp(lagC[0] * 0.5, -14, 14);
    const A = [26, 10, 6], Bc = [6, 15, 22];
    ['', '_1', '_2'].forEach((sfx, k) => {
      R.turn(`claw.${s}.up${sfx}`, qEuler(0, 0, m * (-sn * A[k] - cu * Bc[k] + whip * (k + 1) * 0.4) * DEG));
      R.turn(`claw.${s}.low${sfx}`, qEuler(0, 0, m * (sn * A[k] + cu * Bc[k] + whip * (k + 1) * 0.4) * DEG));
    });
  }
  // halos: gyroscope tilt + spin about their own axis
  R.turn('halo_head', qEuler(f('hhx') * DEG, 0, f('hhz') * DEG)); quat.multiply(R.R[R.id('halo_head')], R.R[R.id('halo_head')], qAxis([0, 1, 0], f('hhs') * DEG));
  R.turn('halo_body', qEuler(f('hbx') * DEG, 0, f('hbz') * DEG)); quat.multiply(R.R[R.id('halo_body')], R.R[R.id('halo_body')], qAxis([0, 1, 0], f('hbs') * DEG));
  // shards orbit the waist
  SHARDS.forEach((n, i) => { const p = R.restP[R.id(n)], a = (f('sho') * (i % 2 ? -1 : 1) + i * 17) * DEG, rs = 1 + f('shr'), c = Math.cos(a), s2 = Math.sin(a);
    const bob = 0.07 * Math.sin(w8 * 2 * t + i * 1.9) + f('shy') * (0.6 + 0.2 * i);
    R.place(n, (p[0] * c + p[2] * s2) * rs + f('px') * 0.8, p[1] + bob + f('py') * 0.8, (-p[0] * s2 + p[2] * c) * rs + f('pz') * 0.8);
    R.rot(n, qEuler(0.4 * Math.sin(w8 * t + i), a + i, 0.5 * Math.sin(w8 * 2 * t + i * 2.3))); });
  R.spin('rune', [0, 1, 0], f('ra') * DEG); R.spin('rune_stars', [0, 1, 0], f('rs') * DEG); R.scale('rune', 1 + f('rsc')); R.scale('rune_stars', 1 + f('rsc') * 1.6);
  R.scale('core', 1 + f('core'));
}
const TARGET_EYE = vec3.fromValues(TARGET[0], 1.15, TARGET[2]);

// ---------------------------------------------------------------- wind for the cloak
function makeWind(clip) {
  const gusts = clip.gusts || [];
  return (x, t, u, s) => {
    // heat rising off the cloak + slow rolling turbulence; all terms periodic over 8 s so the idle loops
    const a = s.phase * 0.35, k = (0.3 + 0.7 * u) * 0.36;      // neighbouring strands see nearly the same air
    let wx = (0.55 * Math.sin(2 * w8 * t + x[1] * 1.7 + a) + 0.35 * Math.sin(5 * w8 * t - x[2] * 2.3 + a * 2.0)) * k;
    let wy = (0.55 + 0.45 * Math.sin(3 * w8 * t + x[0] * 2.1 + a * 1.3) + 0.3 * Math.sin(7 * w8 * t + a * 3.1)) * k;
    let wz = (0.5 * Math.sin(2 * w8 * t + x[0] * 1.9 + a * 0.7) + 0.35 * Math.sin(6 * w8 * t + x[1] * 2.7 + a)) * k;
    const rr = Math.hypot(x[0], x[2]) || 1; wx += (x[0] / rr) * 0.25 * k; wz += (x[2] / rr) * 0.25 * k;      // breathes outward
    for (const g of gusts) {                      // { t, dur, o:[x,y,z], str, up, speed, swirl }
      const d0 = x[0] - g.o[0], d1 = x[1] - g.o[1], d2 = x[2] - g.o[2], d = Math.hypot(d0, d1, d2) || 1e-3;
      const tt = t - g.t - d / (g.speed || 30); if (tt < 0 || tt > g.dur) continue;
      const e = Math.sin(Math.PI * Math.pow(tt / g.dur, 0.6)) * g.str * 0.3 / (1 + d * (g.fall ?? 0.25));
      wx += (d0 / d) * e; wy += (d1 / d) * e + (g.up || 0) * e; wz += (d2 / d) * e;
      if (g.swirl) { wx += (-d2 / d) * e * g.swirl; wz += (d0 / d) * e * g.swirl; }
    }
    return [wx, wy, wz];
  };
}

// ---------------------------------------------------------------- bake
const SUB = 240;
function bakeClip(name, clip) {
  const fps = clip.fps || 60, D = clip.duration, Fn = Math.round(D * fps), loop = !!clip.loop;
  const target = (t) => { const tt = loop ? ((t % D) + D) % D : clamp(t, 0, D); const p = life(loop ? tt : t, clip.calm ? clip.calm(tt) : 1); const c = clip.params(tt);
    for (const k in c) p[k] = (k === 'look' ? 0 : (p[k] || 0)) + c[k]; if (!('look' in c)) p.look = p.look ?? 0.85; return p; };
  rig.reset();
  const st = makeState(target(loop ? -2 * D : -1.5), clip.fmul || 1);
  const cloak = new Cloak(rig, STRANDS, { wind: makeWind(clip), colliders: [
    { joint: 'body', c: [0, 1.42, -0.03], r: [0.66, 0.5, 0.36] }, { joint: 'spine_1', c: [0, 2.2, -0.02], r: [0.52, 0.42, 0.3] }, { joint: 'chest_1', c: [0, 2.62, 0], r: [0.6, 0.3, 0.28] }] });
  const P = {}; let first = true;
  const bw = clip.bursts || [], fm0 = clip.fmul || 1;
  const burstK = (t) => { let k = 0; for (const b of bw) k = Math.max(k, sstep(b[0] - 0.015, b[0], t) * (1 - sstep(b[1], b[1] + 0.1, t)) * (b[2] || 1)); return k; };
  const stepTo = (t, dt) => { const tg = target(t + LEAD * (1 - 0.8 * burstK(t))), fm = fm0 * (1 + 3.4 * burstK(t));
    for (const k of KEYS) { const s = st.f[k]; if (s) { s.setF(PARAMS[k][0] * fm); P[k] = s.step(dt, tg[k] || 0); } else P[k] = tg[k] || 0; }
    pose(P, st, dt, clip, t); rig.fk(CORE_LIST);
    if (first) { rig.fk(); cloak.snapToRest(); first = false; }
    cloak.step(dt, t); };
  const dt = 1 / SUB; let t = loop ? -2 * D : -1.5;
  const Nb = loop ? Math.round(0.8 * fps) : 0;                     // lead-in frames (the end of the previous loop) used to cross-fade the seam
  for (; t < -Nb / fps - 1e-9; t += dt) stepTo(t, dt);
  const lead = { T: rig.names.map(() => new Float32Array(Nb * 3)), R: rig.names.map(() => new Float32Array(Nb * 4)) };
  const rec = { T: rig.names.map(() => new Float32Array((Fn + 1) * 3)), R: rig.names.map(() => new Float32Array((Fn + 1) * 4)), S: rig.names.map(() => new Float32Array((Fn + 1) * 3)) };
  const fxCtx = { rig, P, TARGET, state: {} };
  let simT = t;
  for (let fr = -Nb; fr <= Fn; fr++) {
    const tf = fr / fps;
    while (simT < tf - 1e-9) { simT += dt; stepTo(simT, dt); }
    cloak.writePose(); rig.fk();
    for (const n of FX) rig.scale(n, 1e-4);
    if (clip.fx) clip.fx(tf, fxCtx);
    if (fr < 0) { for (let i = 0; i < rig.N; i++) { lead.T[i].set(rig.T[i], (fr + Nb) * 3); lead.R[i].set(rig.R[i], (fr + Nb) * 4); } continue; }
    for (let i = 0; i < rig.N; i++) { rec.T[i].set(rig.T[i], fr * 3); rec.R[i].set(rig.R[i], fr * 4); rec.S[i].set(rig.S[i], fr * 3); }
  }
  if (loop) for (let i = 0; i < rig.N; i++) {            // close the seam: the loop's tail cross-fades into the lead-in, which flows into key 0 by construction
    const Rr = rec.R[i], Tt = rec.T[i], a = quat.create(), b = quat.create();
    for (let k = 1; k <= Nb; k++) { const fr = Fn - Nb + k, w = k / Nb, e = w * w * (3 - 2 * w);
      const q = Rr.subarray(fr * 4, fr * 4 + 4); quat.copy(a, q);
      if (k < Nb) quat.copy(b, lead.R[i].subarray(k * 4, k * 4 + 4)); else quat.copy(b, Rr.subarray(0, 4));
      quat.slerp(q, a, b, e); quat.normalize(q, q);
      for (let c = 0; c < 3; c++) { const tb = k < Nb ? lead.T[i][k * 3 + c] : Tt[c]; Tt[fr * 3 + c] += (tb - Tt[fr * 3 + c]) * e; } }
  }
  // zero-phase low-pass on the strand rotations (symmetric Gaussian, sigma 40 ms): 8 Hz is cut to 13 %, 15 Hz to nothing
  const cl = new Set(STRANDS.flat().map((n) => rig.id(n))), tmp = new Float32Array((Fn + 1) * 4), sig = 0.040 * fps, rad = Math.max(1, Math.ceil(sig * 3));
  const kern = []; for (let d = -rad; d <= rad; d++) kern.push([d, Math.exp(-(d * d) / (2 * sig * sig))]);
  for (const i of cl) { const Rr = rec.R[i]; tmp.set(Rr);
    for (let fr = 0; fr <= Fn; fr++) { let x = 0, y = 0, z = 0, w = 0;
      for (const [d, wt0] of kern) { const j = loop ? (((fr + d) % Fn) + Fn) % Fn : Math.min(Fn, Math.max(0, fr + d));
        const sg = tmp[j * 4] * tmp[fr * 4] + tmp[j * 4 + 1] * tmp[fr * 4 + 1] + tmp[j * 4 + 2] * tmp[fr * 4 + 2] + tmp[j * 4 + 3] * tmp[fr * 4 + 3] < 0 ? -wt0 : wt0; x += tmp[j * 4] * sg; y += tmp[j * 4 + 1] * sg; z += tmp[j * 4 + 2] * sg; w += tmp[j * 4 + 3] * sg; }
      const l = Math.hypot(x, y, z, w) || 1; Rr[fr * 4] = x / l; Rr[fr * 4 + 1] = y / l; Rr[fr * 4 + 2] = z / l; Rr[fr * 4 + 3] = w / l; }
    if (loop) Rr.set(Rr.subarray(0, 4), Fn * 4); }
  return { name, fps, Fn, D, rec };
}

function writeClip(b) {
  const buffer = doc.getRoot().listBuffers()[0], anim = doc.createAnimation(b.name), n = b.Fn + 1;
  const times = new Float32Array(n); for (let i = 0; i < n; i++) times[i] = i / b.fps;
  const input = doc.createAccessor().setType('SCALAR').setArray(times).setBuffer(buffer);
  let ch = 0;
  const add = (node, pathName, type, arr, norm) => { const o = doc.createAccessor().setType(type).setArray(arr).setBuffer(buffer); if (norm) o.setNormalized(true);
    const s = doc.createAnimationSampler().setInput(input).setOutput(o).setInterpolation('LINEAR'); anim.addSampler(s).addChannel(doc.createAnimationChannel().setTargetNode(node).setTargetPath(pathName).setSampler(s)); ch++; };
  for (let i = 0; i < rig.N; i++) {
    const node = rig.nodes[i], Rr = b.rec.R[i], Tt = b.rec.T[i], Ss = b.rec.S[i], r0 = rig.restR[i], t0 = rig.restT[i], s0 = rig.restS[i];
    let mr = 0, mt = 0, ms = 0;
    for (let f = 0; f < n; f++) { mr = Math.max(mr, 1 - Math.abs(Rr[f * 4] * r0[0] + Rr[f * 4 + 1] * r0[1] + Rr[f * 4 + 2] * r0[2] + Rr[f * 4 + 3] * r0[3]));
      for (let c = 0; c < 3; c++) { mt = Math.max(mt, Math.abs(Tt[f * 3 + c] - t0[c])); ms = Math.max(ms, Math.abs(Ss[f * 3 + c] - s0[c])); } }
    if (mr > 1e-7) { const q = new Int16Array(n * 4); let px = 0, py = 0, pz = 0, pw = 1;
      for (let f = 0; f < n; f++) { let x = Rr[f * 4], y = Rr[f * 4 + 1], z = Rr[f * 4 + 2], w = Rr[f * 4 + 3]; if (x * px + y * py + z * pz + w * pw < 0) { x = -x; y = -y; z = -z; w = -w; } px = x; py = y; pz = z; pw = w;
        q[f * 4] = Math.round(x * 32767); q[f * 4 + 1] = Math.round(y * 32767); q[f * 4 + 2] = Math.round(z * 32767); q[f * 4 + 3] = Math.round(w * 32767); }
      add(node, 'rotation', 'VEC4', q, true); }
    if (mt > 1e-5) add(node, 'translation', 'VEC3', Tt.slice());
    if (ms > 1e-5) add(node, 'scale', 'VEC3', Ss.slice());
  }
  return ch;
}

// ---------------------------------------------------------------- run
const keep = new Map();
if (only) for (const a of doc.getRoot().listAnimations()) if (!only.includes(a.getName())) keep.set(a.getName(), a);
for (const a of doc.getRoot().listAnimations()) if (!keep.has(a.getName())) { a.listChannels().forEach((c) => c.dispose()); a.listSamplers().forEach((s) => s.dispose()); a.dispose(); }
const meta = { target: TARGET, clips: {} };
for (const [name, clip] of Object.entries(CLIPS)) {
  if (only && !only.includes(name)) continue;
  const t0 = Date.now(), b = bakeClip(name, clip), ch = writeClip(b);
  meta.clips[name] = { duration: +b.D.toFixed(4), view: clip.view || 'battle', events: clip.events || {} };
  console.log(`${name.padEnd(20)} ${b.D.toFixed(2)}s  ${b.fps} keys/s  ${ch} channels  (${Date.now() - t0} ms)`);
}
await doc.transform(prune());
if (!process.env.RAW) {
  await doc.transform(reorder({ encoder: Enc }), quantize({ quantizePosition: 14, quantizeNormal: 10, quantizeTexcoord: 12, quantizeWeight: 8 }));
  doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE });
}
await io.write(out, doc);
if (!only) fs.writeFileSync(path.join(here, 'src/meta.json'), JSON.stringify(meta, null, 1));
console.log('wrote', path.relative(here, out), (fs.statSync(out).size / 1e6).toFixed(2), 'MB; joints', rig.N);
