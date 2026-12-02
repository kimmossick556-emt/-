// author/core.mjs — the procedural animation kit used by author_clips.mjs
//   Rig      : rest skeleton + FK (gl-matrix), poses written as rotations in model axes carried by the parent
//   SOD      : second-order dynamics (anticipation / overshoot / settle) for every authored parameter
//   tracks   : tiny keyframe DSL with per-key easing
//   Cloak    : strand simulation (rest-shape springs, inertia, drag against wind, colliders, neighbour ordering)
import { mat4, vec3, quat } from '../../tools/node_modules/gl-matrix/esm/index.js';
export { mat4, vec3, quat };

export const DEG = Math.PI / 180;
export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const lerp = (a, b, t) => a + (b - a) * t;
export const sstep = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
const EASE = {
  io: (t) => t * t * t * (t * (t * 6 - 15) + 10), l: (t) => t, i: (t) => t * t * t, o: (t) => 1 - Math.pow(1 - t, 3),
  i2: (t) => t * t, o2: (t) => 1 - (1 - t) * (1 - t), h: (t) => (t >= 1 ? 1 : 0),
  back: (t) => { const s = 1.9, u = t - 1; return 1 + (s + 1) * u * u * u + s * u * u; },
};
/** tr([[t, v, ease?], ...]) -> f(t). Value holds before the first and after the last key; `ease` shapes the move INTO its key. */
export function tr(keys) {
  return (t) => {
    if (t <= keys[0][0]) return keys[0][1];
    for (let i = 1; i < keys.length; i++) if (t < keys[i][0]) { const a = keys[i - 1], b = keys[i]; return lerp(a[1], b[1], EASE[b[2] || 'io']((t - a[0]) / (b[0] - a[0]))); }
    return keys[keys.length - 1][1];
  };
}
/** bump(t0, rise, hold, fall) -> 0..1 envelope */
export const bump = (t, t0, rise, hold, fall) => sstep(t0, t0 + rise, t) * (1 - sstep(t0 + rise + hold, t0 + rise + hold + fall, t));
export function mulberry(seed) { let s = seed >>> 0; return () => { s = (s + 0x6D2B79F5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }

/** Second-order dynamics (f Hz, zeta damping, r initial response): y follows x with spring feel. */
export class SOD {
  constructor(f, z, r, x0 = 0) { this.z = z; this.r = r; this.setF(f); this.xp = x0; this.y = x0; this.yd = 0; }
  /** retune on the fly: burst windows raise f so a release lands in a few frames, then the float returns */
  setF(f) { this.k1 = this.z / (Math.PI * f); this.k2 = 1 / ((2 * Math.PI * f) ** 2); this.k3 = (this.r * this.z) / (2 * Math.PI * f); }
  reset(x) { this.xp = x; this.y = x; this.yd = 0; }
  step(T, x) { const xd = (x - this.xp) / T; this.xp = x; const k2 = Math.max(this.k2, (T * T) / 2 + (T * this.k1) / 2, T * this.k1);
    this.y += T * this.yd; this.yd += (T * (x + this.k3 * xd - this.y - this.k1 * this.yd)) / k2; return this.y; }
}

export const qEuler = (p, y, r) => { const q = quat.create(); quat.rotateY(q, q, y); quat.rotateX(q, q, p); quat.rotateZ(q, q, r); return q; };   // roll, then pitch, then yaw
export const qAxis = (ax, a) => quat.setAxisAngle(quat.create(), ax, a);
const _a = vec3.create(), _b = vec3.create();
export function qFromTo(out, a, b) {       // shortest arc between unit vectors
  const d = vec3.dot(a, b);
  if (d > 0.999999) return quat.identity(out);
  if (d < -0.999999) { vec3.cross(_a, [1, 0, 0], a); if (vec3.length(_a) < 1e-4) vec3.cross(_a, [0, 0, 1], a); vec3.normalize(_a, _a); return quat.setAxisAngle(out, _a, Math.PI); }
  vec3.cross(_a, a, b); out[0] = _a[0]; out[1] = _a[1]; out[2] = _a[2]; out[3] = 1 + d; return quat.normalize(out, out);
}

export class Rig {
  constructor(doc) {
    const skin = doc.getRoot().listSkins()[0];
    this.nodes = skin.listJoints(); this.names = this.nodes.map((n) => n.getName()); this.N = this.nodes.length;
    this.index = new Map(this.names.map((n, i) => [n, i]));
    this.parent = this.nodes.map((n) => { const p = n.getParentNode(); return p && this.index.has(p.getName()) ? this.index.get(p.getName()) : -1; });
    // topological order
    this.order = []; const seen = new Set(); const visit = (i) => { if (seen.has(i)) return; if (this.parent[i] >= 0) visit(this.parent[i]); seen.add(i); this.order.push(i); };
    for (let i = 0; i < this.N; i++) visit(i);
    this.restT = this.nodes.map((n) => vec3.clone(n.getTranslation())); this.restR = this.nodes.map((n) => quat.clone(n.getRotation())); this.restS = this.nodes.map((n) => vec3.clone(n.getScale()));
    this.T = this.restT.map((v) => vec3.clone(v)); this.R = this.restR.map((q) => quat.clone(q)); this.S = this.restS.map((v) => vec3.clone(v));
    this.W = this.nodes.map(() => mat4.create()); this.WR = this.nodes.map(() => quat.create());
    this.fk();
    this.restW = this.W.map((m) => mat4.clone(m)); this.restWR = this.WR.map((q) => quat.clone(q));
    this.restP = this.W.map((m) => vec3.fromValues(m[12], m[13], m[14]));
    this.restPR = this.parent.map((p) => (p >= 0 ? quat.clone(this.restWR[p]) : quat.create()));     // parent's rest world rotation
    this.restPRi = this.restPR.map((q) => quat.invert(quat.create(), q));
  }
  id(n) { const i = this.index.get(n); if (i === undefined) throw new Error('no joint ' + n); return i; }
  has(n) { return this.index.has(n); }
  reset() { for (let i = 0; i < this.N; i++) { vec3.copy(this.T[i], this.restT[i]); quat.copy(this.R[i], this.restR[i]); vec3.copy(this.S[i], this.restS[i]); } }
  /** world matrices for all joints (or only `list`, which must be parent-first) */
  fk(list = this.order) {
    const L = mat4.create();
    for (const i of list) { mat4.fromRotationTranslationScale(L, this.R[i], this.T[i], this.S[i]); const p = this.parent[i];
      if (p >= 0) { mat4.multiply(this.W[i], this.W[p], L); quat.multiply(this.WR[i], this.WR[p], this.R[i]); } else { mat4.copy(this.W[i], L); quat.copy(this.WR[i], this.R[i]); } }
  }
  wpos(i, out = vec3.create()) { const m = this.W[i]; return vec3.set(out, m[12], m[13], m[14]); }
  /** local rotation = rest, turned by D given in model axes as they were at rest (carried along by the parent) */
  turn(name, D) { const i = typeof name === 'number' ? name : this.id(name); const q = this.R[i];
    quat.multiply(q, this.restPRi[i], D); quat.multiply(q, q, this.restPR[i]); quat.multiply(q, q, this.restR[i]); }
  /** local rotation = rest spun about its own local axis */
  spin(name, axis, a) { const i = this.id(name); quat.multiply(this.R[i], this.restR[i], qAxis(axis, a)); }
  move(name, x, y, z) { const i = this.id(name); vec3.set(this.T[i], this.restT[i][0] + x, this.restT[i][1] + y, this.restT[i][2] + z); }
  place(name, x, y, z) { vec3.set(this.T[this.id(name)], x, y, z); }
  scale(name, s) { const i = this.id(name); if (typeof s === 'number') vec3.set(this.S[i], s, s, s); else vec3.copy(this.S[i], s); }
  rot(name, q) { quat.copy(this.R[this.id(name)], q); }
}

/** Cloak strands, solved as one heavy garment.
 *  - Strands live in the body's frame: the body's own motion is carried rigidly, and only a soft-limited slip
 *    (P.slip units/s) reaches the simulation, so a 4-frame dash gives a strong, bounded lag instead of an explosion.
 *  - Rest-shape springs (stiff roots, looser tips), heavy damping, soft two-sided links between neighbouring strands.
 *  - Every segment is held inside a cone round its body-follow rest direction (P.coneRoot..P.coneTip), may not point
 *    above the horizon, and may not turn faster than P.omega rad/s.  */
export class Cloak {
  constructor(rig, strands, opts = {}) {
    this.rig = rig; this.rand = mulberry(7); this.body = rig.id(opts.frame || 'body');
    this.S = strands.map((names) => {
      const ids = names.map((n) => rig.id(n)), n = ids.length;
      const len = []; for (let k = 0; k < n - 1; k++) len.push(vec3.length(rig.restT[ids[k + 1]]));
      len.push(len[n - 2] * 0.9);
      const x = []; for (let k = 0; k < n; k++) x.push(vec3.clone(rig.restP[ids[k]]));
      x.push(vec3.transformMat4(vec3.create(), [0, len[n - 1], 0], rig.restW[ids[n - 1]]));
      const total = len.reduce((a, b) => a + b, 0); let acc = 0; const u = len.map((l) => { acc += l; return acc / total; });
      return { names, ids, n, len, x, xp: x.map((v) => vec3.clone(v)), u, rootParent: rig.parent[ids[0]], wr: ids.map(() => quat.create()), pd: ids.map(() => vec3.create()), phase: this.rand() * 6.283, restX: x.map((v) => vec3.clone(v)) };
    });
    const az = (s) => Math.atan2(s.restX[3][0], s.restX[3][2]);
    this.ringOrder = this.S.map((_, i) => i).sort((a, b) => az(this.S[a]) - az(this.S[b]));
    this.pairs = this.ringOrder.map((a, i) => { const b = this.ringOrder[(i + 1) % this.ringOrder.length]; const A = this.S[a], B = this.S[b];
      return { a, b, d: A.restX.map((p, k) => (k < B.restX.length ? vec3.distance(p, B.restX[k]) : 1)) }; });
    this.colliders = opts.colliders || [];
    for (const c of this.colliders) { c.id = rig.id(c.joint); c.local = vec3.transformMat4(vec3.create(), c.c, mat4.invert(mat4.create(), rig.restW[c.id])); }
    for (const s of this.S) s.cs = s.restX.map((p) => { let k = 1; for (const c of this.colliders) { const d = Math.hypot((p[0] - c.c[0]) / c.r[0], (p[1] - c.c[1]) / c.r[1], (p[2] - c.c[2]) / c.r[2]); k = Math.min(k, d * 0.96); } return Math.min(1, k); });
    this.wind = opts.wind || (() => [0, 0, 0]);
    this.P = Object.assign({ stiffRoot: 340, stiffTip: 60, drag: 1.6, dragTip: 4.2, gravity: 1.0, zeta: 0.9, ground: 0.05,
      slip: 4.2, coneRoot: 12, coneTip: 46, omega: 7.0, horizon: 0.12, link: 0.05, airCap: 6 }, opts.params);
    this.Mp = mat4.create(); this.Qp = quat.create(); this.started = false;
  }
  snapToRest() {
    const rig = this.rig, M = mat4.create();
    for (const s of this.S) { mat4.multiply(M, rig.W[rig.parent[s.ids[0]]], mat4.invert(mat4.create(), rig.restW[rig.parent[s.ids[0]]]));
      for (let k = 0; k <= s.n; k++) { vec3.transformMat4(s.x[k], s.restX[k], M); vec3.copy(s.xp[k], s.x[k]); }
      for (let k = 0; k < s.n; k++) { vec3.sub(s.pd[k], s.x[k + 1], s.x[k]); vec3.normalize(s.pd[k], s.pd[k]); } }
    mat4.copy(this.Mp, rig.W[this.body]); quat.copy(this.Qp, rig.WR[this.body]); this.started = true;
  }
  step(dt, t) {
    const rig = this.rig, P = this.P, C = quat.create(), d0 = vec3.create(), tgt = vec3.create(), v = vec3.create(), w = vec3.create(), q = quat.create(), nx = vec3.create(), dir = vec3.create(), ax = vec3.create(), tmp = vec3.create();
    // ---- carry: move every particle with the body, letting through only a soft-limited slip
    const D = mat4.create(), Dq = quat.create(); mat4.invert(D, this.Mp); mat4.multiply(D, rig.W[this.body], D); quat.invert(Dq, this.Qp); quat.multiply(Dq, rig.WR[this.body], Dq); quat.normalize(Dq, Dq);
    mat4.copy(this.Mp, rig.W[this.body]); quat.copy(this.Qp, rig.WR[this.body]);
    const cap = P.slip * dt;
    for (const s of this.S) { for (let i = 1; i <= s.n; i++) { const x = s.x[i]; vec3.transformMat4(tmp, x, D); vec3.sub(tmp, tmp, x); const l = vec3.length(tmp); if (l < 1e-9) continue;
        const keep = 1 - (cap * Math.tanh(l / cap)) / l; vec3.scaleAndAdd(x, x, tmp, keep); vec3.scaleAndAdd(s.xp[i], s.xp[i], tmp, keep); }
      for (let k = 0; k < s.n; k++) vec3.transformQuat(s.pd[k], s.pd[k], Dq); }
    // ---- neighbours move together: soft two-sided links at every level
    for (const pr of this.pairs) { const A = this.S[pr.a], B = this.S[pr.b];
      for (let k = 1; k <= Math.min(A.n, B.n); k++) { vec3.sub(dir, B.x[k], A.x[k]); const l = vec3.length(dir); if (l < 1e-6) continue; const rest = pr.d[k];
        const e = l - rest, g = (e < 0 ? P.link * 2 : P.link) * 0.5 * e / l; vec3.scaleAndAdd(A.x[k], A.x[k], dir, g); vec3.scaleAndAdd(B.x[k], B.x[k], dir, -g); } }
    const cm = this.colliders.map((c) => ({ p: vec3.transformMat4(vec3.create(), c.local, rig.W[c.id]), q: rig.WR[c.id], qi: quat.invert(quat.create(), rig.WR[c.id]), r: c.r }));
    const wmax = P.omega * dt;
    for (const s of this.S) {
      const ids = s.ids, pr = s.rootParent;
      vec3.copy(s.xp[0], s.x[0]); vec3.transformMat4(s.x[0], rig.restT[ids[0]], rig.W[pr]);
      let parentWR = rig.WR[pr];
      for (let k = 0; k < s.n; k++) {
        quat.multiply(C, parentWR, rig.restR[ids[k]]); vec3.transformQuat(d0, [0, 1, 0], C);
        const u = s.u[k], i = k + 1, x = s.x[i], xp = s.xp[i];
        vec3.scaleAndAdd(tgt, s.x[k], d0, s.len[k]);
        const stiff = lerp(P.stiffRoot, P.stiffTip, Math.pow(u, 0.7)), drag = lerp(P.drag, P.dragTip, u);
        vec3.sub(v, x, xp);
        const air = this.wind(x, t, u, s);
        let rx = air[0] - v[0] / dt, ry = air[1] - v[1] / dt, rz = air[2] - v[2] / dt; const rl = Math.hypot(rx, ry, rz);
        if (rl > P.airCap) { const sc = P.airCap * Math.tanh(rl / P.airCap) / rl; rx *= sc; ry *= sc; rz *= sc; }          // the air can only push so hard
        const lw = Math.min(1, s.len[k] / 0.3);                               // short strands are not lighter: same angle of sway as the long ones
        w[0] = (tgt[0] - x[0]) * stiff + rx * drag * lw; w[1] = (tgt[1] - x[1]) * stiff + (ry * drag - P.gravity) * lw; w[2] = (tgt[2] - x[2]) * stiff + rz * drag * lw;
        const dmp = Math.exp(-2 * P.zeta * Math.sqrt(stiff) * dt);          // near-critical damping at every level: one swing out, one settle
        nx[0] = x[0] + v[0] * dmp + w[0] * dt * dt; nx[1] = x[1] + v[1] * dmp + w[1] * dt * dt; nx[2] = x[2] + v[2] * dmp + w[2] * dt * dt;
        for (const c of cm) { vec3.sub(dir, nx, c.p); vec3.transformQuat(dir, dir, c.qi); const sc = s.cs[i];
          const e = Math.hypot(dir[0] / (c.r[0] * sc), dir[1] / (c.r[1] * sc), dir[2] / (c.r[2] * sc));
          if (e < 1 && e > 1e-5) { vec3.scale(dir, dir, 1 / e); vec3.transformQuat(dir, dir, c.q); vec3.add(nx, c.p, dir); } }
        if (nx[1] < P.ground) nx[1] = P.ground;
        vec3.sub(dir, nx, s.x[k]); vec3.normalize(dir, dir);
        // cone round the body-follow rest direction: tight at the root, wider toward the tip
        const cone = lerp(P.coneRoot, P.coneTip, Math.pow(u, 0.8)) * DEG, cd = clamp(vec3.dot(dir, d0), -1, 1), a0 = Math.acos(cd);
        if (a0 > cone) { vec3.cross(ax, d0, dir); if (vec3.length(ax) > 1e-6) { vec3.normalize(ax, ax); quat.setAxisAngle(q, ax, cone); vec3.transformQuat(dir, d0, q); } else vec3.copy(dir, d0); }
        // never above the horizon
        const hz = Math.max(P.horizon, d0[1] + 0.04); if (dir[1] > hz) { dir[1] = hz; vec3.normalize(dir, dir); }      // (authored up-curls at the tips keep their rest angle)
        // bounded turn rate relative to the body
        const pd = s.pd[k], c2 = clamp(vec3.dot(pd, dir), -1, 1), a1 = Math.acos(c2);
        if (a1 > wmax) { vec3.cross(ax, pd, dir); if (vec3.length(ax) > 1e-7) { vec3.normalize(ax, ax); quat.setAxisAngle(q, ax, wmax); vec3.transformQuat(dir, pd, q); vec3.normalize(dir, dir); } }
        vec3.copy(pd, dir);
        vec3.scaleAndAdd(nx, s.x[k], dir, s.len[k]);
        if (nx[1] < P.ground) nx[1] = P.ground;
        // velocity that the limits removed is gone for good (inelastic), which is what makes it read as heavy cloth
        vec3.sub(tmp, nx, x); const sp = vec3.length(tmp), vcap = (P.slip * 1.6) * dt; if (sp > vcap) vec3.scaleAndAdd(xp, nx, tmp, -vcap / sp); else vec3.copy(xp, x);
        vec3.copy(x, nx);
        qFromTo(q, d0, dir); quat.multiply(s.wr[k], q, C); quat.normalize(s.wr[k], s.wr[k]); parentWR = s.wr[k];
      }
    }
  }
  writePose() {
    const rig = this.rig, inv = quat.create();
    for (const s of this.S) { let parentWR = rig.WR[s.rootParent];
      for (let k = 0; k < s.n - 1; k++) { quat.invert(inv, parentWR); quat.multiply(rig.R[s.ids[k]], inv, s.wr[k]); quat.normalize(rig.R[s.ids[k]], rig.R[s.ids[k]]); parentWR = s.wr[k]; }
      // the last joint only has a free tip to aim at: let it carry on its parent's curl instead (follow-through)
      const ip = s.ids[s.n - 2], il = s.ids[s.n - 1], d = quat.create(); quat.invert(d, rig.restR[ip]); quat.multiply(d, d, rig.R[ip]); quat.slerp(d, quat.create(), d, 0.7);
      quat.multiply(rig.R[il], rig.restR[il], d); quat.normalize(rig.R[il], rig.R[il]); }
  }
}
