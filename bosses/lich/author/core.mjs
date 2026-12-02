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

/** Cloak strands. Each strand is a joint chain; particles sit on the joints plus one at the tip. */
export class Cloak {
  constructor(rig, strands, opts = {}) {
    this.rig = rig; this.rand = mulberry(7);
    this.S = strands.map((names) => {
      const ids = names.map((n) => rig.id(n)), n = ids.length;
      const len = []; for (let k = 0; k < n - 1; k++) len.push(vec3.length(rig.restT[ids[k + 1]]));
      len.push(len[n - 2] * 0.9);                                         // tip segment
      const x = []; for (let k = 0; k < n; k++) x.push(vec3.clone(rig.restP[ids[k]]));
      const tip = vec3.transformMat4(vec3.create(), [0, len[n - 1], 0], rig.restW[ids[n - 1]]); x.push(tip);
      const total = len.reduce((a, b) => a + b, 0); let acc = 0; const u = len.map((l) => { acc += l; return acc / total; });   // 0..1 along the strand per particle 1..n
      return { names, ids, n, len, x, xp: x.map((v) => vec3.clone(v)), u, rootParent: rig.parent[ids[0]], wr: ids.map(() => quat.create()), phase: this.rand() * 6.283, restX: x.map((v) => vec3.clone(v)) };
    });
    // ring order by azimuth of the strand's mid point, for the no-crossing rule
    const az = (s) => Math.atan2(s.restX[3][0], s.restX[3][2]);
    this.ringOrder = this.S.map((_, i) => i).sort((a, b) => az(this.S[a]) - az(this.S[b]));
    this.pairs = this.ringOrder.map((a, i) => { const b = this.ringOrder[(i + 1) % this.ringOrder.length]; const A = this.S[a], B = this.S[b];
      return { a, b, d: A.restX.map((p, k) => (k < B.restX.length ? vec3.distance(p, B.restX[k]) : 1)) }; });
    this.colliders = opts.colliders || [];                               // { joint, c:[x,y,z] (model rest), r:[rx,ry,rz] }
    for (const c of this.colliders) { c.id = rig.id(c.joint); c.local = vec3.transformMat4(vec3.create(), c.c, mat4.invert(mat4.create(), rig.restW[c.id])); }
    // per-particle shrink so the authored rest shape never collides with its own body
    for (const s of this.S) s.cs = s.restX.map((p) => { let k = 1; for (const c of this.colliders) { const d = Math.hypot((p[0] - c.c[0]) / c.r[0], (p[1] - c.c[1]) / c.r[1], (p[2] - c.c[2]) / c.r[2]); k = Math.min(k, d * 0.96); } return Math.min(1, k); });
    this.wind = opts.wind || (() => [0, 0, 0]);
    this.P = Object.assign({ stiffRoot: 200, stiffTip: 58, drag: 2.0, dragTip: 5.2, gravity: 1.2, damp: 1.8, ground: 0.05 }, opts.params);
  }
  snapToRest() { // put every strand on its rest shape under the current pose
    const rig = this.rig, M = mat4.create();
    for (const s of this.S) { mat4.multiply(M, rig.W[rig.parent[s.ids[0]]], mat4.invert(mat4.create(), rig.restW[rig.parent[s.ids[0]]]));
      for (let k = 0; k <= s.n; k++) { vec3.transformMat4(s.x[k], s.restX[k], M); vec3.copy(s.xp[k], s.x[k]); } }
  }
  /** advance one substep; rig.W of the strand roots' parents must be current */
  step(dt, t) {
    const rig = this.rig, P = this.P, C = quat.create(), d0 = vec3.create(), tgt = vec3.create(), v = vec3.create(), w = vec3.create(), q = quat.create(), nx = vec3.create(), dir = vec3.create();
    const cm = this.colliders.map((c) => ({ p: vec3.transformMat4(vec3.create(), c.local, rig.W[c.id]), q: rig.WR[c.id], qi: quat.invert(quat.create(), rig.WR[c.id]), r: c.r }));
    for (const s of this.S) {
      const ids = s.ids, pr = s.rootParent;
      // root follows its anchor exactly
      const a = vec3.transformMat4(vec3.create(), rig.restT[ids[0]], rig.W[pr]);
      vec3.copy(s.xp[0], s.x[0]); vec3.copy(s.x[0], a);
      let parentWR = rig.WR[pr];
      for (let k = 0; k < s.n; k++) {
        quat.multiply(C, parentWR, rig.restR[ids[k]]);                    // frame the joint would have with no bend
        vec3.transformQuat(d0, [0, 1, 0], C);
        const u = s.u[k], i = k + 1, x = s.x[i], xp = s.xp[i];
        vec3.scaleAndAdd(tgt, s.x[k], d0, s.len[k]);                       // where the rest shape wants this particle
        const stiff = lerp(P.stiffRoot, P.stiffTip, Math.pow(u, 0.7)), drag = lerp(P.drag, P.dragTip, u);
        vec3.sub(v, x, xp);                                              // velocity * dt
        const air = this.wind(x, t, u, s);
        // acceleration: spring to rest shape + drag against the air + a little gravity
        w[0] = (tgt[0] - x[0]) * stiff + (air[0] - v[0] / dt) * drag;
        w[1] = (tgt[1] - x[1]) * stiff + (air[1] - v[1] / dt) * drag - P.gravity;
        w[2] = (tgt[2] - x[2]) * stiff + (air[2] - v[2] / dt) * drag;
        const dmp = Math.exp(-P.damp * dt);
        nx[0] = x[0] + v[0] * dmp + w[0] * dt * dt; nx[1] = x[1] + v[1] * dmp + w[1] * dt * dt; nx[2] = x[2] + v[2] * dmp + w[2] * dt * dt;
        // colliders (ellipsoids riding the body) and the floor
        for (const c of cm) { vec3.sub(dir, nx, c.p); vec3.transformQuat(dir, dir, c.qi); const sc = s.cs[i];
          const e = Math.hypot(dir[0] / (c.r[0] * sc), dir[1] / (c.r[1] * sc), dir[2] / (c.r[2] * sc));
          if (e < 1 && e > 1e-5) { vec3.scale(dir, dir, 1 / e); vec3.transformQuat(dir, dir, c.q); vec3.add(nx, c.p, dir); } }
        if (nx[1] < P.ground) nx[1] = P.ground;
        // keep the segment length
        vec3.sub(dir, nx, s.x[k]); const l = vec3.length(dir) || 1e-6; vec3.scale(dir, dir, 1 / l); vec3.scaleAndAdd(nx, s.x[k], dir, s.len[k]);
        vec3.copy(xp, x); vec3.copy(x, nx);
        // joint world rotation = no-bend frame turned onto the simulated direction
        qFromTo(q, d0, dir); quat.multiply(s.wr[k], q, C); quat.normalize(s.wr[k], s.wr[k]); parentWR = s.wr[k];
      }
    }
    // neighbours keep their order round the body: push apart when closer than a share of their rest spacing
    for (const pr of this.pairs) { const A = this.S[pr.a], B = this.S[pr.b];
      for (let k = 2; k <= Math.min(A.n, B.n); k++) { const min = Math.min(0.5, pr.d[k] * 0.55); vec3.sub(dir, B.x[k], A.x[k]); const l = vec3.length(dir);
        if (l < min && l > 1e-5) { const push = (min - l) * 0.5 * 0.12; vec3.scale(dir, dir, push / l); vec3.sub(A.x[k], A.x[k], dir); vec3.add(B.x[k], B.x[k], dir); } } }
  }
  /** write the strands' joint rotations into the rig (local) */
  writePose() {
    const rig = this.rig, inv = quat.create();
    for (const s of this.S) { let parentWR = rig.WR[s.rootParent];
      for (let k = 0; k < s.n - 1; k++) { quat.invert(inv, parentWR); quat.multiply(rig.R[s.ids[k]], inv, s.wr[k]); quat.normalize(rig.R[s.ids[k]], rig.R[s.ids[k]]); parentWR = s.wr[k]; }
      // the last joint has only a free tip particle to aim at, which buzzes: let it carry on its parent's curl instead (whip follow-through)
      const ip = s.ids[s.n - 2], il = s.ids[s.n - 1], d = quat.create(); quat.invert(d, rig.restR[ip]); quat.multiply(d, d, rig.R[ip]); quat.slerp(d, quat.create(), d, 0.8);
      quat.multiply(rig.R[il], rig.restR[il], d); quat.normalize(rig.R[il], rig.R[il]); }
  }
}
