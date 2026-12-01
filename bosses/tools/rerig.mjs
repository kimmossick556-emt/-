// rerig.mjs — skeleton re-division for skinned glTF (gltf-transform based).
// Every operation is a drop-in refinement: original bones keep their names, rest transforms and behaviour,
// and new bones rest at identity relative to the chain they refine, so old poses/clips still play 1:1.
//   const R = await Rerig.load('in.glb'); R.splitBone('Spine', { n: 2, names: ['SpineA'] }); await R.save('out.glb');
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';
import { mat4, vec3, quat } from 'gl-matrix';

const smooth = (x) => { x = Math.min(1, Math.max(0, x)); return x * x * (3 - 2 * x); };

export class Rerig {
  static async load(file) {
    await MeshoptDecoder.ready; await MeshoptEncoder.ready;
    const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
    const doc = await io.read(file);
    return new Rerig(io, doc);
  }
  constructor(io, doc) {
    this.io = io; this.doc = doc;
    const skins = doc.getRoot().listSkins();
    if (skins.length !== 1) throw new Error('expected exactly one skin, got ' + skins.length);
    this.skin = skins[0];
    this.joints = this.skin.listJoints();                       // Node[]
    const ibmAcc = this.skin.getInverseBindMatrices();
    this.ibm = this.joints.map((_, i) => ibmAcc ? ibmAcc.getElement(i, []) : mat4.create());
    this.byName = new Map(this.joints.map((j, i) => [j.getName(), i]));
    // unpack every skinned primitive: per-vertex Map(jointIndex -> weight) and rest position in skeleton space
    this.prims = [];
    const seen = new Set();
    for (const node of doc.getRoot().listNodes()) {
      const mesh = node.getMesh(); if (!mesh || !node.getSkin()) continue;
      for (const prim of mesh.listPrimitives()) {
        if (seen.has(prim)) continue; seen.add(prim);
        const P = prim.getAttribute('POSITION'), J = prim.getAttribute('JOINTS_0'), Wt = prim.getAttribute('WEIGHTS_0');
        if (!J || !Wt) continue;
        if (prim.getAttribute('JOINTS_1')) throw new Error('JOINTS_1 present: >4 influences not handled');
        const n = P.getCount(), w = new Array(n), rest = new Float32Array(n * 3);
        const pj = [], pw = [], pp = [], tmp = vec3.create(), M = mat4.create();
        for (let i = 0; i < n; i++) {
          J.getElement(i, pj); Wt.getElement(i, pw); P.getElement(i, pp);
          const m = new Map(); let best = -1, bw = 0, sum = 0;
          for (let k = 0; k < 4; k++) if (pw[k] > 0) { m.set(pj[k], (m.get(pj[k]) || 0) + pw[k]); sum += pw[k]; if (pw[k] > bw) { bw = pw[k]; best = pj[k]; } }
          if (best < 0) { best = pj[0]; m.set(best, 1); sum = 1; }
          for (const [k, v] of m) m.set(k, v / sum);
          w[i] = m;
          mat4.multiply(M, this.world(best), this.ibm[best]);    // bind-shape * joint rest: same for every joint at rest
          vec3.transformMat4(tmp, pp, M); rest.set(tmp, i * 3);
        }
        this.prims.push({ prim, mesh: mesh.getName(), node: node.getName(), n, w, rest });
      }
    }
  }
  idx(name) { const i = this.byName.get(name); if (i === undefined) throw new Error('no joint ' + name); return i; }
  node(name) { return this.joints[this.idx(name)]; }
  world(i) { return this.joints[typeof i === 'string' ? this.idx(i) : i].getWorldMatrix(); }
  pos(name) { const m = this.world(name); return [m[12], m[13], m[14]]; }
  parentOf(node) { return node.getParentNode(); }
  children(name) { return this.node(name).listChildren().filter((c) => this.byName.has(c.getName())).map((c) => c.getName()); }
  // set a node's local TRS so that its world matrix becomes `W` under its current parent
  _setWorld(node, W) {
    const p = node.getParentNode(), L = mat4.create();
    if (p) { mat4.invert(L, p.getWorldMatrix()); mat4.multiply(L, L, W); } else mat4.copy(L, W);
    const t = vec3.create(), r = quat.create(), s = vec3.create();
    mat4.getTranslation(t, L); mat4.getScaling(s, L);
    const Rm = mat4.clone(L); for (let c = 0; c < 3; c++) for (let k = 0; k < 3; k++) Rm[c * 4 + k] /= s[c];
    mat4.getRotation(r, Rm); quat.normalize(r, r);
    node.setTranslation([...t]).setRotation([...r]).setScale([...s]);
  }
  // new joint named `name` whose rest world matrix is W, child of `parentName`; bound like `likeName` (same bind shape)
  addBone(name, parentName, W, likeName = parentName) {
    if (this.byName.has(name)) throw new Error('joint exists: ' + name);
    const node = this.doc.createNode(name);
    this.node(parentName).addChild(node);
    this._setWorld(node, W);
    const like = this.idx(likeName), bind = mat4.create(), inv = mat4.create();
    mat4.multiply(bind, this.world(like), this.ibm[like]);
    mat4.invert(inv, node.getWorldMatrix()); mat4.multiply(inv, inv, bind);
    this.skin.addJoint(node); this.joints.push(node); this.ibm.push(inv); this.byName.set(name, this.joints.length - 1);
    return this.joints.length - 1;
  }
  // furthest extent of the vertices bound to `name` along its local +Y (bone) axis, in world units — for leaf bones
  extentAlong(name, axis = [0, 1, 0]) {
    const b = this.idx(name), W = this.world(b), h = [W[12], W[13], W[14]];
    const a = vec3.transformMat4(vec3.create(), axis, W); vec3.sub(a, a, h); vec3.normalize(a, a);
    let mx = 0;
    for (const p of this.prims) for (let i = 0; i < p.n; i++) { const w = p.w[i].get(b); if (!w || w < 0.25) continue;
      const d = (p.rest[i * 3] - h[0]) * a[0] + (p.rest[i * 3 + 1] - h[1]) * a[1] + (p.rest[i * 3 + 2] - h[2]) * a[2]; if (d > mx) mx = d; }
    return { len: mx, dir: [...a], tail: [h[0] + a[0] * mx, h[1] + a[1] * mx, h[2] + a[2] * mx] };
  }
  /** Split bone `name` into n serial segments. Segment 0 keeps the name; the others are new joints (opts.names, n-1 of them)
   *  resting at identity relative to their parent segment, so the chain is rigid-equivalent to the old bone until posed.
   *  opts.tail: child joint name whose head ends the bone | [x,y,z] world | undefined = the only/first joint child | 'auto' (vertex extent)
   *  opts.blend: 0..1 width of the weight cross-fade at each new joint as a fraction of a segment (1 = fully smooth, cloth-like)
   *  opts.cuts: explicit split params in (0,1) instead of even spacing
   *  opts.reparent: { childName: segmentIndex } overrides; by default children move to the segment that contains their head */
  splitBone(name, opts = {}) {
    const b = this.idx(name), node = this.joints[b], W0 = mat4.clone(this.world(b));
    const h = [W0[12], W0[13], W0[14]];
    let tail = opts.tail;
    if (tail === 'auto') tail = this.extentAlong(name).tail;
    else if (typeof tail === 'string') tail = this.pos(tail);
    else if (!tail) { const ch = this.children(name); if (!ch.length) throw new Error(name + ': leaf bone needs opts.tail'); tail = this.pos(ch[0]); }
    const ax = vec3.sub(vec3.create(), tail, h), len = vec3.length(ax); vec3.scale(ax, ax, 1 / len);
    const n = opts.n || (opts.cuts ? opts.cuts.length + 1 : 2), cuts = opts.cuts || Array.from({ length: n - 1 }, (_, k) => (k + 1) / n);
    const names = opts.names || cuts.map((_, k) => `${name}_s${k + 1}`);
    if (names.length !== cuts.length) throw new Error(name + ': need ' + cuts.length + ' names');
    const blend = opts.blend === undefined ? 1 : opts.blend;
    const kids = node.listChildren().filter((c) => this.byName.has(c.getName()));
    const kidW = kids.map((c) => mat4.clone(c.getWorldMatrix()));
    // create the chain
    const segs = [b]; let parentName = name;
    cuts.forEach((u, k) => {
      const W = mat4.clone(W0); W[12] = h[0] + ax[0] * len * u; W[13] = h[1] + ax[1] * len * u; W[14] = h[2] + ax[2] * len * u;
      segs.push(this.addBone(names[k], parentName, W, name)); parentName = names[k];
    });
    // move children to the segment containing their head (keeps their world rest transform)
    const bounds = [0, ...cuts, 1];
    kids.forEach((c, i) => {
      const p = [kidW[i][12], kidW[i][13], kidW[i][14]];
      const u = ((p[0] - h[0]) * ax[0] + (p[1] - h[1]) * ax[1] + (p[2] - h[2]) * ax[2]) / len;
      let s = 0; while (s < cuts.length && u >= cuts[s] - 1e-4) s++;
      if (opts.reparent && c.getName() in opts.reparent) s = opts.reparent[c.getName()];
      if (s > 0) { this.joints[segs[s]].addChild(c); this._setWorld(c, kidW[i]); }
    });
    // redistribute the bone's weight along its axis
    let moved = 0;
    for (const p of this.prims) for (let i = 0; i < p.n; i++) {
      const m = p.w[i], w = m.get(b); if (!w) continue;
      const u = ((p.rest[i * 3] - h[0]) * ax[0] + (p.rest[i * 3 + 1] - h[1]) * ax[1] + (p.rest[i * 3 + 2] - h[2]) * ax[2]) / len;
      // S_k(u): 0 -> 1 across the cut k, centred on it; half-width = blend * half the shorter neighbouring segment
      let prev = 1; m.delete(b);
      for (let s = 0; s <= cuts.length; s++) {
        let next = 0;
        if (s < cuts.length) { const hw = Math.max(1e-5, 0.5 * blend * Math.min(cuts[s] - bounds[s], bounds[s + 2] - cuts[s])); next = smooth((u - cuts[s]) / (2 * hw) + 0.5); }
        const ws = w * (prev - next); if (ws > 1e-5) m.set(segs[s], (m.get(segs[s]) || 0) + ws);
        prev = next;
      }
      moved++;
    }
    return { segs: [name, ...names], len, verts: moved };
  }
  /** Insert a new chain half-way (opts.s) between two parallel chains A and B (same length, level by level).
   *  The existing A/B weight ratio of each vertex is its lateral coordinate, re-split over A | new | B with hat functions. */
  insertChain(A, B, names, opts = {}) {
    if (A.length !== B.length || A.length !== names.length) throw new Error('insertChain: length mismatch');
    const sMid = opts.s === undefined ? 0.5 : opts.s;
    const out = [];
    for (let k = 0; k < A.length; k++) {
      const WA = this.world(A[k]), WB = this.world(B[k]), W = mat4.create();
      const qa = mat4.getRotation(quat.create(), WA), qb = mat4.getRotation(quat.create(), WB), q = quat.slerp(quat.create(), qa, qb, sMid);
      const t = [WA[12] + (WB[12] - WA[12]) * sMid, WA[13] + (WB[13] - WA[13]) * sMid, WA[14] + (WB[14] - WA[14]) * sMid];
      if (opts.offset) { t[0] += opts.offset[0]; t[1] += opts.offset[1]; t[2] += opts.offset[2]; }
      mat4.fromRotationTranslation(W, quat.normalize(q, q), t);
      const parent = k === 0 ? (opts.parent || this.joints[this.idx(A[0])].getParentNode().getName()) : names[k - 1];
      out.push(this.addBone(names[k], parent, W, A[k]));
    }
    let moved = 0;
    for (const p of this.prims) for (let i = 0; i < p.n; i++) {
      const m = p.w[i];
      for (let k = 0; k < A.length; k++) {
        const a = this.idx(A[k]), b = this.idx(B[k]), wa = m.get(a) || 0, wb = m.get(b) || 0;
        if (wa <= 0 || wb <= 0) continue;
        const tot = wa + wb, s = wb / tot;
        const na = s < sMid ? 1 - s / sMid : 0, nb = s > sMid ? (s - sMid) / (1 - sMid) : 0, nx = 1 - na - nb;
        if (na > 1e-5) m.set(a, tot * na); else m.delete(a);
        if (nb > 1e-5) m.set(b, tot * nb); else m.delete(b);
        if (nx > 1e-5) m.set(out[k], (m.get(out[k]) || 0) + tot * nx);
        moved++;
      }
    }
    return { chain: names, verts: moved };
  }
  stats() {
    const cnt = new Array(this.joints.length).fill(0), dom = new Array(this.joints.length).fill(0); let over = 0, verts = 0;
    for (const p of this.prims) for (let i = 0; i < p.n; i++) { verts++; if (p.w[i].size > 4) over++; let bj = -1, bw = 0; for (const [j, w] of p.w[i]) { cnt[j]++; if (w > bw) { bw = w; bj = j; } } dom[bj]++; }
    return { verts, over4: over, joints: this.joints.map((j, i) => ({ name: j.getName(), influenced: cnt[i], dominant: dom[i] })) };
  }
  /** Maximum rest-pose error after pruning to 4 influences is zero by construction (rest = bind shape); this checks
   *  the invariants instead: weights sum to 1, <= 4 influences, every index valid. */
  _pack() {
    let pruned = 0;
    for (const p of this.prims) {
      const J = new Uint16Array(p.n * 4), Wq = new Uint8Array(p.n * 4);
      for (let i = 0; i < p.n; i++) {
        let e = [...p.w[i]].sort((a, b) => b[1] - a[1]); if (e.length > 4) { e = e.slice(0, 4); pruned++; }
        const sum = e.reduce((s, x) => s + x[1], 0);
        // quantise to 8 bits with an exact 255 total (largest-remainder)
        const f = e.map((x) => (x[1] / sum) * 255), q = f.map(Math.floor); let rem = 255 - q.reduce((s, x) => s + x, 0);
        const order = f.map((x, k) => [x - q[k], k]).sort((a, b) => b[0] - a[0]);
        for (let k = 0; rem > 0; k = (k + 1) % order.length, rem--) q[order[k][1]]++;
        for (let k = 0; k < e.length; k++) if (q[k] > 0) { J[i * 4 + k] = e[k][0]; Wq[i * 4 + k] = q[k]; }
      }
      const big = this.joints.length > 255;
      const ja = this.doc.createAccessor().setType('VEC4').setArray(big ? J : new Uint8Array(J)).setBuffer(this.doc.getRoot().listBuffers()[0]);
      const wa = this.doc.createAccessor().setType('VEC4').setArray(Wq).setNormalized(true).setBuffer(this.doc.getRoot().listBuffers()[0]);
      const oj = p.prim.getAttribute('JOINTS_0'), ow = p.prim.getAttribute('WEIGHTS_0');
      p.prim.setAttribute('JOINTS_0', ja).setAttribute('WEIGHTS_0', wa);
      for (const o of [oj, ow]) if (o && o.listParents().filter((x) => x.propertyType !== 'Root').length === 0) o.dispose();
    }
    const flat = new Float32Array(this.joints.length * 16); this.ibm.forEach((m, i) => flat.set(m, i * 16));
    const old = this.skin.getInverseBindMatrices();
    this.skin.setInverseBindMatrices(this.doc.createAccessor().setType('MAT4').setArray(flat).setBuffer(this.doc.getRoot().listBuffers()[0]));
    if (old) old.dispose();
    return { pruned };
  }
  async save(file) { const r = this._pack(); await this.io.write(file, this.doc); return r; }
}
