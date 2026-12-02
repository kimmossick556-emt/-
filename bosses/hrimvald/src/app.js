import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { Pass, FullScreenQuad } from 'three/addons/postprocessing/Pass.js';
import { AfterimagePass } from 'three/addons/postprocessing/AfterimagePass.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
// ---------------------------------------------------------------- ice prison: crystals + Voronoi fracture
// Pure geometry (no rendering): builds convex crystals from planes, fractures them into Voronoi cells,
// and extracts the crack network (surface crack edges + inner fracture planes) so the cracks drawn
// before the shatter are exactly the boundaries of the pieces that fly apart.
const V3 = THREE.Vector3;

function mulberry(seed) {
  let s = seed >>> 0;
  return () => {
    s = (s + 0x6D2B79F5) >>> 0;
    let t = s;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const EPS = 1e-7;
function boxPoly(s) {
  const c = [];
  for (let i = 0; i < 8; i++) c.push(new V3(i & 1 ? s : -s, i & 2 ? s : -s, i & 4 ? s : -s));
  const F = (a, b, cc, d) => ({ v: [c[a], c[b], c[cc], c[d]].map((p) => p.clone()), tag: -9 });
  return [F(0, 2, 3, 1), F(4, 5, 7, 6), F(0, 1, 5, 4), F(2, 6, 7, 3), F(0, 4, 6, 2), F(1, 3, 7, 5)];
}

// keep the side n·x <= d ; cap gets `tag`
function clipPoly(faces, n, d, tag) {
  const out = [];
  const cut = [];
  for (const f of faces) {
    const vs = f.v, m = vs.length, res = [];
    let allOn = true;
    for (let i = 0; i < m; i++) {
      const a = vs[i], b = vs[(i + 1) % m];
      const da = n.dot(a) - d, db = n.dot(b) - d;
      if (Math.abs(da) > 1e-6) allOn = false;
      if (da <= EPS) res.push(a);
      if (Math.abs(da) <= EPS) cut.push(a);
      if ((da < -EPS && db > EPS) || (da > EPS && db < -EPS)) {
        const p = a.clone().lerp(b, da / (da - db));
        res.push(p); cut.push(p);
      }
    }
    if (allOn) continue; // coplanar face: the cap replaces it
    if (res.length >= 3) out.push({ v: res, tag: f.tag });
  }
  const pts = [];
  for (const p of cut) if (!pts.some((q) => q.distanceToSquared(p) < 1e-12)) pts.push(p);
  if (pts.length >= 3) {
    const c = new V3();
    pts.forEach((p) => c.add(p));
    c.multiplyScalar(1 / pts.length);
    const u = Math.abs(n.x) < 0.9 ? new V3(1, 0, 0) : new V3(0, 1, 0);
    u.sub(n.clone().multiplyScalar(u.dot(n))).normalize();
    const w = new V3().crossVectors(n, u);
    const tmp = new V3();
    pts.sort((a, b) => Math.atan2(tmp.subVectors(a, c).dot(w), tmp.subVectors(a, c).dot(u)) - Math.atan2(tmp.subVectors(b, c).dot(w), tmp.subVectors(b, c).dot(u)));
    out.push({ v: pts, tag });
  }
  return out;
}

function polyArea(f) {
  const a = new V3(), e1 = new V3(), e2 = new V3(), c = new V3();
  for (let i = 1; i + 1 < f.v.length; i++) {
    e1.subVectors(f.v[i], f.v[0]); e2.subVectors(f.v[i + 1], f.v[0]);
    a.add(c.crossVectors(e1, e2));
  }
  return a.length() * 0.5;
}

function polyVolumeCentroid(faces) {
  // tetra decomposition from an interior point (vertex average)
  const o = new V3(); let n = 0;
  faces.forEach((f) => f.v.forEach((p) => { o.add(p); n++; }));
  o.multiplyScalar(1 / n);
  let vol = 0; const cen = new V3(), a = new V3(), b = new V3(), c = new V3(), tc = new V3();
  for (const f of faces) for (let i = 1; i + 1 < f.v.length; i++) {
    a.subVectors(f.v[0], o); b.subVectors(f.v[i], o); c.subVectors(f.v[i + 1], o);
    const v = a.dot(new V3().crossVectors(b, c)) / 6;
    vol += v;
    tc.copy(f.v[0]).add(f.v[i]).add(f.v[i + 1]).add(o).multiplyScalar(0.25);
    cen.addScaledVector(tc, v);
  }
  if (Math.abs(vol) > 1e-12) cen.multiplyScalar(1 / vol); else cen.copy(o);
  return { vol: Math.abs(vol), cen };
}

// crystal = convex intersection of planes (outward normals)
function makeCrystal(o) {
  const rnd = o.rnd;
  const up = o.axis.clone().normalize();
  const ref = Math.abs(up.z) < 0.9 ? new V3(0, 0, 1) : new V3(1, 0, 0);
  const ex = new V3().crossVectors(up, ref).normalize();
  const ez = new V3().crossVectors(ex, up).normalize();
  const B = [], T = [];
  const k = o.sides;
  const rot = rnd() * Math.PI * 2;
  for (let i = 0; i < k; i++) {
    const a = rot + (i / k) * Math.PI * 2 + (rnd() - 0.5) * 0.35;
    const j0 = 1 + (rnd() - 0.5) * o.jitter, j1 = j0 * (1 + (rnd() - 0.5) * o.jitter * 0.6);
    const ca = Math.cos(a), sa = Math.sin(a);
    B.push(o.base.clone().addScaledVector(ex, ca * o.r0 * o.sx * j0).addScaledVector(ez, sa * o.r0 * o.sz * j0));
    T.push(o.base.clone().addScaledVector(up, o.h * (1 + (rnd() - 0.5) * 0.12)).addScaledVector(ex, ca * o.r1 * o.sx * j1).addScaledVector(ez, sa * o.r1 * o.sz * j1));
  }
  const apex = o.base.clone().addScaledVector(up, o.h + o.tip).add(o.apexOffset || new V3());
  const center = o.base.clone().addScaledVector(up, o.h * 0.5);
  const planes = [];
  const addPlane = (p0, p1, p2) => {
    const n = new V3().subVectors(p1, p0).cross(new V3().subVectors(p2, p0)).normalize();
    if (n.dot(new V3().subVectors(p0, center)) < 0) n.negate();
    planes.push({ n, d: n.dot(p0) });
  };
  for (let i = 0; i < k; i++) {
    const i2 = (i + 1) % k;
    addPlane(B[i], B[i2], T[i].clone().lerp(T[i2], 0.5));
    addPlane(T[i], T[i2], apex);
  }
  const bn = up.clone().negate();
  planes.push({ n: bn, d: bn.dot(o.base) });
  let poly = boxPoly(12);
  for (const p of planes) poly = clipPoly(poly, p.n, p.d, -1);
  return { planes, faces: poly, center, up, apex, base: o.base.clone(), h: o.h + o.tip };
}

// natural ice mass: convex hull of tangent planes on a lumpy ellipsoid; smooth analytic normals
function makeBlob(o) {
  const rnd = o.rnd, c = o.c, R = o.r;
  const N = o.planes || 96;
  const waves = [];
  for (let k = 0; k < 5; k++) waves.push([new V3(rnd() - 0.5, rnd() - 0.5, rnd() - 0.5).normalize(), 1.5 + rnd() * 2.5, rnd() * 6.28, (0.4 + rnd() * 0.6) / (k + 1)]);
  const lump = (u) => waves.reduce((s, [d, f, ph, a]) => s + Math.sin(u.dot(d) * f + ph) * a, 0);
  const planes = [];
  const golden = Math.PI * (3 - Math.sqrt(5));
  for (let i = 0; i < N; i++) {
    const y = 1 - (2 * (i + 0.5)) / N, rad = Math.sqrt(1 - y * y), th = golden * i;
    const u = new V3(Math.cos(th) * rad, y, Math.sin(th) * rad);
    const k = 1 / Math.sqrt((u.x * u.x) / (R.x * R.x) + (u.y * u.y) / (R.y * R.y) + (u.z * u.z) / (R.z * R.z));
    const p = c.clone().addScaledVector(u, k * (1 + lump(u) * (o.lump ?? 0.07)));
    const q = p.clone().sub(c);
    const n = new V3(q.x / (R.x * R.x), q.y / (R.y * R.y), q.z / (R.z * R.z)).normalize();
    planes.push({ n, d: n.dot(p) });
  }
  const bn = new V3(0, -1, 0);
  planes.push({ n: bn, d: -(o.floor ?? -0.3) });
  let poly = boxPoly(20);
  for (const p of planes) poly = clipPoly(poly, p.n, p.d, -1);
  const normalAt = (p) => { const q = p.clone().sub(c); return new V3(q.x / (R.x * R.x), q.y / (R.y * R.y), q.z / (R.z * R.z)).normalize(); };
  const box = new THREE.Box3(); poly.forEach((f) => f.v.forEach((v) => box.expandByPoint(v)));
  return { planes, faces: poly, center: c.clone(), normalAt, h: box.max.y - box.min.y, blob: true };
}

function insideCrystal(cr, p, margin = 0) {
  return cr.planes.every((pl) => pl.n.dot(p) - pl.d <= -margin);
}

// fracture a crystal into Voronoi cells
function fractureCrystal(cr, seeds) {
  const cells = [];
  for (let i = 0; i < seeds.length; i++) {
    let poly = cr.faces.map((f) => ({ v: f.v.map((p) => p.clone()), tag: -1 }));
    const si = seeds[i];
    for (let j = 0; j < seeds.length && poly.length; j++) {
      if (j === i) continue;
      const sj = seeds[j];
      const n = new V3().subVectors(sj, si);
      const len = n.length(); n.multiplyScalar(1 / len);
      const mid = new V3().addVectors(si, sj).multiplyScalar(0.5);
      poly = clipPoly(poly, n, n.dot(mid), j);
    }
    poly = poly.filter((f) => polyArea(f) > 1e-7);
    if (poly.length < 4) continue;
    const { vol, cen } = polyVolumeCentroid(poly);
    if (vol < 2e-5) continue;
    cells.push({ seed: i, faces: poly, vol, cen });
  }
  return cells;
}

// distance-ordered activation time from the crack events (seconds)
function crackTime(p, events, fallback) {
  let t = fallback;
  for (const e of events) {
    const d = p.distanceTo(e.o);
    if (d > e.r) continue;
    t = Math.min(t, e.t + d / e.v);
  }
  return t;
}

const ICE = { mulberry, makeCrystal, makeBlob, insideCrystal, fractureCrystal, crackTime, clipPoly, polyVolumeCentroid };

// ---------------------------------------------------------------- prison layout + geometry
// One tall seven-sided crystal around the kneeling sovereign, a ring of leaning satellite crystals,
// all fractured up front. Returns the shard geometries plus the crack ribbons / inner fracture sheets.
function buildPrison(SEQ) {
  const { mulberry, makeCrystal, insideCrystal, fractureCrystal, crackTime } = ICE;
  const rnd = mulberry(91120);
  const { makeBlob } = ICE;
  const crystals = [];
  // one glacier-like mass: a big rounded body, a cap around the axe head, side lumps and a frozen skirt on the floor
  const BLOBS = [
    { c: [0, 1.12, -0.02], r: [1.58, 1.78, 1.78], lump: 0.1, planes: 110 },
    { c: [0.02, 3.0, 0.55], r: [0.82, 1.4, 0.92], lump: 0.12, planes: 70 },
    { c: [1.2, 0.55, 0.55], r: [0.88, 0.78, 0.92], lump: 0.09, planes: 64 },
    { c: [-1.22, 0.72, -0.35], r: [0.84, 0.98, 0.98], lump: 0.09, planes: 64 },
    { c: [0.3, 0.38, 1.48], r: [1.0, 0.58, 0.68], lump: 0.08, planes: 64 },
    { c: [-0.55, 2.2, -0.78], r: [0.78, 0.86, 0.72], lump: 0.1, planes: 56 },
    { c: [0.8, 2.02, -0.5], r: [0.62, 0.72, 0.62], lump: 0.1, planes: 56 },
    { c: [0.0, -0.42, 0.1], r: [2.75, 0.62, 2.85], lump: 0.05, planes: 72 },
  ];
  for (const b of BLOBS) crystals.push(makeBlob({ rnd, c: new V3(...b.c), r: new V3(...b.r), lump: b.lump, planes: b.planes, floor: -0.3 }));
  // icicles hang from the overhangs of the big body and the cap
  const hangs = [[-0.9, 0.35], [-0.45, 1.1], [0.2, 1.75], [0.85, 2.4], [1.6, 3.1], [2.3, 3.9], [3.0, 4.6], [3.7, 5.4], [4.4, 5.9], [5.1, 0.35]];
  hangs.forEach(([a, k], i) => {
    const host = i % 4 === 3 ? 1 : 0;
    const hb = BLOBS[host];
    const u = new V3(Math.cos(a + k * 0.2), host === 1 ? -0.55 : -0.22 - (i % 3) * 0.06, Math.sin(a + k * 0.2) * 1.05).normalize();
    const R = new V3(...hb.r), C = new V3(...hb.c);
    const kk = 1 / Math.sqrt((u.x * u.x) / (R.x * R.x) + (u.y * u.y) / (R.y * R.y) + (u.z * u.z) / (R.z * R.z));
    const at = C.clone().addScaledVector(u, kk * 0.97);
    if (at.y < 0.45) return;
    const r0 = 0.06 + rnd() * 0.08;
    const axis = new V3(u.x * 0.12, -1, u.z * 0.12).normalize();
    crystals.push(makeCrystal({ rnd, base: at, axis, sides: 6, r0, r1: r0 * 0.7, sx: 1, sz: 1, h: 0.08, tip: 0.35 + rnd() * Math.min(0.75, at.y * 0.45), jitter: 0.2, apexOffset: new V3() }));
  });

  // seeds
  const cells = [];
  crystals.forEach((cr, ci) => {
    const seeds = [];
    const box = new THREE.Box3();
    cr.faces.forEach((f) => f.v.forEach((p) => box.expandByPoint(p)));
    const isMain = ci === 0;
    const vol = (box.max.x - box.min.x) * (box.max.y - box.min.y) * (box.max.z - box.min.z);
    const want = isMain ? 74 : cr.blob ? Math.max(3, Math.min(20, Math.round(vol * 2.4))) : 1 + (cr.h > 0.6 ? 1 : 0);
    let guard = 0;
    while (seeds.length < want && guard++ < 20000) {
      const p = new V3(box.min.x + rnd() * (box.max.x - box.min.x), box.min.y + rnd() * (box.max.y - box.min.y), box.min.z + rnd() * (box.max.z - box.min.z));
      if (!insideCrystal(cr, p)) continue;
      if (p.y < (cr.blob && ci === BLOBS.length - 1 ? -0.25 : -0.05)) continue;
      if (isMain) {
        // more, smaller pieces where the camera looks (front, chest height); bigger slabs at the back and top
        const front = THREE.MathUtils.smoothstep(p.z, -0.6, 0.9);
        const mid = Math.exp(-Math.pow((p.y - 1.5) / 1.3, 2));
        const keep = 0.35 + 0.65 * Math.max(front * mid, 0.25);
        if (rnd() > keep) continue;
        if (seeds.some((s) => s.distanceTo(p) < 0.22)) continue;
      } else if (seeds.some((s) => s.distanceTo(p) < 0.18)) continue;
      seeds.push(p);
    }
    const cc = fractureCrystal(cr, seeds);
    cc.forEach((c) => { c.crystal = ci; c.seeds = seeds; c.pos = seeds[c.seed]; });
    cells.push(...cc);
  });

  // ---- shard geometry
  const shards = cells.map((c, idx) => {
    const P = [], N = [], R = [], A = [];
    const outer = c.faces.filter((f) => f.tag === -1), inner = c.faces.filter((f) => f.tag !== -1);
    const hull = [];
    const cr = crystals[c.crystal];
    const pushFace = (f) => {
      const n = new V3().subVectors(f.v[1], f.v[0]).cross(new V3().subVectors(f.v[2], f.v[0])).normalize();
      const smoothN = f.tag === -1 && cr.normalAt;
      for (let i = 1; i + 1 < f.v.length; i++) {
        for (const p of [f.v[0], f.v[i], f.v[i + 1]]) {
          const nn = smoothN ? cr.normalAt(p).lerp(n, 0.32).normalize() : n;
          P.push(p.x - c.cen.x, p.y - c.cen.y, p.z - c.cen.z); N.push(nn.x, nn.y, nn.z); R.push(p.x, p.y, p.z);
          A.push(crackTime(p, SEQ.cracks, SEQ.shatter - 0.12));
        }
      }
      f.v.forEach((p) => { if (!hull.some((q) => q.distanceToSquared(p) < 1e-8)) hull.push(p.clone().sub(c.cen)); });
    };
    outer.forEach(pushFace);
    const outerCount = P.length / 3;
    inner.forEach(pushFace);
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3));
    g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3));
    g.setAttribute('aRest', new THREE.Float32BufferAttribute(R, 3));
    g.setAttribute('aAct', new THREE.Float32BufferAttribute(A, 1));
    g.addGroup(0, outerCount, 0);
    g.addGroup(outerCount, P.length / 3 - outerCount, 1);
    g.computeBoundingSphere();
    let rad = 0; hull.forEach((p) => { rad = Math.max(rad, p.length()); });
    return { idx, geo: g, cen: c.cen.clone(), vol: c.vol, crystal: c.crystal, hull, rad, surface: outer.length > 0 };
  });

  // ---- crack ribbons on the surface (edges of outer faces that lie on a Voronoi bisector)
  const RB = { base: [], side: [], act: [], v: [], w: [], idx: [] };
  let vcount = 0;
  const addSeg = (p0, p1, n, hw, a0, a1, w) => {
    const dir = new V3().subVectors(p1, p0);
    if (dir.lengthSq() < 1e-10) return;
    const s = new V3().crossVectors(n, dir).normalize().multiplyScalar(hw);
    const lift = n.clone().multiplyScalar(0.0035);
    for (const [p, a] of [[p0, a0], [p1, a1]]) {
      for (const sv of [-1, 1]) {
        RB.base.push(p.x + lift.x, p.y + lift.y, p.z + lift.z);
        RB.side.push(s.x, s.y, s.z); RB.act.push(a); RB.v.push(sv); RB.w.push(w);
      }
    }
    const b = vcount;
    RB.idx.push(b, b + 1, b + 3, b, b + 3, b + 2);
    vcount += 4;
  };
  const seenEdge = new Set();
  const key = (p) => `${p.x.toFixed(4)},${p.y.toFixed(4)},${p.z.toFixed(4)}`;
  let crackLen = 0;
  for (const c of cells) {
    const si = c.seeds[c.seed];
    const nbrs = [...new Set(c.faces.filter((f) => f.tag >= 0).map((f) => f.tag))];
    for (const f of c.faces) {
      if (f.tag !== -1) continue;
      const n = new V3().subVectors(f.v[1], f.v[0]).cross(new V3().subVectors(f.v[2], f.v[0])).normalize();
      for (let i = 0; i < f.v.length; i++) {
        const a = f.v[i], b = f.v[(i + 1) % f.v.length];
        const m = new V3().addVectors(a, b).multiplyScalar(0.5);
        const onCrack = nbrs.some((j) => {
          const sj = c.seeds[j];
          const nn = new V3().subVectors(sj, si).normalize();
          return Math.abs(nn.dot(m) - nn.dot(new V3().addVectors(si, sj).multiplyScalar(0.5))) < 2e-5;
        });
        if (!onCrack) continue;
        const k1 = key(a) + '|' + key(b), k2 = key(b) + '|' + key(a);
        if (seenEdge.has(k1) || seenEdge.has(k2)) continue;
        seenEdge.add(k1);
        const len = a.distanceTo(b);
        crackLen += len;
        const segs = Math.max(2, Math.ceil(len / 0.035));
        const perp = new V3().crossVectors(n, new V3().subVectors(b, a)).normalize();
        const amp = Math.min(0.016, len * 0.07);
        const ph1 = rnd() * 6.28, ph2 = rnd() * 6.28, f1 = 2 + rnd() * 3, f2 = 7 + rnd() * 6;
        const pts = [];
        for (let s = 0; s <= segs; s++) {
          const u = s / segs;
          const j = (Math.sin(u * f1 * 3.14 + ph1) * 0.65 + Math.sin(u * f2 * 3.14 + ph2) * 0.35) * Math.sin(u * Math.PI);
          pts.push(new V3().lerpVectors(a, b, u).addScaledVector(perp, amp * j));
        }
        const acts = pts.map((p) => crackTime(p, SEQ.cracks, SEQ.shatter - 0.12) + (rnd() - 0.5) * 0.01);
        const w = 0.75 + rnd() * 0.5;
        for (let s = 0; s < segs; s++) addSeg(pts[s], pts[s + 1], n, 0.0075 * w, acts[s], acts[s + 1], w);
        // hairline branches off the main crack
        const nb = rnd() < 0.75 ? 1 + Math.floor(rnd() * 2.2) : 0;
        for (let bI = 0; bI < nb; bI++) {
          const s0 = 1 + Math.floor(rnd() * (segs - 1));
          let p = pts[s0].clone(), act = acts[s0] + 0.03;
          let dir = perp.clone().multiplyScalar(rnd() < 0.5 ? -1 : 1).applyAxisAngle(n, (rnd() - 0.5) * 1.4);
          const steps = 3 + Math.floor(rnd() * 6);
          for (let st = 0; st < steps; st++) {
            const L = 0.018 + rnd() * 0.035;
            dir.applyAxisAngle(n, (rnd() - 0.5) * 1.1);
            const q = p.clone().addScaledVector(dir, L);
            const fade = 1 - st / steps;
            addSeg(p, q, n, 0.0038 * fade + 0.0012, act, act + L * 2.2, 0.6 * fade + 0.2);
            act += L * 2.2; p = q;
          }
        }
      }
    }
  }
  const ribbon = new THREE.BufferGeometry();
  ribbon.setAttribute('position', new THREE.Float32BufferAttribute(RB.base, 3));
  ribbon.setAttribute('aSide', new THREE.Float32BufferAttribute(RB.side, 3));
  ribbon.setAttribute('aAct', new THREE.Float32BufferAttribute(RB.act, 1));
  ribbon.setAttribute('aV', new THREE.Float32BufferAttribute(RB.v, 1));
  ribbon.setAttribute('aW', new THREE.Float32BufferAttribute(RB.w, 1));
  ribbon.setIndex(RB.idx);
  ribbon.computeBoundingSphere();

  // ---- inner fracture sheets (shared faces between two cells), seen through the ice as the cracks open
  const SP = [], SN = [], SA = [];
  for (const c of cells) {
    for (const f of c.faces) {
      if (f.tag < 0 || f.tag < c.seed) continue;
      const n = new V3().subVectors(f.v[1], f.v[0]).cross(new V3().subVectors(f.v[2], f.v[0])).normalize();
      for (let i = 1; i + 1 < f.v.length; i++) for (const p of [f.v[0], f.v[i], f.v[i + 1]]) {
        SP.push(p.x, p.y, p.z); SN.push(n.x, n.y, n.z);
        SA.push(crackTime(p, SEQ.cracks, SEQ.shatter - 0.12) + 0.06);
      }
    }
  }
  const sheets = new THREE.BufferGeometry();
  sheets.setAttribute('position', new THREE.Float32BufferAttribute(SP, 3));
  sheets.setAttribute('normal', new THREE.Float32BufferAttribute(SN, 3));
  sheets.setAttribute('aAct', new THREE.Float32BufferAttribute(SA, 1));
  sheets.computeBoundingSphere();

  return { crystals, shards, ribbon, sheets, stats: { masses: crystals.length, blobs: crystals.filter((c) => c.blob).length, icicles: crystals.filter((c) => !c.blob).length, cells: cells.length, ribbonVerts: vcount, crackLen: +crackLen.toFixed(1), sheetTris: SP.length / 9 } };
}

// ---------------------------------------------------------------- axe head (modelled in Blender from the reference sheet)
// The head GLB is authored in Weapon-bone units (X thickness, Y along the haft, Z toward the big blade's edge),
// so it mounts straight onto the Weapon bone.
function mountAxeHead(axeScene) {
  axeScene.traverse((o) => {
    if (!o.isMesh) return;
    o.castShadow = true; o.receiveShadow = true; o.frustumCulled = false;
    const m = o.material;
    if (/Silver/.test(m.name)) { m.envMapIntensity = 2.1; m.roughness = 0.15; }
    else if (/Violet/.test(m.name)) { m.envMapIntensity = 1.6; }
    else if (/Band/.test(m.name)) { m.envMapIntensity = 1.2; }
    else if (/Glow/.test(m.name)) { m.emissiveIntensity *= 0.9; }
    injectIgnition(m);
  });
  B.Weapon.add(axeScene);
}

// remove the old crescent and top spike from the skinned glaive: keep the haft and the trident butt
function stripOldBlade(mesh) {
  const geo = mesh.geometry, idx = geo.index, pos = geo.attributes.position;
  if (!idx) return;
  const wi = mesh.skeleton.bones.indexOf(B.Weapon);
  const M = mesh.skeleton.boneInverses[wi].clone().multiply(mesh.bindMatrix);
  const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3();
  const keep = [];
  for (let i = 0; i < idx.count; i += 3) {
    a.fromBufferAttribute(pos, idx.getX(i)).applyMatrix4(M);
    b.fromBufferAttribute(pos, idx.getX(i + 1)).applyMatrix4(M);
    c.fromBufferAttribute(pos, idx.getX(i + 2)).applyMatrix4(M);
    const y = (a.y + b.y + c.y) / 3;
    const far = Math.max(Math.abs(a.z), Math.abs(b.z), Math.abs(c.z), Math.abs(a.x), Math.abs(b.x), Math.abs(c.x));
    if (y > 0.84 && (far > 0.07 || y > 1.96)) continue;
    keep.push(idx.getX(i), idx.getX(i + 1), idx.getX(i + 2));
  }
  geo.setIndex(keep);
}

// ================================================================ Hrimvald — seal-break cinematic
const TEST = /[?&]test\b/.test(location.search) || location.hash === '#test';
const DBG = {};
const $ = (id) => document.getElementById(id);
const canvas = $('c');
const stage = $('stage');
const REDUCED = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
const clamp01 = (x) => Math.min(1, Math.max(0, x));
const smooth = (a, b, x) => { const t = clamp01((x - a) / (b - a)); return t * t * (3 - 2 * t); };
const easeOutCubic = (t) => 1 - Math.pow(1 - clamp01(t), 3);
const easeInOut = (t) => { t = clamp01(t); return t * t * t * (t * (t * 6 - 15) + 10); };
const easeOutBack = (t, s = 1.4) => { t = clamp01(t); const u = t - 1; return 1 + (s + 1) * u * u * u + s * u * u; };
const V = (x, y, z) => new THREE.Vector3(x, y, z);
// Scale: Roblox default avatar = 5 studs, 1 stud = 0.28 m. Boss = 6 avatars (30 studs), axe = 7 avatars (35 studs).
const STUD = 0.28, AVATAR = 5;
const BOSS_H = 3.30, AXE_L = 3.40;                 // model units (crown tip height, glaive length)
const S = (AVATAR * 6 * STUD) / BOSS_H;            // world metres per model unit  (~2.55)
const WS = (AVATAR * 7 * STUD) / (AXE_L * S);      // extra axe scale on top of the body (~1.13)
const KV = 1 / Math.sqrt(S);                       // velocity scale so debris falls like a giant's (real gravity)
// a point on the surface of the main ice body in direction (x, y, z) from its centre
const onIce = (x, y, z) => { const c = V(0, 1.12, -0.02), r = V(1.58, 1.78, 1.78), u = V(x, y, z).normalize();
  return c.add(u.multiplyScalar(0.98 / Math.sqrt((u.x * u.x) / (r.x * r.x) + (u.y * u.y) / (r.y * r.y) + (u.z * u.z) / (r.z * r.z)))); };

// ---------------------------------------------------------------- timeline (seconds of cinematic time)
const SEQ = {
  heart: 3.6, eyes: 7.2, gather: 9.5, burst: 9.93, shatter: 10.0, rise: 10.085, stand: 11.0, plant: 10.8, end: 14.8,
  cracks: [
    { t: 4.6, o: onIce(-0.1, 0.15, 1), r: 0.85, v: 2.6, s: 0.35, lift: 0.07 },
    { t: 5.5, o: onIce(-0.8, 0.45, 0.6), r: 1.35, v: 3.4, s: 0.45, lift: 0.12, chip: 1 },
    { t: 6.4, o: onIce(-0.45, -0.35, 1), r: 1.5, v: 3.8, s: 0.45, lift: 0.1, chip: 1 },
    { t: 7.2, o: onIce(0.05, 0.75, 0.8), r: 2.0, v: 4.5, s: 0.65, lift: 0.36 },
    { t: 8.0, o: onIce(-1, 0, -0.3), r: 2.3, v: 5.0, s: 0.55, lift: 0.1, rise: 0.08, chip: 1 },
    { t: 8.6, o: V(0.05, 3.9, 0.7), r: 2.7, v: 6.0, s: 0.7, lift: 0.1, rise: 0.1, chip: 1 },
    { t: 9.15, o: onIce(1, 0.2, 0.4), r: 3.6, v: 7.0, s: 0.8, lift: 0.15, rise: 0.12, chip: 1 },
    { t: 9.55, o: V(0.0, 1.5, 0.6), r: 9.0, v: 9.0, s: 1.0 },
  ],
};
const PHASES = [
  { t: 0, name: '서리 안개' }, { t: SEQ.heart, name: '봉인' }, { t: SEQ.cracks[0].t, name: '균열' },
  { t: SEQ.shatter, name: '해방' }, { t: SEQ.stand, name: '군림' },
];
const BURST_C = V(0, 1.45, 0.35);
// the finale: he rises out of the ice straight into this stance, axe stood at his right side in one hand (model units)
const KING = { butt: V(-0.66, 0, 0.42), axis: V(-0.13, 1, 0.07).normalize(), edge: V(-0.78, 0, 0.63), slide: 0.52, fist: V(0.8, 1.28, 0.26) };
// bullet time around the shatter: cinematic seconds advance slower than wall-clock seconds
let REAL_TAB = null;
function realSince(ds) {
  if (ds <= 0) return 0;
  if (!REAL_TAB) { REAL_TAB = new Float32Array(3001); let acc = 0; for (let i = 1; i <= 3000; i++) { acc += 0.001 / simSpeed(SEQ.shatter + (i - 0.5) * 0.001); REAL_TAB[i] = acc; } }
  if (ds >= 3) return REAL_TAB[3000] + (ds - 3);
  const f = ds * 1000, i = Math.floor(f);
  return REAL_TAB[i] + (REAL_TAB[Math.min(3000, i + 1)] - REAL_TAB[i]) * (f - i);
}
function simSpeed(t) {
  const d = t - SEQ.shatter;
  // bullet time on the ice breaking -> he comes up in a burst at more than full speed -> a long float at the top of
  // the rise (cape and shards hanging) -> back to full speed for the axe coming down
  if (d < -0.03 || d > 0.72) return 1;
  if (d < 0) return 1 - 0.86 * smooth(-0.03, 0, d);
  if (d < 0.07) return 0.14;
  if (d < 0.1) return 0.14 + 1.36 * smooth(0.07, 0.1, d);
  if (d < 0.26) return 1.5;
  if (d < 0.34) return 1.5 - 1.3 * smooth(0.26, 0.34, d);
  if (d < 0.64) return 0.2;
  return 0.2 + 0.8 * smooth(0.64, 0.72, d);
}

// ---------------------------------------------------------------- renderer
const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance', preserveDrawingBuffer: TEST });
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.0;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
const QUALITY = { pr: Math.min(window.devicePixelRatio || 1, 1.35), steps: 38 };
renderer.setPixelRatio(QUALITY.pr);

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x000000);
const camera = new THREE.PerspectiveCamera(30, 16 / 9, 0.15, 420);
const controls = new OrbitControls(camera, canvas);
controls.enableDamping = true;
controls.minDistance = 9;
controls.maxDistance = 48;
controls.maxPolarAngle = Math.PI * 0.52;
controls.enabled = false;

// shared uniforms (one object per value so every material sees the same numbers)
const U = {
  time: { value: 0 }, glow: { value: 0 }, vis: { value: 1 }, heart: { value: V(0, 1.35, 0.32) },
  shatterT: { value: SEQ.shatter }, stage: { value: 0 }, flash: { value: 0 }, frostR: { value: 0 },
  shockR: { value: 0 }, shockI: { value: 0 }, scale: { value: 600 }, pr: { value: 1 }, ignR: { value: 0 },
  ignC: { value: V(0, 1.35, 0.32) }, emBoost: { value: 1 }, tNoise: { value: null }, gs: { value: S }, kv: { value: KV },
  plantC: { value: new THREE.Vector2() }, plantR: { value: 0 }, plantI: { value: 0 }, plantF: { value: 0 },
};

// ---------------------------------------------------------------- 3D noise (tileable value + worley), shared by fog/ice/smoke
function makeNoise3D(N = 64) {
  const rnd = ICE.mulberry(1337);
  const out = new Float32Array(N * N * N);
  const fade = (t) => t * t * (3 - 2 * t);
  for (const [P, amp] of [[4, 0.42], [8, 0.26], [16, 0.14], [32, 0.07]]) {
    const L = new Float32Array(P * P * P).map(() => rnd());
    const s = P / N;
    for (let z = 0; z < N; z++) for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
      const fx = x * s, fy = y * s, fz = z * s;
      const x0 = Math.floor(fx), y0 = Math.floor(fy), z0 = Math.floor(fz);
      const tx = fade(fx - x0), ty = fade(fy - y0), tz = fade(fz - z0);
      const x1 = (x0 + 1) % P, y1 = (y0 + 1) % P, z1 = (z0 + 1) % P;
      const g = (a, b, c) => L[a + P * (b + P * c)];
      const a00 = g(x0, y0, z0) + (g(x1, y0, z0) - g(x0, y0, z0)) * tx, a10 = g(x0, y1, z0) + (g(x1, y1, z0) - g(x0, y1, z0)) * tx;
      const a01 = g(x0, y0, z1) + (g(x1, y0, z1) - g(x0, y0, z1)) * tx, a11 = g(x0, y1, z1) + (g(x1, y1, z1) - g(x0, y1, z1)) * tx;
      const b0 = a00 + (a10 - a00) * ty, b1 = a01 + (a11 - a01) * ty;
      out[x + N * (y + N * z)] += (b0 + (b1 - b0) * tz) * amp;
    }
  }
  // billowy worley layer (period 8 cells)
  const C = 8, cs = N / C, F = [];
  for (let i = 0; i < C * C * C; i++) F.push([rnd(), rnd(), rnd()]);
  for (let z = 0; z < N; z++) for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
    const px = x / cs, py = y / cs, pz = z / cs;
    const cx = Math.floor(px), cy = Math.floor(py), cz = Math.floor(pz);
    let best = 9;
    for (let k = -1; k <= 1; k++) for (let j = -1; j <= 1; j++) for (let i = -1; i <= 1; i++) {
      const gx = cx + i, gy = cy + j, gz = cz + k;
      const f = F[((gx + C) % C) + C * (((gy + C) % C) + C * ((gz + C) % C))];
      const dx = gx + f[0] - px, dy = gy + f[1] - py, dz = gz + f[2] - pz;
      best = Math.min(best, dx * dx + dy * dy + dz * dz);
    }
    out[x + N * (y + N * z)] = out[x + N * (y + N * z)] * 0.62 + (1 - Math.min(1, Math.sqrt(best))) * 0.38;
  }
  let lo = 9, hi = -9;
  out.forEach((v) => { lo = Math.min(lo, v); hi = Math.max(hi, v); });
  const data = new Uint8Array(N * N * N);
  out.forEach((v, i) => { data[i] = Math.round(((v - lo) / (hi - lo)) * 255); });
  const tex = new THREE.Data3DTexture(data, N, N, N);
  tex.format = THREE.RedFormat; tex.type = THREE.UnsignedByteType;
  tex.minFilter = tex.magFilter = THREE.LinearFilter;
  tex.wrapS = tex.wrapT = tex.wrapR = THREE.RepeatWrapping;
  tex.unpackAlignment = 1; tex.needsUpdate = true;
  return tex;
}
U.tNoise.value = makeNoise3D(64);

// ---------------------------------------------------------------- environment: cold dome with soft panels (no studio look)
function makeEnvironment() {
  const s = new THREE.Scene();
  s.add(new THREE.Mesh(new THREE.SphereGeometry(20, 48, 24), new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false,
    vertexShader: 'varying vec3 vP; void main(){ vP = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
    fragmentShader: `varying vec3 vP; void main(){ vec3 d = normalize(vP); float h = d.y;
      vec3 c = mix(vec3(0.010,0.014,0.020), vec3(0.05,0.085,0.12), smoothstep(-0.35, 0.05, h));
      c = mix(c, vec3(0.10,0.16,0.24), smoothstep(0.05, 0.9, h));
      gl_FragColor = vec4(c, 1.0); }`,
  })));
  const panel = (w, h, p, col, k) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(col).multiplyScalar(k), side: THREE.DoubleSide }));
    m.position.copy(p); m.lookAt(0, 0, 0); s.add(m);
  };
  panel(9, 3, V(-6, 9, 8), 0xd6e9ff, 2.2);
  panel(4, 9, V(9, 4, -9), 0x58c6ff, 3.0);
  panel(5, 7, V(-10, 3, -6), 0x6aa0ff, 1.4);
  panel(14, 1.2, V(0, 0.5, 14), 0x9fd8ff, 0.8);
  const pm = new THREE.PMREMGenerator(renderer);
  const env = pm.fromScene(s, 0.03).texture;
  pm.dispose();
  return env;
}
scene.environment = makeEnvironment();

// ---------------------------------------------------------------- lights
const hemi = new THREE.HemisphereLight(0x8fb8e8, 0x04070b, 0.1); scene.add(hemi);
const key = new THREE.DirectionalLight(0xdcecff, 0.2);
key.position.set(-4.5 * S, 8 * S, 6 * S); key.castShadow = true;
key.shadow.mapSize.set(2048, 2048);
Object.assign(key.shadow.camera, { left: -6 * S, right: 6 * S, top: 7 * S, bottom: -2 * S, near: 1, far: 30 * S });
key.shadow.bias = -0.0005; key.shadow.normalBias = 0.05;
scene.add(key, key.target);
const rim = new THREE.DirectionalLight(0x56cfff, 0.4); rim.position.set(4, 5, -7); scene.add(rim);
const rim2 = new THREE.DirectionalLight(0x6aa8ff, 0.2); rim2.position.set(-6, 3, -4); scene.add(rim2);
const heartLight = new THREE.PointLight(0x7cd4ff, 0, 7.5 * S, 2); heartLight.position.copy(U.heart.value); scene.add(heartLight);
const flashLight = new THREE.PointLight(0xc9f1ff, 0, 30 * S, 2); flashLight.position.set(0, 2.6 * S, 1.6 * S); scene.add(flashLight);
const fillLight = new THREE.PointLight(0x3fb8ff, 0, 10 * S, 2); fillLight.position.set(0, 0.5 * S, 2.8 * S); scene.add(fillLight);
const S2 = S * S;
// everything that belongs to the sovereign and his prison lives in model units inside this group
const giant = new THREE.Group(); giant.scale.setScalar(S); scene.add(giant); giant.updateMatrixWorld(true);

// ---------------------------------------------------------------- ground: dark sea-ice with spreading hoarfrost
const GLSL_NOISE2 = `
float h21(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float vn2(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.0-2.0*f);
  return mix(mix(h21(i), h21(i+vec2(1,0)), f.x), mix(h21(i+vec2(0,1)), h21(i+vec2(1,1)), f.x), f.y); }
float fbm2(vec2 p){ float a = 0.5, s = 0.0; for (int i = 0; i < 5; i++) { s += a * vn2(p); p = p * 2.03 + 17.1; a *= 0.5; } return s; }
vec2 voro(vec2 x){ vec2 n = floor(x), f = fract(x); float d1 = 8.0, d2 = 8.0;
  for (int j=-1;j<=1;j++) for (int i=-1;i<=1;i++){ vec2 g = vec2(i,j); vec2 o = vec2(h21(n+g), h21(n+g+19.7));
    float d = length(g + o - f); if (d < d1) { d2 = d1; d1 = d; } else if (d < d2) d2 = d; }
  return vec2(d1, d2 - d1); }`;
const groundMat = new THREE.MeshStandardMaterial({ color: 0x0a1520, roughness: 0.3, metalness: 0, envMapIntensity: 0.16 });
groundMat.onBeforeCompile = (sh) => {
  Object.assign(sh.uniforms, { uFrostR: U.frostR, uGlow: U.glow, uShockR: U.shockR, uShockI: U.shockI, uStage: U.stage, uGS: U.gs, uPlantC: U.plantC, uPlantR: U.plantR, uPlantI: U.plantI, uPlantF: U.plantF });
  sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWP;')
    .replace('#include <project_vertex>', '#include <project_vertex>\nvWP = (modelMatrix * vec4(transformed, 1.0)).xyz;');
  sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
uniform float uFrostR, uGlow, uShockR, uShockI, uStage, uGS, uPlantR, uPlantI, uPlantF; uniform vec2 uPlantC; varying vec3 vWP;
${GLSL_NOISE2}`)
    .replace('#include <color_fragment>', `#include <color_fragment>
  vec2 xz = vWP.xz; float r = length(xz);
  float n1 = fbm2(xz * 0.33), n2 = fbm2(xz * 1.9 + 4.0);
  vec2 vo = voro(xz * 0.8 + n2 * 0.7);
  float crack = 1.0 - smoothstep(0.0, 0.035, vo.y);
  vec3 base = mix(vec3(0.016, 0.028, 0.042), vec3(0.035, 0.062, 0.085), n1);
  float front = uFrostR + (n1 - 0.5) * 3.2;
  float fmask = smoothstep(front, front - 1.4, r);
  fmask = max(fmask, smoothstep(uShockR + 0.3, uShockR - 1.2, r) * step(0.01, uShockR) * 0.85);
  fmask = max(fmask, smoothstep(uPlantR * 1.15 + 0.5, uPlantR * 0.55, length(xz - uPlantC) + (n1 - 0.5) * 0.25 * uPlantR) * step(0.01, uPlantR) * uPlantF);
  vec2 vf = voro(xz * 7.0 + n1 * 3.0);
  float fp = fbm2(xz * 14.0 + n2 * 2.0);
  float feath = (0.35 + 0.65 * smoothstep(0.35, 0.8, fp)) * (0.5 + 0.5 * smoothstep(0.0, 0.12, vf.y));
  vec3 frostC = vec3(0.36, 0.45, 0.53) * (0.55 + 0.45 * feath);
  diffuseColor.rgb = mix(base, frostC, fmask * (0.35 + 0.35 * feath)) + crack * vec3(0.01, 0.02, 0.03);
  float gFrost = fmask * feath;`)
    .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
  roughnessFactor = mix(0.34 + n2 * 0.2, 0.9, gFrost);`)
    .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
  float near = exp(-r / uGS * 0.85);
  totalEmissiveRadiance += vec3(0.18, 0.5, 1.0) * uGlow * near * (0.05 + crack * 0.9 + gFrost * 0.25) * 0.5;
  float rq = (r - uShockR) / (0.32 * uGS); float ring = exp(-rq * rq) * uShockI;
  float pr2 = length(xz - uPlantC); float pq = (pr2 - uPlantR) / (0.2 * uGS);
  ring += exp(-pq * pq) * uPlantI + smoothstep(uPlantR, 0.0, pr2) * uPlantI * 0.25 * feath;
  totalEmissiveRadiance += vec3(0.45, 0.82, 1.0) * ring * (0.2 + feath * 0.5 + crack);`);
};
const ground = new THREE.Mesh(new THREE.CircleGeometry(400, 200), groundMat);
ground.rotation.x = -Math.PI / 2; ground.receiveShadow = true; scene.add(ground);

// ---------------------------------------------------------------- post: depth-aware volumetric ice fog, bloom, lens
const rtSize = new THREE.Vector2(16, 16);
const sceneRT = new THREE.WebGLRenderTarget(16, 16, { type: THREE.HalfFloatType, samples: 4, depthTexture: new THREE.DepthTexture(16, 16) });
const composer = new EffectComposer(renderer, sceneRT);
composer.addPass(new RenderPass(scene, camera));

class FogPass extends Pass {
  constructor() {
    super();
    this.material = new THREE.ShaderMaterial({
      uniforms: {
        tDiffuse: { value: null }, tDepth: { value: null }, tNoise: U.tNoise, uTime: U.time,
        uProjInv: { value: new THREE.Matrix4() }, uViewInv: { value: new THREE.Matrix4() }, uCam: { value: new THREE.Vector3() },
        uSpread: { value: 0 }, uDensity: { value: 1 }, uTop: { value: 1.6 }, uSteps: { value: 38 }, uGS: U.gs,
        uPlantC: U.plantC, uPlantR: U.plantR, uPlantI: U.plantI,
        uGlowPos: { value: BURST_C.clone() }, uGlowCol: { value: new THREE.Vector3() }, uAmb: { value: new THREE.Vector3() },
        uShock: { value: new THREE.Vector4() }, uHaze: { value: new THREE.Vector3() }, uSkyK: { value: 0.3 }, uFrame: { value: 0 },
      },
      vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }',
      fragmentShader: `precision highp sampler3D;
uniform sampler2D tDiffuse, tDepth; uniform sampler3D tNoise;
uniform mat4 uProjInv, uViewInv; uniform vec3 uCam;
uniform float uTime, uSpread, uDensity, uTop, uSteps, uSkyK, uFrame, uGS, uPlantR, uPlantI; uniform vec2 uPlantC;
uniform vec3 uGlowPos, uGlowCol, uAmb, uHaze; uniform vec4 uShock;
varying vec2 vUv;
float nz(vec3 p){ return texture(tNoise, p).r; }
float density(vec3 p, out float nOut, out float shade){
  float r = length(p.xz);
  vec3 q = p * vec3(0.085, 0.30, 0.085);
  q.xz += uTime * vec2(0.010, 0.004);
  float n = nz(q) * 0.62 + nz(q * 2.6 + vec3(0.31, -uTime * 0.012, 0.17)) * 0.28 + nz(q * 6.3 + vec3(uTime * 0.02)) * 0.10;
  nOut = n;
  float edge = uSpread - r + (n - 0.5) * 5.0 + (nz(p * vec3(0.33, 0.1, 0.33) + 7.0) - 0.5) * 5.0;
  float spread = smoothstep(0.0, 2.2, edge);
  float top = uTop * (0.35 + n * 1.25) + 0.55 * uGS * exp(-r / uGS * 0.35);
  float h = smoothstep(top, top * 0.15, p.y);
  shade = clamp(p.y / max(top, 0.05), 0.0, 1.0);
  float d = h * smoothstep(0.3, 0.72, n + 0.06);
  d += exp(-r / uGS * 0.55) * smoothstep(1.4 * uGS, 0.0, p.y) * 0.45 * n;  // cold pouring off the prison base
  float pd = length(p.xz - uPlantC);
  d *= mix(1.0, smoothstep(uPlantR * 0.55, uPlantR * 1.05, pd), clamp(uPlantI * 1.2, 0.0, 1.0));
  float clear = mix(1.0, smoothstep(uShock.z - 1.6, uShock.z + 0.4, r), step(0.001, uShock.z));
  float rq = (r - uShock.x) / (0.7 + uShock.x * 0.05); float ring = exp(-rq * rq) * uShock.y;
  return (d * clear + ring * h * 1.6) * spread * uDensity;
}
float ign(vec2 p){ return fract(52.9829189 * fract(dot(p, vec2(0.06711056, 0.00583715)))); }
vec3 sky(vec3 rd){
  float h = rd.y;
  vec3 c = mix(uHaze, uHaze * 0.35 + vec3(0.004, 0.007, 0.012), smoothstep(0.0, 0.6, h));
  float n = nz(vec3(rd.xz / max(h + 0.25, 0.08) * 0.12, uTime * 0.01));
  c += uHaze * 0.5 * smoothstep(0.45, 0.85, n) * smoothstep(0.0, 0.25, h) * (1.0 - smoothstep(0.25, 0.8, h));
  return c * uSkyK;
}
void main(){
  vec3 col = texture2D(tDiffuse, vUv).rgb;
  float depth = texture2D(tDepth, vUv).r;
  vec4 vp = uProjInv * vec4(vUv * 2.0 - 1.0, depth * 2.0 - 1.0, 1.0); vp /= vp.w;
  vec3 wp = (uViewInv * vp).xyz;
  vec3 rd = wp - uCam; float dist = length(rd); rd /= dist;
  bool isSky = depth >= 0.99999;
  if (isSky) dist = 150.0;
  float H = uTop * 1.55 + 0.6 + 0.6 * uGS;
  float t0 = 0.0, t1 = min(dist, 70.0);
  if (uCam.y > H) { if (rd.y >= -1e-4) t1 = -1.0; else t0 = (H - uCam.y) / rd.y; }
  else if (rd.y > 1e-4) t1 = min(t1, (H - uCam.y) / rd.y);
  if (rd.y < -1e-4) t1 = min(t1, -uCam.y / rd.y);
  vec3 acc = vec3(0.0); float T = 1.0;
  if (t1 > t0) {
    float len = t1 - t0;
    float j = ign(gl_FragCoord.xy + uFrame * 5.588238);
    for (int i = 0; i < 64; i++) {
      if (float(i) >= uSteps) break;
      float a0 = (float(i) + j) / uSteps, a1 = (float(i) + j + 1.0) / uSteps;
      float ta = t0 + len * a0 * a0, tb = t0 + len * a1 * a1;
      vec3 p = uCam + rd * (0.5 * (ta + tb));
      float n, sh; float d = density(p, n, sh);
      if (d > 0.0005) {
        float sig = d * (tb - ta) * 1.25;
        vec3 L = uAmb * (0.3 + 1.05 * sh * sh) * (0.75 + n * 0.5);
        vec3 g = (p - uGlowPos) / uGS; float dg = dot(g, g);
        L += uGlowCol / (1.0 + dg * 1.4);
        float a = 1.0 - exp(-sig);
        acc += T * a * L; T *= 1.0 - a;
        if (T < 0.015) break;
      }
    }
  }
  float haze = 1.0 - exp(-max(dist - 26.0, 0.0) * 0.026);
  col = mix(col, uHaze, isSky ? 0.0 : haze);
  vec3 o = col * T + acc;
  o = (o.r == o.r && o.g == o.g && o.b == o.b) ? min(o, vec3(12.0)) : vec3(0.0);
  gl_FragColor = vec4(o, 1.0);
}`,
      depthTest: false, depthWrite: false,
    });
    this.fsQuad = new FullScreenQuad(this.material);
  }
  render(r, writeBuffer, readBuffer) {
    const u = this.material.uniforms;
    camera.updateMatrixWorld();
    u.uProjInv.value.copy(camera.projectionMatrixInverse);
    u.uViewInv.value.copy(camera.matrixWorld);
    u.uCam.value.setFromMatrixPosition(camera.matrixWorld);
    this.material.uniforms.tDiffuse.value = readBuffer.texture;
    this.material.uniforms.tDepth.value = readBuffer.depthTexture;
    r.setRenderTarget(this.renderToScreen ? null : writeBuffer);
    this.fsQuad.render(r);
  }
}
const fogPass = new FogPass();
composer.addPass(fogPass);
// the sky is drawn first inside the scene (not painted by the fog pass), so mist and particles in front of it survive
const skyMesh = (() => {
  const fu = fogPass.material.uniforms;
  const m = new THREE.ShaderMaterial({
    uniforms: { tNoise: U.tNoise, uTime: fu.uTime, uHaze: fu.uHaze, uSkyK: fu.uSkyK },
    vertexShader: 'varying vec3 vD; void main(){ vD = position; vec4 c = projectionMatrix * viewMatrix * vec4(cameraPosition + position * 50.0, 1.0); c.z = c.w * 0.99999; gl_Position = c; }',
    fragmentShader: `precision highp sampler3D; uniform sampler3D tNoise; uniform float uTime, uSkyK; uniform vec3 uHaze; varying vec3 vD;
void main(){
  vec3 rd = normalize(vD); float h = rd.y;
  vec3 c = mix(uHaze, uHaze * 0.35 + vec3(0.004, 0.007, 0.012), smoothstep(0.0, 0.6, h));
  float n = texture(tNoise, vec3(rd.xz / max(h + 0.25, 0.08) * 0.12, uTime * 0.01)).r;
  c += uHaze * 0.5 * smoothstep(0.45, 0.85, n) * smoothstep(0.0, 0.25, h) * (1.0 - smoothstep(0.25, 0.8, h));
  gl_FragColor = vec4(c * uSkyK, 1.0);
}`,
    side: THREE.BackSide, depthTest: false, depthWrite: false, toneMapped: false,
  });
  const mesh = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 24), m);
  mesh.frustumCulled = false; mesh.renderOrder = -1000;
  scene.add(mesh);
  return mesh;
})();
const bloom = new UnrealBloomPass(new THREE.Vector2(512, 512), 0.6, 0.55, 0.82);
composer.addPass(bloom);
composer.addPass(new OutputPass());
const lensPass = new ShaderPass({
  uniforms: {
    tDiffuse: { value: null }, uTime: { value: 0 }, uCA: { value: 0 }, uZoom: { value: 0 }, uFlash: { value: 0 },
    uCenter: { value: new THREE.Vector2(0.5, 0.5) }, uFade: { value: 0 }, uGrain: { value: 0.035 }, uAspect: { value: 1.7 },
    uHzA: { value: new THREE.Vector2(0.5, 0.2) }, uHzB: { value: new THREE.Vector2(0.5, 0.8) }, uHzW: { value: 0.2 }, uHzK: { value: 0 }, uFrost: { value: 0 }, uCold: { value: 0 },
    uSW: { value: [new THREE.Vector4(), new THREE.Vector4(), new THREE.Vector4()] }, uSWs: { value: [new THREE.Vector2(0.03, 1), new THREE.Vector2(0.03, 1), new THREE.Vector2(0.03, 1)] },
  },
  vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }',
  fragmentShader: `uniform sampler2D tDiffuse; uniform float uTime, uCA, uZoom, uFlash, uFade, uGrain, uAspect; uniform vec2 uCenter;
uniform vec2 uHzA, uHzB; uniform float uHzW, uHzK, uFrost, uCold;
uniform vec4 uSW[3]; uniform vec2 uSWs[3];
varying vec2 vUv;
float h(vec2 p){ return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
float vn(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(h(i), h(i + vec2(1, 0)), f.x), mix(h(i + vec2(0, 1)), h(i + vec2(1, 1)), f.x), f.y); }
vec2 voro(vec2 x){ vec2 n = floor(x), f = fract(x); float d1 = 8.0, d2 = 8.0;
  for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) { vec2 g = vec2(i, j); vec2 o = vec2(h(n + g), h(n + g + 3.7)); float d = length(g + o - f); if (d < d1) { d2 = d1; d1 = d; } else if (d < d2) d2 = d; }
  return vec2(d1, d2 - d1); }
float frostPat(vec2 p){
  vec2 v = voro(p); float cells = 1.0 - smoothstep(0.0, 0.07, v.y);
  float f = vn(p * 3.0) * 0.5 + vn(p * 7.3) * 0.3 + vn(p * 16.0) * 0.2;
  float fern = smoothstep(0.5, 0.95, vn(p * vec2(11.0, 2.2) + f * 2.0)) * f * 1.4;
  return clamp(cells * 0.55 + f * 0.55 + fern * 0.6, 0.0, 1.0);
}
vec3 ca(vec2 uv){
  vec2 d = (uv - 0.5); float k = uCA * dot(d, d) * 2.0 + uCA * 0.15;
  return vec3(texture2D(tDiffuse, uv - d * k).r, texture2D(tDiffuse, uv).g, texture2D(tDiffuse, uv + d * k).b);
}
void main(){
  vec2 uv = vUv;
  // heat-haze around the boss: light bends in a rising, turbulent shimmer inside a soft capsule around his body
  float hz = 0.0; vec2 hw2 = vec2(0.0);
  if (uHzK > 0.001) {
    vec2 pa = (vUv - uHzA) * vec2(uAspect, 1.0), ba = (uHzB - uHzA) * vec2(uAspect, 1.0);
    float hh = clamp(dot(pa, ba) / max(dot(ba, ba), 1e-5), 0.0, 1.0);
    float dc = length(pa - ba * hh);
    hz = smoothstep(uHzW, uHzW * 0.3, dc) * (0.55 + 0.45 * smoothstep(0.0, 0.25, hh)) * uHzK;
    vec2 hq = vUv * vec2(uAspect, 1.0);
    vec2 w1 = vec2(vn(hq * vec2(24.0, 10.0) + vec2(0.0, -uTime * 2.3)), vn(hq * vec2(24.0, 10.0) + vec2(5.2, -uTime * 2.1))) - 0.5;
    vec2 w2 = vec2(vn(hq * vec2(58.0, 26.0) + vec2(1.3, -uTime * 4.4)), vn(hq * vec2(58.0, 26.0) + vec2(7.7, -uTime * 3.9))) - 0.5;
    hw2 = w1 * 0.7 + w2 * 0.45;
    uv += hw2 * vec2(0.017, 0.026) * hz;
  }
  // pressure rings: the image is pushed outward ahead of the front and pulled back behind it
  float swGlow = 0.0;
  for (int i = 0; i < 3; i++) {
    if (uSW[i].w < 0.002) continue;
    vec2 asp = vec2(uAspect, uSWs[i].y), d = (vUv - uSW[i].xy) * asp; float r = length(d);
    float x = (r - uSW[i].z) / uSWs[i].x, gsn = exp(-x * x);
    uv -= (d / max(r, 1e-4)) / asp * x * gsn * uSWs[i].x * 0.85 * uSW[i].w;
    swGlow += gsn * uSW[i].w * smoothstep(0.0, 0.6, x + 0.5);
  }
  vec2 dir = uv - uCenter;
  vec3 c = vec3(0.0); float ws = 0.0;
  for (int i = 0; i < 10; i++) { float f = float(i) / 9.0; float w = 1.0 - f * 0.6; c += ca(uCenter + dir * (1.0 - uZoom * f * 0.16)) * w; ws += w; }
  c /= ws;
  if (hz > 0.001) {
    vec3 cs = vec3(texture2D(tDiffuse, uv + hw2 * 0.006 * hz).r, c.g, texture2D(tDiffuse, uv - hw2 * 0.006 * hz).b);
    c = mix(c, cs, clamp(hz, 0.0, 1.0)) * (1.0 + hw2.x * 0.22 * hz);
  }
  c += vec3(0.5, 0.78, 1.0) * swGlow * 0.07;
  c = mix(c, c * vec3(0.74, 0.88, 1.12) + vec3(0.0, 0.012, 0.035), uCold);
  if (uFrost > 0.001) {
    // frost creeping in from the edges of the view: ragged front, solid rime at the rim, fern growth pointing inward
    vec2 ea = min(vUv, 1.0 - vUv) * vec2(uAspect, 1.0);
    float e = -0.13 * log(exp(-ea.x / 0.13) + exp(-ea.y / 0.13));
    vec2 q = vUv * vec2(uAspect, 1.0);
    float big = vn(q * 2.3) * 0.6 + vn(q * 5.1 + 2.3) * 0.28 + vn(q * 11.0 + 5.1) * 0.12;
    float reach = uFrost * (0.06 + 0.24 * smoothstep(0.25, 0.8, big));
    float ed = e + (vn(q * 21.0) - 0.5) * 0.03;
    float wv = smoothstep(-0.03, 0.03, ea.y - ea.x);
    float sH = q.y, sV = q.x;
    float fH = smoothstep(0.6, 0.9, vn(vec2(sH * 62.0, ea.x * 7.0 + big * 3.0))) + 0.7 * smoothstep(0.66, 0.93, max(vn(vec2((sH + ea.x * 0.7) * 105.0, ea.x * 11.0)), vn(vec2((sH - ea.x * 0.7) * 105.0, ea.x * 11.0 + 4.0))));
    float fV = smoothstep(0.6, 0.9, vn(vec2(sV * 62.0, ea.y * 7.0 + big * 3.0))) + 0.7 * smoothstep(0.66, 0.93, max(vn(vec2((sV + ea.y * 0.7) * 105.0, ea.y * 11.0)), vn(vec2((sV - ea.y * 0.7) * 105.0, ea.y * 11.0 + 4.0))));
    float fern = clamp(mix(fH, fV, wv), 0.0, 1.0);
    float core = smoothstep(reach * 0.75, reach * 0.05, ed);
    float zone = smoothstep(reach * 1.05, reach * 0.45, ed);
    float m = clamp(max(core * 0.9, zone * fern * 0.85), 0.0, 1.0);
    vec2 v = voro(q * 34.0 + big * 3.0);
    float grain = 1.0 - smoothstep(0.0, 0.04, v.y);
    vec2 off = (vec2(vn(q * 37.0), vn(q * 37.0 + 9.0)) - 0.5) * 0.026 * m;
    vec3 blur = (texture2D(tDiffuse, uv + off + vec2(0.005, 0.003)).rgb + texture2D(tDiffuse, uv + off - vec2(0.005, 0.002)).rgb + texture2D(tDiffuse, uv + off + vec2(-0.002, 0.006)).rgb + texture2D(tDiffuse, uv + off - vec2(-0.003, 0.005)).rgb) * 0.25;
    vec3 fc = blur * vec3(0.72, 0.84, 1.0) + vec3(0.58, 0.74, 0.9) * (0.14 + 0.22 * core) + vec3(0.78, 0.92, 1.0) * (fern * 0.32 * zone + grain * 0.12 * core);
    vec2 cell = floor(q * 240.0); float hs = h(cell);
    fc += vec3(0.85, 0.96, 1.0) * step(0.982, hs) * (0.5 + 0.5 * sin(uTime * 7.0 + hs * 60.0)) * 1.3;
    c = mix(c, fc, m * 0.92);
  }
  vec2 q = (vUv - 0.5) * vec2(uAspect, 1.0);
  c *= mix(1.0, smoothstep(1.25, 0.25, length(q)), 0.55);
  c += vec3(0.75, 0.9, 1.0) * uFlash;
  c += (h(vUv * 917.0 + fract(uTime * 13.7)) - 0.5) * uGrain;
  c *= uFade;
  gl_FragColor = vec4(c, 1.0);
}`,
});
composer.addPass(lensPass);

function resize() {
  const w = stage.clientWidth || 960, h = stage.clientHeight || 540;
  renderer.setPixelRatio(QUALITY.pr);
  renderer.setSize(w, h, false);
  composer.setPixelRatio(QUALITY.pr);
  composer.setSize(w, h);
  bloom.resolution.set(w * QUALITY.pr * 0.5, h * QUALITY.pr * 0.5);
  camera.aspect = w / h; camera.updateProjectionMatrix();
  rtSize.set(w * QUALITY.pr, h * QUALITY.pr);
  U.pr.value = QUALITY.pr;
  lensPass.uniforms.uAspect.value = w / h;
}
new ResizeObserver(resize).observe(stage);
resize();

// ---------------------------------------------------------------- model
const loader = new GLTFLoader();
loader.setMeshoptDecoder(MeshoptDecoder);
function base64Bytes(text) {
  const bin = atob(text.replace(/\s+/g, ''));
  const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  return bytes;
}
const POSE_DATA = JSON.parse($('hv-poses').textContent);
let model, bones = [], B = {}, BI = {}, rootBone;
const REST = { q: [], p: [] };                           // bind-pose local transforms, per bone
const PQ = {}, PP = {};
const FOOT = {}, GRIP = {};
let delays = [], noOvershoot = [];
const WEAPON_P0 = new THREE.Vector3(), WEAPON_Q0 = new THREE.Quaternion();
const eyeGroup = [];

function injectIgnition(m) {
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, { uIgnR: U.ignR, uIgnC: U.ignC, uEmBoost: U.emBoost, uGS: U.gs });
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vIgnP;')
      .replace('#include <project_vertex>', '#include <project_vertex>\nvIgnP = (modelMatrix * vec4(transformed, 1.0)).xyz;');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nuniform float uIgnR, uEmBoost, uGS; uniform vec3 uIgnC; varying vec3 vIgnP;')
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
  float igD = distance(vIgnP, uIgnC) / uGS;
  float ig = smoothstep(uIgnR, uIgnR - 0.28, igD);
  float igQ = (igD - uIgnR) / 0.07; float igEdge = exp(-igQ * igQ) * step(0.02, uIgnR) * (1.0 - step(3.5, uIgnR));
  totalEmissiveRadiance *= ig * uEmBoost + igEdge * 3.0;`);
  };
  m.customProgramCacheKey = () => 'ign';
}

function setupModel(gltf, axeGltf) {
  model = gltf.scene;
  model.traverse((o) => {
    if (o.isMesh) {
      o.castShadow = true; o.receiveShadow = true; o.frustumCulled = false;
      const ms = Array.isArray(o.material) ? o.material : [o.material];
      ms.forEach((m) => {
        m.envMapIntensity = /Armor/.test(m.name) ? 0.4 : 1.0;
        if (/Armor|Hrimfang|Ice/.test(m.name)) injectIgnition(m);
        if (/Ice/.test(m.name)) m.emissiveIntensity *= 0.15;
        if (/Hrimfang/.test(m.name)) m.emissiveIntensity *= 0.6;
      });
      if (/Shard/.test(o.name) || ms.some((m) => /Shard/.test(m.name))) o.visible = false; // crown shards stay dormant
    }
    if (o.isSkinnedMesh && !bones.length) bones = o.skeleton.bones;
  });
  giant.add(model);
  bones.forEach((b, i) => { B[b.name] = b; BI[b.name] = i; });
  rootBone = B.Root;
  REST.q = bones.map((b) => b.quaternion.clone()); REST.p = bones.map((b) => b.position.clone());
  CLOTH.init();                                             // reads the bind pose
  for (const sd of ['Left', 'Right']) { const qi = B[sd + 'Shoulder'].getWorldQuaternion(new THREE.Quaternion()).invert(); PAULDRON[sd] = { up: V(0, 1, 0).applyQuaternion(qi), fw: V(0, 0, 1).applyQuaternion(qi) }; }
  B.Weapon.scale.setScalar(WS);
  WEAPON_P0.copy(B.Weapon.position); WEAPON_Q0.copy(B.Weapon.quaternion);
  // new axe head: strip the old crescent off the glaive mesh and mount the new head on the Weapon bone
  model.traverse((o) => { if (o.isSkinnedMesh && /Hrimfang|Ice/.test((Array.isArray(o.material) ? o.material[0] : o.material).name)) stripOldBlade(o); });
  if (axeGltf) mountAxeHead(axeGltf.scene);
  // the right glove was partly skinned to the weapon bone: when the axe leaves the hand those vertices stretched after
  // it. The glove belongs to the hand only, so drop its weapon influence and renormalise the rest.
  model.traverse((o) => {
    if (!o.isSkinnedMesh) return;
    const ms = Array.isArray(o.material) ? o.material : [o.material];
    if (!ms.some((m) => /Armor/.test(m.name))) return;
    const wi = o.skeleton.bones.indexOf(B.Weapon), hi = o.skeleton.bones.indexOf(B.RightHand); if (wi < 0 || hi < 0) return;
    const si = o.geometry.attributes.skinIndex, sw = o.geometry.attributes.skinWeight;
    const J = [0, 0, 0, 0], W = [0, 0, 0, 0];
    for (let i = 0; i < si.count; i++) {
      J[0] = si.getX(i); J[1] = si.getY(i); J[2] = si.getZ(i); J[3] = si.getW(i);
      W[0] = sw.getX(i); W[1] = sw.getY(i); W[2] = sw.getZ(i); W[3] = sw.getW(i);
      let ww = 0, rest = 0; for (let k = 0; k < 4; k++) { if (J[k] === wi) ww += W[k]; else rest += W[k]; }
      if (ww <= 0.001) continue;
      if (ww > 0.999 || rest <= 0.001) { si.setXYZW(i, hi, J[1], J[2], J[3]); sw.setXYZW(i, 1, 0, 0, 0); continue; }   // glove fingers round the grip
      for (let k = 0; k < 4; k++) W[k] = J[k] === wi ? 0 : W[k] / rest;
      sw.setXYZW(i, W[0], W[1], W[2], W[3]);
    }
    sw.needsUpdate = true; si.needsUpdate = true;
  });
  // pose library -> per-bone arrays
  // (joints added by the re-division are not in the library: they rest at identity in their chain; the cape chains
  // inserted between / outside the original three take the pose of their neighbours)
  for (const k in POSE_DATA.poses) {
    const lib = POSE_DATA.poses[k];
    PQ[k] = bones.map((b, i) => { const a = lib[b.name]; return a ? new THREE.Quaternion(a[0], a[1], a[2], a[3]) : REST.q[i].clone(); });
    // A library position is the bone's offset from its ORIGINAL parent. Where the re-division put a new joint in
    // between (twist, chest, neck, cloth segments), the offset from the new parent is the rest one; using the library
    // value there would add the two and stretch the limb (arms and legs came out 1.5x too long).
    PP[k] = bones.map((b, i) => { const a = lib[b.name]; const split = b.parent && b.parent.isBone && !lib[b.parent.name];
      return a && !split ? new THREE.Vector3(a[4], a[5], a[6]) : REST.p[i].clone(); });
    for (let lv = 1; lv <= 5; lv++) {
      const q = (c) => PQ[k][BI[`Cape${c}_0${lv}`]], r = (c) => REST.q[BI[`Cape${c}_0${lv}`]];
      const d = (c) => r(c).clone().invert().multiply(q(c));                                   // pose as an offset from rest
      q('LM').copy(r('LM')).multiply(d('L').slerp(d('M'), 0.5)); q('MR').copy(r('MR')).multiply(d('M').slerp(d('R'), 0.5));
      q('LO').copy(r('LO')).multiply(d('L')); q('RO').copy(r('RO')).multiply(d('R'));
    }
  }
  // overlapping action: how late each bone follows the body
  const depthOf = (b) => { let d = 0; while (b.parent && b.parent.isBone) { d++; b = b.parent; } return d; };
  // (cloth joints take the plain pose: their follow-through comes from the simulation)
  delays = bones.map((b) => {
    const n = b.name;
    if (/^(Root|Hips)$|UpLeg|Leg|Foot|Toe|^Cape|^Tabard|Tasset/.test(n)) return 0;
    return Math.min(0.13, depthOf(b) * 0.014);
  });
  noOvershoot = bones.map((b) => /^(Root|Hips)$|UpLeg|Leg|Foot|Toe|Cape|Tabard|Tasset/.test(b.name));
  // eye glow: rest-pose world positions found from the emissive visor texels, carried by the Head bone
  giant.updateMatrixWorld(true);
  const eyeTex = glowTexture(128, [[0, 'rgba(255,255,255,1)'], [0.18, 'rgba(190,240,255,0.95)'], [0.45, 'rgba(90,190,255,0.28)'], [1, 'rgba(40,120,255,0)']]);
  const streakTex = glowTexture(128, [[0, 'rgba(230,250,255,1)'], [0.3, 'rgba(120,210,255,0.35)'], [1, 'rgba(60,150,255,0)']]);
  for (const x of [-0.045, 0.045]) {
    const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: eyeTex, color: 0xffffff, blending: THREE.AdditiveBlending, transparent: false, depthWrite: false, toneMapped: false }));
    sp.position.copy(B.Head.worldToLocal(V(x, 2.80, 0.27).multiplyScalar(S)));
    sp.scale.setScalar(0.001);
    B.Head.add(sp); eyeGroup.push(sp);
  }
  const streak = new THREE.Sprite(new THREE.SpriteMaterial({ map: streakTex, color: 0xffffff, blending: THREE.AdditiveBlending, transparent: false, depthWrite: false, toneMapped: false }));
  streak.position.copy(B.Head.worldToLocal(V(0, 2.80, 0.29).multiplyScalar(S)));
  streak.scale.set(0.001, 0.001, 1);
  B.Head.add(streak); eyeGroup.push(streak);
  // capture IK references for every key pose
  for (const k in PQ) {
    applyPose(k);
    giant.updateMatrixWorld(true);
    const lp = new THREE.Vector3(), rp = new THREE.Vector3(), lq = new THREE.Quaternion(), rq = new THREE.Quaternion();
    B.LeftFoot.getWorldPosition(lp); B.RightFoot.getWorldPosition(rp); B.LeftFoot.getWorldQuaternion(lq); B.RightFoot.getWorldQuaternion(rq);
    FOOT[k] = { lp, rp, lq, rq };
    const wq = new THREE.Quaternion(); B.Weapon.getWorldQuaternion(wq);
    const hp = new THREE.Vector3(); B.LeftHand.getWorldPosition(hp);
    const hq = new THREE.Quaternion(); B.LeftHand.getWorldQuaternion(hq);
    GRIP[k] = { p: B.Weapon.worldToLocal(hp.clone()), q: wq.clone().invert().multiply(hq) };
  }
  applyPose('SEAL');
  let tris = 0;
  model.traverse((o) => { if (o.isMesh && o.visible) tris += (o.geometry.index ? o.geometry.index.count : o.geometry.attributes.position.count) / 3; });
  if (!TEST && $('specTris')) $('specTris').textContent = Math.round(tris).toLocaleString('ko-KR') + ' tris';
  if (!TEST) {
    const st = PRISON.stats;
    document.querySelectorAll('.js-shards').forEach((el) => { el.textContent = String(st.cells); });
    document.querySelectorAll('.js-masses').forEach((el) => { el.textContent = `얼음덩어리 ${st.blobs}개 · 고드름 ${st.icicles}개`; });
  }
}
function glowTexture(size, stops) {
  const cv = document.createElement('canvas'); cv.width = cv.height = size;
  const g = cv.getContext('2d');
  const gr = g.createRadialGradient(size / 2, size / 2, 0, size / 2, size / 2, size / 2);
  stops.forEach(([o, c]) => gr.addColorStop(o, c));
  g.fillStyle = gr; g.fillRect(0, 0, size, size);
  const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; return t;
}
function applyPose(k) { bones.forEach((b, i) => { b.quaternion.copy(PQ[k][i]); b.position.copy(PP[k][i]); }); }

const GRAV = 9.8;
// ---------------------------------------------------------------- cloth: cape 7 x 10, tabard 1 x 6, tassets 2 x 2
// Position-based dynamics on the joints of the cloth chains, in world metres. The body pose gives every chain a pin
// (its first joint) and a target shape; particles carry their own inertia, fall, catch the wind, collide with body
// capsules and the floor, and the chain bones are then aimed along the particles. Deterministic: fixed 1/120 s steps.
const CLOTH = (() => {
  const SUB = 1 / 120, MAXSUB = 10;
  const groups = [], colliders = [];
  const st = { acc: 0, t: 0, frozen: 1, wind: 0, ready: false, yaw: 0, first: true };
  const _a = new THREE.Vector3(), _b = new THREE.Vector3(), _c = new THREE.Vector3(), _d = new THREE.Vector3(), _e = new THREE.Vector3();
  const _q = new THREE.Quaternion(), _q1 = new THREE.Quaternion(), _q2 = new THREE.Quaternion(), _m = new THREE.Matrix4(), _s = new THREE.Vector3();
  const windDir = new THREE.Vector3(0, 0, -1), windSide = new THREE.Vector3(1, 0, 0);
  const basisQ = (lat, dir, out) => {                      // orthonormal frame from (lateral, along) -> quaternion
    _d.copy(lat).addScaledVector(dir, -lat.dot(dir));
    if (_d.lengthSq() < 1e-10) _d.set(1, 0, 0).addScaledVector(dir, -dir.x);
    _d.normalize(); _e.crossVectors(_d, dir);
    _m.makeBasis(_d, dir, _e); return out.setFromRotationMatrix(_m);
  };
  function makeChain(names, leafK) {
    const bs = names.map((n) => { if (!B[n]) throw new Error('cloth: missing bone ' + n); return B[n]; }), n = bs.length, N = n + 1;
    const c = { bs, n, parent: bs[0].parent, P: new Float32Array(N * 3), O: new Float32Array(N * 3), T: new Float32Array(N * 3), U0: new Float32Array(N * 3), A: new Float32Array(N * 3),
      pin: new THREE.Vector3(), pinPrev: new THREE.Vector3(), L: new Float32Array(n), q0rel: [], pq0: new THREE.Quaternion(), leafLocal: new THREE.Vector3(), latLocal: new THREE.Vector3(), R0: new Float32Array(N * 3) };
    const p = bs.map((b) => b.getWorldPosition(new THREE.Vector3()));
    const qLast = bs[n - 1].getWorldQuaternion(new THREE.Quaternion());
    const lastLen = (n > 1 ? p[n - 1].distanceTo(p[n - 2]) : 0.4 * S) * leafK;
    p.push(p[n - 1].clone().addScaledVector(_a.set(0, 1, 0).applyQuaternion(qLast), lastLen));
    c.leafLocal.copy(p[n]).sub(p[n - 1]).applyQuaternion(qLast.clone().invert()).multiplyScalar(1 / S);
    for (let k = 0; k < N; k++) { c.R0[k * 3] = p[k].x; c.R0[k * 3 + 1] = p[k].y; c.R0[k * 3 + 2] = p[k].z; }
    for (let k = 0; k < n; k++) c.L[k] = p[k + 1].distanceTo(p[k]);
    c.parent.getWorldQuaternion(c.pq0);
    c.P.set(c.R0); c.O.set(c.R0); c.T.set(c.R0); c.A.set(c.R0);
    return c;
  }
  // rest frames (need the neighbours, so done per group once all chains exist)
  function restFrames(g) {
    const C = g.ch, nc = C.length;
    C.forEach((c, ci) => {
      for (let k = 0; k < c.n; k++) {
        _a.set(c.R0[(k + 1) * 3] - c.R0[k * 3], c.R0[(k + 1) * 3 + 1] - c.R0[k * 3 + 1], c.R0[(k + 1) * 3 + 2] - c.R0[k * 3 + 2]).normalize();
        latOf(g, ci, k, 'R0', _b);
        basisQ(_b, _a, _q);
        c.q0rel.push(_q.clone().invert().multiply(c.bs[k].getWorldQuaternion(new THREE.Quaternion())));
      }
    });
    g.D = [];
    for (let ci = 0; ci < nc - 1; ci++) { const a = C[ci], b = C[ci + 1], d = new Float32Array(a.n + 1); for (let k = 0; k <= a.n; k++) d[k] = Math.hypot(a.R0[k * 3] - b.R0[k * 3], a.R0[k * 3 + 1] - b.R0[k * 3 + 1], a.R0[k * 3 + 2] - b.R0[k * 3 + 2]); g.D.push(d); }
  }
  // lateral direction at segment k of chain ci: across the neighbouring chains, or the pin parent's own side axis
  function latOf(g, ci, k, arr, out) {
    const C = g.ch;
    if (C.length > 1 && g.o.grid) {
      const a = C[Math.max(0, ci - 1)][arr], b = C[Math.min(C.length - 1, ci + 1)][arr], i = k * 3;
      return out.set(b[i] + b[i + 3] - a[i] - a[i + 3], b[i + 1] + b[i + 4] - a[i + 1] - a[i + 4], b[i + 2] + b[i + 5] - a[i + 2] - a[i + 5]);
    }
    const c = C[ci];
    if (arr === 'R0') return out.set(1, 0, 0);
    return out.set(1, 0, 0).applyQuaternion(_q1.copy(c.pq0).invert()).applyQuaternion(c.parent.getWorldQuaternion(_q2));
  }
  function addGroup(name, chainNames, o) {
    const g = { name, ch: chainNames.map((ns) => makeChain(ns, o.leafK ?? 1)), o, rate: null, up: null, col: [] };
    restFrames(g);
    const n = g.ch[0].n;
    g.rate = new Float32Array(n + 1); g.up = new Float32Array(n + 1);
    for (let k = 0; k <= n; k++) { g.rate[k] = k === 0 ? 1e9 : o.a0 * Math.pow(1 - (k - 1) / n, o.apow) + (o.amin || 0); g.up[k] = o.upright ? smooth(o.upright[0], o.upright[1], k) : 0; }
    groups.push(g); return g;
  }
  function addCollider(a, b, r, groupsOn, oa = null, ob = null) {
    colliders.push({ a: B[a], b: b ? B[b] : null, r0: r * S, r: {}, on: groupsOn, oa: oa ? oa.clone().multiplyScalar(1) : null, ob, pa: new THREE.Vector3(), pb: new THREE.Vector3(), qa: new THREE.Vector3(), qb: new THREE.Vector3(), fresh: true });
  }
  function colliderPoints(c, pa, pb) {
    pa.setFromMatrixPosition(c.a.matrixWorld); if (c.oa) pa.add(_a.copy(c.oa).transformDirection(c.a.matrixWorld).multiplyScalar(c.oa.length() * S));
    if (c.b) { pb.setFromMatrixPosition(c.b.matrixWorld); if (c.ob) pb.add(_a.copy(c.ob).transformDirection(c.b.matrixWorld).multiplyScalar(c.ob.length() * S)); } else pb.copy(pa);
  }
  function distToSeg(px, py, pz, a, b) {
    const abx = b.x - a.x, aby = b.y - a.y, abz = b.z - a.z, l2 = abx * abx + aby * aby + abz * abz;
    let t = l2 > 1e-10 ? ((px - a.x) * abx + (py - a.y) * aby + (pz - a.z) * abz) / l2 : 0; t = t < 0 ? 0 : t > 1 ? 1 : t;
    _c.set(a.x + abx * t, a.y + aby * t, a.z + abz * t);
    return Math.hypot(px - _c.x, py - _c.y, pz - _c.z);
  }
  function init() {
    giant.updateMatrixWorld(true);                         // bind pose, model at the origin
    const CH = ['RO', 'R', 'MR', 'M', 'LM', 'L', 'LO'];
    addGroup('cape', CH.map((c) => [1, 2, 3, 4, 5].flatMap((k) => [`Cape${c}_0${k}`, `Cape${c}_0${k}b`])),
      { grid: true, a0: 70, apow: 6, amin: 0.02, upright: [1, 4], grav: 2.0, drag: 1.5, wind: 1, margin: 0.035, bend: 0.25, latK: 0.55, iters: 4, fric: 0.5 });
    addGroup('tabard', [[1, 2, 3].flatMap((k) => [`Tabard_0${k}`, `Tabard_0${k}b`])],
      { grid: false, a0: 55, apow: 2.2, amin: 0.6, upright: [0, 3], grav: 2.0, drag: 1.2, wind: 0.5, margin: 0.03, bend: 0.5, iters: 3, fric: 0.3 });
    for (const s of ['Left', 'Right']) addGroup('tasset' + s[0], [[s + 'Tasset', s + 'Tasset2']],
      { grid: false, leafK: 1.17, a0: 34, apow: 0.5, amin: 6, grav: 1.6, drag: 0.6, wind: 0, margin: 0.01, bend: 0, iters: 3, fric: 0.2 });
    // body volumes (model units): capsule between two joints (or a sphere at one), per cloth group
    const all = ['cape', 'tabard'], cape = ['cape'];
    addCollider('Hips', 'Spine1', 0.235, all); addCollider('Spine1', 'Spine3', 0.25, all); addCollider('Spine3', 'Neck', 0.25, cape);
    for (const s of ['Left', 'Right']) {
      addCollider(s + 'UpLeg', s + 'Leg', 0.2, [...all, 'tasset' + s[0]]); addCollider(s + 'Leg', s + 'Foot', 0.17, all); addCollider(s + 'Foot', s + 'ToeBase', 0.13, cape);
      addCollider(s + 'Arm', s + 'ForeArm', 0.15, cape); addCollider(s + 'ForeArm', s + 'Hand', 0.13, cape);
    }
    // never let a volume touch the cloth where it hangs at rest: shrink it to the rest clearance of each group
    for (const c of colliders) {
      colliderPoints(c, c.pa, c.pb);
      for (const g of groups) {
        if (!c.on.includes(g.name)) continue;
        let clear = 1e9;
        for (const ch of g.ch) for (let k = 1; k <= ch.n; k++) clear = Math.min(clear, distToSeg(ch.R0[k * 3], ch.R0[k * 3 + 1], ch.R0[k * 3 + 2], c.pa, c.pb));
        c.r[g.name] = Math.max(0.02, Math.min(c.r0, clear - g.o.margin * S - 0.01));
        g.col.push(c);
      }
    }
    st.ready = true;
  }
  // targets from the current body pose: T = the posed shape (rigid with the body), U0 = the rest shape hung upright
  // under the pin (heading only), A = what the particles are drawn to (posed near the pin, upright further down)
  function capture() {
    for (const g of groups) for (const c of g.ch) {
      const par = c.parent; par.getWorldQuaternion(_q); c.pinPrev.copy(c.pin);
      c.pin.copy(c.bs[0].position).applyMatrix4(par.matrixWorld);
      // heading of the pin parent (yaw of its forward axis); falls back to the model's own yaw when it lies flat
      _a.set(0, 0, 1).applyQuaternion(_q1.copy(c.pq0).invert()).applyQuaternion(_q);
      const hl = Math.hypot(_a.x, _a.z); const yaw = hl > 0.35 ? Math.atan2(_a.x, _a.z) : st.yaw;
      _q2.setFromAxisAngle(AX.y, yaw);
      c.T[0] = c.pin.x; c.T[1] = c.pin.y; c.T[2] = c.pin.z;
      for (let k = 0; k < c.n; k++) {
        _q.multiply(c.bs[k].quaternion);
        _a.copy(k < c.n - 1 ? c.bs[k + 1].position : c.leafLocal).applyQuaternion(_q).multiplyScalar(S);
        const i = (k + 1) * 3; c.T[i] = c.T[i - 3] + _a.x; c.T[i + 1] = c.T[i - 2] + _a.y; c.T[i + 2] = c.T[i - 1] + _a.z;
      }
      for (let k = 0; k <= c.n; k++) {
        const i = k * 3; _a.set(c.R0[i] - c.R0[0], c.R0[i + 1] - c.R0[1], c.R0[i + 2] - c.R0[2]).applyQuaternion(_q2);
        c.U0[i] = c.pin.x + _a.x; c.U0[i + 1] = c.pin.y + _a.y; c.U0[i + 2] = c.pin.z + _a.z;
        const u = g.up[k] * (1 - st.frozen);
        c.A[i] = c.T[i] + (c.U0[i] - c.T[i]) * u; c.A[i + 1] = c.T[i + 1] + (c.U0[i + 1] - c.T[i + 1]) * u; c.A[i + 2] = c.T[i + 2] + (c.U0[i + 2] - c.T[i + 2]) * u;
      }
    }
    for (const c of colliders) { c.qa.copy(c.pa); c.qb.copy(c.pb); colliderPoints(c, c.pa, c.pb); if (c.fresh) { c.qa.copy(c.pa); c.qb.copy(c.pb); c.fresh = false; } }
    st.yaw = model.rotation.y;
    windDir.set(-0.25, 0.04, -1).normalize().applyAxisAngle(AX.y, st.yaw); windSide.set(1, 0, 0).applyAxisAngle(AX.y, st.yaw);
  }
  function snap() {                                       // put every particle on its posed target, at rest
    for (const g of groups) for (const c of g.ch) { c.P.set(st.frozen > 0.5 ? c.T : c.A); c.O.set(c.P); c.pinPrev.copy(c.pin); }
    for (const c of colliders) { c.qa.copy(c.pa); c.qb.copy(c.pb); }
    st.acc = 0;
  }
  const _pa = new THREE.Vector3(), _pb = new THREE.Vector3();
  function substep(f) {                                   // f = 0..1 position inside the frame (pins/colliders interpolate)
    st.t += SUB;
    const t = st.t, wS = st.wind;
    const gust = 2.6 + 2.0 * sn(t * 0.37, 1.3) + 1.1 * sn(t * 0.93, 4.1);
    for (const g of groups) {
      const o = g.o, dragK = 1 - Math.exp(-o.drag * SUB), gy = GRAV * o.grav * SUB * SUB;
      g.ch.forEach((c, ci) => {
        const P = c.P, O = c.O;
        // pin
        P[0] = c.pinPrev.x + (c.pin.x - c.pinPrev.x) * f; P[1] = c.pinPrev.y + (c.pin.y - c.pinPrev.y) * f; P[2] = c.pinPrev.z + (c.pin.z - c.pinPrev.z) * f;
        O[0] = P[0]; O[1] = P[1]; O[2] = P[2];
        for (let k = 1; k <= c.n; k++) {
          const i = k * 3;
          let vx = P[i] - O[i], vy = P[i + 1] - O[i + 1], vz = P[i + 2] - O[i + 2];
          O[i] = P[i]; O[i + 1] = P[i + 1]; O[i + 2] = P[i + 2];
          if (o.wind && wS > 0) {                           // air: drag toward the local wind (a gusting stream + travelling ripples)
            const ph = t * 3.1 - k * 0.62 + ci * 0.9, rip = Math.sin(ph) * 0.9 + Math.sin(ph * 1.71 + ci) * 0.5;
            const w = wS * o.wind * (gust + rip * (0.35 + 0.65 * k / c.n)), sw = wS * o.wind * 1.3 * sn(t * 0.6 + ci * 0.5, k * 0.37 + 2);
            vx += ((windDir.x * w + windSide.x * sw) * SUB - vx) * dragK; vy += (windDir.y * w * SUB - vy) * dragK; vz += ((windDir.z * w + windSide.z * sw) * SUB - vz) * dragK;
          } else { vx -= vx * dragK; vy -= vy * dragK; vz -= vz * dragK; }
          P[i] += vx; P[i + 1] += vy - gy; P[i + 2] += vz;
          const r = Math.min(1, g.rate[k] * SUB);           // shape memory: relax toward the target
          P[i] += (c.A[i] - P[i]) * r; P[i + 1] += (c.A[i + 1] - P[i + 1]) * r; P[i + 2] += (c.A[i + 2] - P[i + 2]) * r;
        }
      });
      for (let it = 0; it < o.iters; it++) {
        const last = it === o.iters - 1;
        // along the chain: inextensible (the final pass walks down from the pin so lengths are exact)
        for (const c of g.ch) { const P = c.P; for (let k = 0; k < c.n; k++) {
          const i = k * 3, j = i + 3; let dx = P[j] - P[i], dy = P[j + 1] - P[i + 1], dz = P[j + 2] - P[i + 2]; const d = Math.hypot(dx, dy, dz) || 1e-6, e = (d - c.L[k]) / d;
          if (k === 0 || last) { P[j] -= dx * e; P[j + 1] -= dy * e; P[j + 2] -= dz * e; }
          else { const h = e * 0.5; P[i] += dx * h; P[i + 1] += dy * h; P[i + 2] += dz * h; P[j] -= dx * h; P[j + 1] -= dy * h; P[j + 2] -= dz * h; }
        } }
        if (last) break;
        // across the chains: keep the weave (no stretch past rest, limited gathering)
        if (g.D) for (let ci = 0; ci < g.ch.length - 1; ci++) { const A_ = g.ch[ci].P, B_ = g.ch[ci + 1].P, D = g.D[ci]; for (let k = 1; k <= g.ch[ci].n; k++) {
          const i = k * 3; let dx = B_[i] - A_[i], dy = B_[i + 1] - A_[i + 1], dz = B_[i + 2] - A_[i + 2]; const d = Math.hypot(dx, dy, dz) || 1e-6;
          const lo = D[k] * 0.72, hi = D[k] * 1.03; if (d > lo && d < hi) continue;
          const e = ((d - (d < lo ? lo : hi)) / d) * 0.5 * o.latK; A_[i] += dx * e; A_[i + 1] += dy * e; A_[i + 2] += dz * e; B_[i] -= dx * e; B_[i + 1] -= dy * e; B_[i + 2] -= dz * e;
        } }
        // bending: neighbours-but-one may not fold closer than a shallow angle allows
        if (o.bend) for (const c of g.ch) { const P = c.P; for (let k = 0; k < c.n - 1; k++) {
          const i = k * 3, j = i + 6; let dx = P[j] - P[i], dy = P[j + 1] - P[i + 1], dz = P[j + 2] - P[i + 2]; const d = Math.hypot(dx, dy, dz) || 1e-6, min = (c.L[k] + c.L[k + 1]) * 0.9;
          if (d >= min) continue; const e = ((d - min) / d) * o.bend * (k === 0 ? 1 : 0.5);
          if (k > 0) { P[i] += dx * e; P[i + 1] += dy * e; P[i + 2] += dz * e; } P[j] -= dx * e; P[j + 1] -= dy * e; P[j + 2] -= dz * e;
        } }
        // body volumes and the floor
        for (const col of g.col) {
          _pa.lerpVectors(col.qa, col.pa, f); _pb.lerpVectors(col.qb, col.pb, f);
          const rr = col.r[g.name] + o.margin * S;
          for (const c of g.ch) { const P = c.P, O = c.O; for (let k = 1; k <= c.n; k++) {
            const i = k * 3, d = distToSeg(P[i], P[i + 1], P[i + 2], _pa, _pb); if (d >= rr) continue;
            const s = (rr - d) / (d || 1e-6); const px = (P[i] - _c.x) * s, py = (P[i + 1] - _c.y) * s, pz = (P[i + 2] - _c.z) * s;
            P[i] += px; P[i + 1] += py; P[i + 2] += pz;
            O[i] += (P[i] - O[i]) * o.fric * 0.25; O[i + 1] += (P[i + 1] - O[i + 1]) * o.fric * 0.25; O[i + 2] += (P[i + 2] - O[i + 2]) * o.fric * 0.25;
          } }
        }
        for (const c of g.ch) { const P = c.P, O = c.O; for (let k = 1; k <= c.n; k++) { const i = k * 3; if (P[i + 1] < 0.07) { P[i + 1] = 0.07; O[i] += (P[i] - O[i]) * o.fric; O[i + 2] += (P[i + 2] - O[i + 2]) * o.fric; if (O[i + 1] < 0.07) O[i + 1] = 0.07; } } }
      }
      if (st.frozen > 0) for (const c of g.ch) for (let i = 3; i < c.P.length; i++) { const d = (c.T[i] - c.P[i]) * st.frozen; c.P[i] += d; c.O[i] += d; }
    }
  }
  // aim the chain bones along the particles
  const qw = new THREE.Quaternion(), qp = new THREE.Quaternion();
  function write() {
    for (const g of groups) g.ch.forEach((c, ci) => {
      c.parent.getWorldQuaternion(qp);
      for (let k = 0; k < c.n; k++) {
        const i = k * 3; _a.set(c.P[i + 3] - c.P[i], c.P[i + 4] - c.P[i + 1], c.P[i + 5] - c.P[i + 2]).normalize();
        latOf(g, ci, k, 'P', _b);
        basisQ(_b, _a, qw).multiply(c.q0rel[k]);
        c.bs[k].quaternion.copy(qp).invert().multiply(qw);
        qp.copy(qw);
      }
    });
  }
  const api = {
    st, groups, colliders, init,
    // advance by dt seconds of cloth time after the body has been posed this frame
    update(dt) {
      if (!st.ready) return;
      giant.updateMatrixWorld(true);
      capture();
      let jump = st.first;
      for (const g of groups) for (const c of g.ch) if (c.pin.distanceToSquared(c.pinPrev) > 9) jump = true;
      if (jump) { snap(); st.first = false; }
      st.acc = Math.min(st.acc + dt, MAXSUB * SUB);
      const n = Math.floor(st.acc / SUB + 1e-6);
      for (let s = 0; s < n; s++) substep((s + 1) / n);
      st.acc -= n * SUB;
      if (n === 0 && st.frozen >= 1) snap();
      write();
    },
    reset() { st.first = true; st.acc = 0; for (const c of colliders) c.fresh = true; },
    // let the cloth come to rest on the current pose (used for still frames and after cuts)
    settle(steps = 150) { if (!st.ready) return; giant.updateMatrixWorld(true); capture(); snap(); st.first = false; for (const g of groups) for (const c of g.ch) c.pinPrev.copy(c.pin); for (let s = 0; s < steps; s++) substep(1); write(); },
    // a pressure wave: push the cloth away from a world point (speed in m/s at the centre, fading to the radius)
    impulse(centre, speed, radius, up = 0) {
      for (const g of groups) { if (!g.o.wind) continue; for (const c of g.ch) for (let k = 1; k <= c.n; k++) {
        const i = k * 3; _a.set(c.P[i] - centre.x, c.P[i + 1] - centre.y, c.P[i + 2] - centre.z); const d = _a.length(); if (d >= radius) continue;
        const v = speed * (1 - d / radius) * (0.35 + 0.65 * k / c.n) * SUB; _a.multiplyScalar(1 / (d || 1)); _a.y += up; 
        c.O[i] -= _a.x * v; c.O[i + 1] -= _a.y * v; c.O[i + 2] -= _a.z * v;
      } }
    },
    // debug: particle positions (world metres)
    dump() { return groups.map((g) => ({ name: g.name, ch: g.ch.map((c) => Array.from(c.P).map((v) => +v.toFixed(3))) })); },
  };
  return api;
})();

// ---------------------------------------------------------------- motion: blend program + layers + IK
const jerk = (x, dur, s = 1.25) => (x <= 0 ? 0 : easeOutBack(x / dur, s));
const breath = (t) => 0.5 - 0.5 * Math.cos((t * Math.PI * 2) / 3.4);
function program(t, d, flat, out) {
  out.length = 0;
  let lift = 0, rise = 0;
  for (const c of SEQ.cracks) {
    if (c.lift) lift += c.lift * jerk(t - c.t - d * 0.6, 0.26);
    if (c.rise) rise += c.rise * jerk(t - c.t - d * 0.6, 0.32, 1.0);
  }
  out.push('HEADUP', Math.min(1.05, lift), 'RISE', rise);
  const bx = (t - SEQ.rise - d * 0.35) / 0.17;
  out.push('GUARD', bx <= 0 ? 0 : flat ? easeOutCubic(bx) : easeOutBack(bx, 1.25));
  // he does not stop at the stance: the rise carries him through it, chest thrown open, before the weight comes down
  const rx = t - SEQ.rise - d * 0.35;
  out.push('ROAR', rx <= 0 ? 0 : 0.55 * smooth(0.03, 0.17, rx) * (1 - smooth(0.4, 1.1, rx)));
  return out;
}
const progBuf = [];
function blendQ(arr, i, prog, out) { out.copy(arr.SEAL[i]); for (let k = 0; k < prog.length; k += 2) if (prog[k + 1] !== 0) out.slerp(arr[prog[k]][i], prog[k + 1]); return out; }
function blendV(arr, i, prog, out) { out.copy(arr.SEAL[i]); for (let k = 0; k < prog.length; k += 2) if (prog[k + 1] !== 0) out.lerp(arr[prog[k]][i], prog[k + 1]); return out; }

const _q = new THREE.Quaternion(), _q2 = new THREE.Quaternion(), _v = new THREE.Vector3(), _v2 = new THREE.Vector3();
const AX = { x: V(1, 0, 0), y: V(0, 1, 0), z: V(0, 0, 1) };
function rotWorld(bone, axis, angle) {
  if (!angle) return;
  bone.parent.getWorldQuaternion(_q2);
  _q.setFromAxisAngle(axis, angle);
  const inv = _q2.clone().invert();
  bone.quaternion.premultiply(inv.multiply(_q).multiply(_q2));
  bone.updateMatrixWorld(true);
}
// smooth deterministic noise
const sn = (t, s) => Math.sin(t * 1.0 + s) * 0.55 + Math.sin(t * 2.31 + s * 1.7) * 0.3 + Math.sin(t * 4.13 + s * 3.1) * 0.15;
function spring(t, w = 26, z = 6.5) { return t <= 0 ? 0 : Math.exp(-z * t) * Math.sin(w * t); }
const D2R = Math.PI / 180;

const ARM_SOFT = { knee: 0.94, max: 0.992, min: 0.3 };
function twoBoneIK(a, b, c, target, eps = 1e-4, soft = null) {
  const pa = a.getWorldPosition(new THREE.Vector3()), pb = b.getWorldPosition(new THREE.Vector3()), pc = c.getWorldPosition(new THREE.Vector3());
  const qa = a.getWorldQuaternion(new THREE.Quaternion()), qb = b.getWorldQuaternion(new THREE.Quaternion());
  const lab = pa.distanceTo(pb), lcb = pb.distanceTo(pc);
  let dist = pa.distanceTo(target);
  if (soft) {
    // an arm never locks dead straight and never folds flat onto itself: the reach eases into ~166 degrees at the
    // elbow, and a target closer than a tight fold (~32 degrees) is met from that fold instead
    const L = lab + lcb, k0 = soft.knee * L, k1 = soft.max * L, lo = soft.min * L, lo1 = lo * 1.6;
    if (dist > k0) dist = k0 + (k1 - k0) * (1 - Math.exp(-(dist - k0) / (k1 - k0)));
    else if (dist < lo1) { const u = dist / lo1; dist = lo + (lo1 - lo) * (0.333 * u * u + 0.667 * u * u * u); }
  }
  const lat = THREE.MathUtils.clamp(dist, eps, lab + lcb - eps);
  const ac = pc.clone().sub(pa), ab = pb.clone().sub(pa), at = target.clone().sub(pa), ba = pa.clone().sub(pb), bc = pc.clone().sub(pb);
  const ang = (u, v) => Math.acos(THREE.MathUtils.clamp(u.clone().normalize().dot(v.clone().normalize()), -1, 1));
  const ac_ab_0 = ang(ac, ab), ba_bc_0 = ang(ba, bc), ac_at_0 = ang(ac, at);
  const ac_ab_1 = Math.acos(THREE.MathUtils.clamp((lcb * lcb - lab * lab - lat * lat) / (-2 * lab * lat), -1, 1));
  const ba_bc_1 = Math.acos(THREE.MathUtils.clamp((lat * lat - lab * lab - lcb * lcb) / (-2 * lab * lcb), -1, 1));
  const axis0 = new THREE.Vector3().crossVectors(ac, ab).normalize();
  const axis1 = new THREE.Vector3().crossVectors(ac, at);
  if (axis0.lengthSq() < 1e-10) return;
  const qaInv = qa.clone().invert(), qbInv = qb.clone().invert();
  const r0 = new THREE.Quaternion().setFromAxisAngle(axis0.clone().applyQuaternion(qaInv), ac_ab_1 - ac_ab_0);
  const r1 = new THREE.Quaternion().setFromAxisAngle(axis0.clone().applyQuaternion(qbInv), ba_bc_1 - ba_bc_0);
  let r2 = new THREE.Quaternion();
  if (axis1.lengthSq() > 1e-12) r2.setFromAxisAngle(axis1.normalize().applyQuaternion(qaInv), ac_at_0);
  a.quaternion.multiply(r2).multiply(r0);
  b.quaternion.multiply(r1);
  a.updateMatrixWorld(true);
}
function setWorldQuat(bone, q) {
  bone.parent.getWorldQuaternion(_q2);
  bone.quaternion.copy(_q2.invert().multiply(q));
  bone.updateMatrixWorld(true);
}

// ---- twist joints: spread limb roll over the serial twist segments instead of wringing one joint
const _tq = new THREE.Quaternion(), _tq2 = new THREE.Quaternion(), _tq3 = new THREE.Quaternion(), _tv = new THREE.Vector3(), _tv2 = new THREE.Vector3();
let _twRel = 1;
// Signed roll of q about +Y in its shortest form, (-PI, PI]. No frame-to-frame memory: the value depends on the pose
// alone, so it cannot wind up or flip between frames. _twRel says how well defined it is: near a 180 degree swing the
// roll is meaningless and it fades to 0.
function twistY(q) {
  const sg = q.w < 0 ? -1 : 1, y = q.y * sg, w = q.w * sg;
  _twRel = clamp01((y * y + w * w - 0.15) / 0.35);
  return 2 * Math.atan2(y, w);
}
// Only as much roll as a limb can really take goes to the twist joints (a quarter turn), and the share fades out
// toward the 180 degree flip so it is continuous there as well.
function twistShare(a) { const m = Math.abs(a); return Math.sign(a) * Math.min(m, 1.5708) * (1 - smooth(1.92, 3.1, m)); }
// far end (wrist, ankle): part of the child's roll about the limb axis is shared out along the twist segments above it
function distalTwist(key, child, segs, fr) {
  _tq.copy(child.quaternion).multiply(_tq2.copy(REST.q[BI[child.name]]).invert());
  const a = twistShare(twistY(_tq)) * _twRel; let acc = 0;
  for (let k = 0; k < segs.length; k++) { segs[k].quaternion.setFromAxisAngle(AX.y, a * fr[k]); acc += fr[k]; }
  child.quaternion.premultiply(_tq2.setFromAxisAngle(AX.y, -a * acc));
}
// near end (shoulder, hip): the root segment keeps the swing (shortest arc from the rest direction) and most of what
// the twist joint cannot take; the twist joint carries its share of the roll. The limb below is left exactly as solved.
function proximalTwist(key, bone, tw, lat, keep) {
  const q0 = REST.q[BI[bone.name]];
  _tv.set(0, 1, 0).applyQuaternion(q0); _tv2.set(0, 1, 0).applyQuaternion(bone.quaternion);
  _tq2.setFromUnitVectors(_tv, _tv2).multiply(q0);          // twist-free orientation
  _tq3.copy(_tq2).invert().multiply(bone.quaternion);
  const a = twistY(_tq3), give = twistShare(a) * (1 - keep);
  bone.quaternion.copy(_tq2).multiply(_tq.setFromAxisAngle(AX.y, a - give));
  tw.quaternion.setFromAxisAngle(AX.y, give);
}
const PAULDRON = {};
const TWIST_NAMES = ['Left', 'Right'].flatMap((s) => ['ForeArmTwist1', 'ForeArmTwist2', 'ArmTwist', 'LegTwist', 'UpLegTwist'].map((n) => s + n));
function applyTwists() {
  if (DBG.notwist) { for (const k of TWIST_NAMES) if (B[k]) B[k].quaternion.identity(); return; }
  for (const s of ['Left', 'Right']) {
    distalTwist(s + 'W', B[s + 'Hand'], [B[s + 'ForeArmTwist1'], B[s + 'ForeArmTwist2']], [0.3, 0.38]);
    proximalTwist(s + 'A', B[s + 'Arm'], B[s + 'ArmTwist'], AX.y, 0.22);
    distalTwist(s + 'F', B[s + 'Foot'], [B[s + 'LegTwist']], [0.5]);
    proximalTwist(s + 'T', B[s + 'UpLeg'], B[s + 'UpLegTwist'], null, 0.25);
    // pauldron rides up as the arm lifts (it sits on the shoulder, not on the collarbone)
    const pd = B[s + 'Pauldron'];
    const P0 = PAULDRON[s];
    _tv.set(0, 1, 0).applyQuaternion(B[s + 'Arm'].quaternion);
    const elev = Math.asin(THREE.MathUtils.clamp(_tv.dot(P0.up), -1, 1));
    const tilt = smooth(-0.5, 1.25, elev) * 0.62 * (s === 'Left' ? 1 : -1);
    pd.quaternion.premultiply(_tq.setFromAxisAngle(P0.fw, tilt));
  }
}
function resetTwistMemory() {}                           // twists are stateless now; kept for the callers
// fingers: 0 = open hand (bind pose), 1 = the grip of the pose library, a little past 1 = clenched fist
let FINGER_IDX = null;
function fingerCurl(side, c) {
  if (!FINGER_IDX) { FINGER_IDX = { Left: [], Right: [] }; bones.forEach((b, i) => { const m = /^(Left|Right)Hand(Index|Middle|Ring|Pinky|Thumb)/.exec(b.name); if (m) FINGER_IDX[m[1]].push(i); }); }
  for (const i of FINGER_IDX[side]) bones[i].quaternion.copy(REST.q[i]).slerp(PQ.GUARD[i], c);
}
// spine / neck helpers: one rotation shared over the joints of the column
function rotChest(axis, ang) { rotWorld(B.Spine2, axis, ang * 0.5); rotWorld(B.Spine3, axis, ang * 0.5); }
function rotNeck(axis, ang) { rotWorld(B.Neck, axis, ang * 0.5); rotWorld(B.Neck1, axis, ang * 0.5); }

function poseAt(t) {
  if (!model) return;
  // 1) key-pose blend with per-bone follow-through
  for (let i = 0; i < bones.length; i++) {
    const prog = program(t, delays[i], noOvershoot[i], progBuf);
    blendQ(PQ, i, prog, bones[i].quaternion);
    blendV(PP, i, prog, bones[i].position);
  }
  const prog0 = program(t, 0, true, []);
  const pre = t < SEQ.shatter;
  // anticipation: gather down before the burst
  const gather = (smooth(SEQ.gather, SEQ.burst - 0.02, t) + 0.5 * smooth(SEQ.burst, SEQ.rise, t)) * (1 - smooth(SEQ.rise, SEQ.rise + 0.05, t));   // the coil deepens through the shatter
  B.Hips.position.y -= gather * 0.055;
  // once he stands he is never a frozen frame: breath, a slow drift of weight, the head keeping watch
  const life = smooth(SEQ.stand + 0.9, SEQ.stand + 2.8, t), lb = breath(t) * life, lsway = sn(t * 0.21, 2.0) * life, lnod = sn(t * 0.43, 5.2) * life;
  B.Hips.position.x += 0.012 * lsway; B.Hips.position.y += 0.008 * lb - 0.004 * life;
  B.Hips.position.y -= 0.075 * spring(t - SEQ.plant, 7, 4);   // the axe comes down and his weight with it
  rootBone.updateMatrixWorld(true);
  // 2) additive layers in body space
  const strain = pre ? smooth(4.3, 9.7, t) : 0;
  let jolt = 0;
  for (const c of SEQ.cracks) jolt += c.s * spring(t - c.t);
  const tr = (s, f = 17) => sn(t * f, s) * strain;
  rotWorld(B.Spine1, AX.x, (tr(1) * 0.7 - jolt * 3.5 + gather * 5) * D2R);
  rotWorld(B.Spine1, AX.z, tr(2) * 0.6 * D2R);
  rotChest(AX.x, (tr(3) * 0.6 - jolt * 2.5 + gather * 4) * D2R);
  rotChest(AX.y, tr(4, 13) * 0.8 * D2R);
  rotNeck(AX.x, (tr(5) * 1.2 - jolt * 2.5 + gather * 6) * D2R);
  rotWorld(B.Head, AX.y, tr(6, 11) * 1.5 * D2R);
  rotWorld(B.LeftShoulder, AX.z, (tr(7) * 1.2 + jolt * 2.5 - gather * 3) * D2R);
  rotWorld(B.RightShoulder, AX.z, (-tr(8) * 1.2 - jolt * 2.5 + gather * 3) * D2R);
  // finale attitude (held perfectly still): chest out, shoulders back, head turned down onto the viewer
  const king = smooth(SEQ.rise + 0.12, SEQ.rise + 0.75, t);
  const slam = 0;
  if (king > 0 || slam) {
    rotWorld(B.Spine1, AX.x, (-2.5 * king + slam * 4) * D2R);
    rotChest(AX.x, (-4 * king + slam * 3) * D2R);
    rotChest(AX.y, 6 * king * D2R);
    const kh = easeInOut((t - SEQ.plant - 0.1) / 1.2);    // the look down onto the viewer comes last, unhurried
    rotNeck(AX.y, 13 * kh * D2R);
    rotNeck(AX.x, (5 * kh + slam * 3) * D2R);
    rotWorld(B.Head, AX.x, 6 * kh * D2R);
    rotWorld(B.LeftShoulder, AX.z, -3 * king * D2R);
    rotWorld(B.RightShoulder, AX.z, 2 * king * D2R);
  }
  if (life > 0) {
    rotWorld(B.Hips, AX.z, 0.6 * lsway * D2R); rotWorld(B.Spine1, AX.z, -0.8 * lsway * D2R);
    rotChest(AX.x, (-1.9 * lb + 0.4 * lnod) * D2R); rotNeck(AX.x, (1.2 * lnod + 0.6 * lb) * D2R); rotWorld(B.Head, AX.y, 2.2 * sn(t * 0.17, 11.3) * life * D2R);
    rotWorld(B.LeftShoulder, AX.z, 1.5 * lb * D2R); rotWorld(B.RightShoulder, AX.z, -1.5 * lb * D2R);
  }
  // 3) IK: feet stay planted on the blended contacts, left hand stays on the shaft
  rootBone.updateMatrixWorld(true);
  const fl = new THREE.Vector3().copy(FOOT.SEAL.lp), fr = new THREE.Vector3().copy(FOOT.SEAL.rp);
  const ql = FOOT.SEAL.lq.clone(), qr = FOOT.SEAL.rq.clone();
  for (let k = 0; k < prog0.length; k += 2) {
    const w = prog0[k + 1]; if (!w) continue;
    const F = FOOT[prog0[k]];
    fl.lerp(F.lp, w); fr.lerp(F.rp, w); ql.slerp(F.lq, w); qr.slerp(F.rq, w);
  }
  fl.x += 0.1 * S * king; fl.z += 0.05 * S * king; fr.x -= 0.08 * S * king;
  twoBoneIK(B.LeftUpLeg, B.LeftLeg, B.LeftFoot, fl); setWorldQuat(B.LeftFoot, ql);
  twoBoneIK(B.RightUpLeg, B.RightLeg, B.RightFoot, fr); setWorldQuat(B.RightFoot, qr);
  const iL = bones.indexOf(B.LeftHand);
  const progH = program(t, delays[iL], noOvershoot[iL], []);
  const gp = GRIP.SEAL.p.clone(), gq = GRIP.SEAL.q.clone();
  for (let k = 0; k < progH.length; k += 2) { const w = progH[k + 1]; if (!w) continue; gp.lerp(GRIP[progH[k]].p, w); gq.slerp(GRIP[progH[k]].q, w); }
  // breaking out: as he rises the right hand carries the axe from in front of him to his right side,
  // the shaft sliding through the grip until the butt rests on the ice; then nothing moves
  const u = clamp01((t - SEQ.rise) / (SEQ.plant - SEQ.rise));
  const fK = u < 0.72 ? 0.8 * easeOutCubic(u / 0.72) : 0.8 + 0.2 * Math.pow((u - 0.72) / 0.28, 2);   // swung across, then driven down
  if (u > 0) {
    // use the weapon's current local transform in the hand (the key poses turn it slightly), not the rest one
    const WQ = B.Weapon.quaternion.clone(), WP = B.Weapon.position.clone();
    const kq = kingAxeQuat();
    const handQ = kq.clone().multiply(WQ.clone().invert());
    const slide = KING.slide * smooth(0.15, 0.9, u);
    const hk = kingHand(handQ, slide, WP);
    const hFK = B.RightHand.getWorldPosition(new THREE.Vector3());
    const qFK = B.Weapon.getWorldQuaternion(new THREE.Quaternion());
    const qT = qFK.slerp(kq, fK);
    const hq = qT.clone().multiply(WQ.clone().invert());
    const target = hFK.lerp(hk, fK).add(V(-0.34, 0.42, 0.3).multiplyScalar(S * Math.sin(Math.PI * Math.pow(u, 0.85)) * (1 - smooth(0.8, 1, u))));
    twoBoneIK(B.RightArm, B.RightForeArm, B.RightHand, target, 1e-4, ARM_SOFT);
    setWorldQuat(B.RightHand, hq);
    B.Weapon.position.copy(WP).addScaledVector(V(0, 1, 0).applyQuaternion(WQ), -slide * WS);
    B.Weapon.updateMatrixWorld(true);
  }
  B.Weapon.updateMatrixWorld(true);
  const target = B.Weapon.localToWorld(gp.clone());
  const wq = B.Weapon.getWorldQuaternion(new THREE.Quaternion());
  const gripQ = wq.multiply(gq);
  // the left hand lets go of the shaft as he rises and comes down as a fist at the thigh
  const rel = smooth(SEQ.rise, SEQ.rise + 0.6, t);
  const fkLeft = B.LeftHand.getWorldQuaternion(new THREE.Quaternion());
  if (rel > 0) target.lerp(KING.fist.clone().multiplyScalar(S), rel).add(V(0.5, 0.34, 0.16).multiplyScalar(S * Math.sin(Math.PI * rel) * (1 - smooth(0.85, 1, rel))));   // flung wide, then down to the fist
  twoBoneIK(B.LeftArm, B.LeftForeArm, B.LeftHand, target, 1e-4, ARM_SOFT);
  setWorldQuat(B.LeftHand, gripQ.slerp(fkLeft, rel));
  fingerCurl('Left', 1 + 0.12 * rel);
  applyTwists();
}
function kingAxeQuat() {
  const y = KING.axis.clone(), z = KING.edge.clone().addScaledVector(KING.axis, -KING.edge.dot(KING.axis)).normalize();
  const x = new THREE.Vector3().crossVectors(y, z);
  return new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, y, z));
}
// where the right hand must be so the axe butt lands on KING.butt (world units)
function kingHand(handQ, slide, WP) {
  const kq = kingAxeQuat();
  const axisW = V(0, 1, 0).applyQuaternion(kq);
  return KING.butt.clone().multiplyScalar(S)
    .addScaledVector(axisW, (1.15 * WS + slide * WS) * S)
    .sub(WP.clone().applyQuaternion(handQ).multiplyScalar(S));
}

// ---------------------------------------------------------------- ice prison
const PRISON = buildPrison(SEQ);
const iceGroup = new THREE.Group(); giant.add(iceGroup);
function iceMaterial(inner) {
  const m = new THREE.MeshPhysicalMaterial({
    color: inner ? 0xeef9ff : 0xe6f6ff, metalness: 0, roughness: inner ? 0.34 : 0.05,
    transmission: 1, thickness: inner ? 0.45 : 0.95, ior: 1.31,
    attenuationColor: new THREE.Color(0.5, 0.77, 0.95), attenuationDistance: 2.6 * S,
    specularIntensity: 1, envMapIntensity: 1.7,
  });
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, { tNoise: U.tNoise, uGlow: U.glow, uTime: U.time, uHeart: U.heart });
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute vec3 aRest; attribute float aAct; varying vec3 vRest; varying float vAct; varying float vUp;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvRest = aRest; vAct = aAct; vUp = normal.y;');
    sh.fragmentShader = 'precision highp sampler3D;\n' + sh.fragmentShader.replace('#include <common>', `#include <common>
uniform sampler3D tNoise; uniform float uGlow, uTime; uniform vec3 uHeart; varying vec3 vRest; varying float vAct; varying float vUp;`)
      .replace('#include <color_fragment>', `#include <color_fragment>
  float fnz = texture(tNoise, vRest * 0.3).r * 0.7 + texture(tNoise, vRest * 0.9).r * 0.3;
  float frost = smoothstep(0.85, -0.25, vRest.y + (fnz - 0.5) * 0.9) * 0.9;
  frost = max(frost, smoothstep(0.64, 0.8, fnz) * 0.5);
  frost = max(frost, smoothstep(0.5, 0.92, vUp) * (0.3 + 0.45 * smoothstep(0.35, 0.7, fnz)));   // rime dusting on top surfaces
  ${inner ? 'frost = max(frost * 0.5, 0.12 + smoothstep(0.45, 0.85, fnz) * 0.45);' : ''}
  diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.82, 0.93, 1.0), frost);`)
      .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
  float milky = smoothstep(0.64, 0.88, texture(tNoise, vRest * 0.16 + 0.37).r);
  roughnessFactor = clamp(mix(roughnessFactor + fnz * 0.03 + milky * 0.1, 0.7, frost * 0.8), 0.03, 1.0);`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
  float hgt = texture(tNoise, vRest * 0.11 + 0.21).r * 0.7 + texture(tNoise, vRest * 0.27 + 0.6).r * 0.3;
  vec2 dH = vec2(dFdx(hgt), dFdy(hgt)) * ${inner ? '5.0' : '3.2'};
  vec3 sX = dFdx(-vViewPosition), sY = dFdy(-vViewPosition);
  vec3 r1 = cross(sY, normal), r2 = cross(normal, sX);
  float det = dot(sX, r1) * faceDirection;
  normal = normalize(abs(det) * normal - sign(det) * (dH.x * r1 + dH.y * r2));`)
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
  float dh = length(vRest - uHeart);
  float cracked = smoothstep(0.0, 0.5, uTime - vAct);
  totalEmissiveRadiance += vec3(0.22, 0.6, 1.0) * min(uGlow, 2.2) * (0.03 + 0.12 * cracked) * exp(-dh * 1.1) * (0.5 + fnz);`)
      .replace('#include <transmission_fragment>', THREE.ShaderChunk.transmission_fragment.replace('material.transmission = transmission;', 'material.transmission = transmission * (1.0 - frost * 0.9);'));
  };
  m.customProgramCacheKey = () => (inner ? 'ice-in' : 'ice-out');
  return m;
}
const iceOuter = iceMaterial(false), iceInner = iceMaterial(true);
const shards = PRISON.shards.map((s) => {
  const mesh = new THREE.Mesh(s.geo, [iceOuter, iceInner]);
  mesh.position.copy(s.cen);
  mesh.castShadow = false; mesh.receiveShadow = false;
  iceGroup.add(mesh);
  return { ...s, mesh, p: s.cen.clone(), v: new THREE.Vector3(), q: new THREE.Quaternion(), w: new THREE.Vector3(), detach: SEQ.shatter, live: false, sleep: false };
});
// a few pieces pop off early with the bigger cracks
SEQ.cracks.forEach((c, ci) => {
  if (!c.chip) return;
  let best = null, bd = 9;
  shards.forEach((s) => {
    if (!s.surface || s.vol > 0.07 || s.detach < SEQ.shatter) return;
    const d = s.cen.distanceTo(c.o);
    if (d < bd) { bd = d; best = s; }
  });
  if (best && bd < 1.2) best.detach = c.t + 0.04;
});
const ribbonMat = new THREE.ShaderMaterial({
  uniforms: { uTime: U.time, uGlow: U.glow, uVis: U.vis },
  vertexShader: `attribute vec3 aSide; attribute float aAct, aV, aW; uniform float uTime; varying float vAge, vV, vW;
void main(){ float age = uTime - aAct; float g = smoothstep(0.0, 0.4, age);
  vec3 p = position + aSide * aV * (0.5 + 1.1 * g);
  vAge = age; vV = aV; vW = aW;
  gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.0); }`,
  fragmentShader: `uniform float uGlow, uVis; varying float vAge, vV, vW;
void main(){ if (vAge < 0.0) discard;
  float pr = max(1.0 - vV * vV, 0.0); float core = pr * pr * pr * pr * pr; float head = exp(-vAge * 4.5);
  vec3 c = vec3(0.42, 0.78, 1.0) * pr * (0.6 + uGlow * 0.7) + vec3(0.85, 0.96, 1.0) * core * (1.1 + uGlow * 0.5 + head * 7.0);
  gl_FragColor = vec4(c * vW * uVis, 1.0); }`,
  transparent: true, blending: THREE.AdditiveBlending, depthWrite: false,
  polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4,
});
const ribbons = new THREE.Mesh(PRISON.ribbon, ribbonMat); ribbons.frustumCulled = false; giant.add(ribbons);
const sheetMat = new THREE.ShaderMaterial({
  uniforms: { uTime: U.time, uGlow: U.glow, uVis: U.vis, tNoise: U.tNoise },
  vertexShader: `attribute float aAct; varying vec3 vW, vN; varying float vAct;
void main(){ vW = position; vN = normal; vAct = aAct; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
  fragmentShader: `precision highp sampler3D; uniform sampler3D tNoise; uniform float uTime, uGlow, uVis; varying vec3 vW, vN; varying float vAct;
void main(){ float age = uTime - vAct; if (age < 0.0) discard;
  vec3 Vd = normalize(cameraPosition - vW); float ndv = abs(dot(normalize(vN), Vd));
  float fres = pow(max(1.0 - ndv, 0.0), 2.5);
  float n = texture(tNoise, vW * 2.1).r;
  float on = smoothstep(0.0, 0.3, age);
  vec3 c = vec3(0.55, 0.83, 1.0) * (0.008 + 0.13 * fres) * (0.3 + n * 1.0) * on * (0.4 + uGlow * 0.18);
  c += vec3(0.75, 0.93, 1.0) * exp(-age * 4.0) * 0.14 * on;
  gl_FragColor = vec4(c * uVis, 1.0); }`,
  transparent: false, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide,
});
const sheets = new THREE.Mesh(PRISON.sheets, sheetMat); sheets.frustumCulled = false; giant.add(sheets);
// air bubbles frozen into the ice (seen through it, gone with the shatter)
const bubbles = (() => {
  const r = ICE.mulberry(41), P = [], A = [];
  const masses = PRISON.crystals.filter((c) => c.blob).slice(0, 7);
  let guard = 0;
  while (P.length / 3 < 900 && guard++ < 80000) {
    const p = V((r() - 0.5) * 3.6, r() * 4.5 - 0.2, (r() - 0.5) * 3.9);
    if (!masses.some((m) => ICE.insideCrystal(m, p, 0.05))) continue;
    P.push(p.x, p.y, p.z); A.push(r(), r());
    if (r() < 0.22) for (let k = 1; k < 6; k++) { P.push(p.x + (r() - 0.5) * 0.012, p.y + k * 0.03, p.z + (r() - 0.5) * 0.012); A.push(r() * 0.4, r()); }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3));
  g.setAttribute('aB', new THREE.Float32BufferAttribute(A, 2));
  const m = new THREE.ShaderMaterial({
    uniforms: { uScale: U.scale, uGS: U.gs, uVis: U.vis, uGlow: U.glow },
    vertexShader: `attribute vec2 aB; uniform float uScale, uGS; varying float vB;
void main(){ vec4 mv = modelViewMatrix * vec4(position, 1.0); vB = aB.y;
  gl_PointSize = clamp((0.005 + aB.x * aB.x * 0.022) * uGS * uScale / -mv.z, 1.0, 9.0);
  gl_Position = projectionMatrix * mv; }`,
    fragmentShader: `uniform float uVis, uGlow; varying float vB;
void main(){ float d = length(gl_PointCoord - 0.5) * 2.0; if (d > 1.0) discard;
  float rim = smoothstep(0.45, 0.95, d) * smoothstep(1.0, 0.85, d) + exp(-d * d * 18.0) * 0.6;
  gl_FragColor = vec4(vec3(0.72, 0.88, 1.0) * rim * (0.1 + 0.06 * vB) * (0.7 + uGlow * 0.15) * uVis, 1.0); }`,
    transparent: false, blending: THREE.AdditiveBlending, depthWrite: false,
  });
  const pts = new THREE.Points(g, m); pts.frustumCulled = false; giant.add(pts);
  return pts;
})();
// the frost heart: a pulse of light inside the ice
const heartSprite = new THREE.Sprite(new THREE.SpriteMaterial({
  map: glowTexture(128, [[0, 'rgba(255,255,255,1)'], [0.15, 'rgba(170,235,255,0.9)'], [0.5, 'rgba(60,160,255,0.22)'], [1, 'rgba(30,90,255,0)']]),
  blending: THREE.AdditiveBlending, transparent: false, depthWrite: false, toneMapped: false,
}));
heartSprite.scale.setScalar(0.001); giant.add(heartSprite);

// ---------------------------------------------------------------- shard physics (fixed steps in cinematic time)
const G = 10.2 / S, PSTEP = 1 / 120;
let physT = 0;
const camAtShatter = new THREE.Vector3();
function launchShard(s, early, rnd) {
  s.live = true;
  const dir = s.cen.clone().sub(BURST_C); const dist = dir.length(); dir.normalize();
  if (early) {
    s.v.copy(dir).multiplyScalar((0.8 + rnd() * 1.2) * KV).add(V(0, (0.6 + rnd()) * KV, 0));
    s.w.set(rnd() - 0.5, rnd() - 0.5, rnd() - 0.5).multiplyScalar(6);
    return;
  }
  const camDir = camAtShatter.clone().sub(BURST_C).setY(0).normalize();
  const dc = dir.dot(camDir);
  if (dc > 0.55) dir.addScaledVector(camDir, -(dc - 0.3)).normalize();
  const front = Math.max(0, V(dir.x, 0, dir.z).normalize().dot(V(0.1, 0, 1)));
  const massK = Math.pow(Math.max(s.vol, 0.004), -0.12);
  const sp = (4.2 + rnd() * 6.5) * (0.55 + 0.65 * Math.exp(-dist * 0.45)) * Math.min(massK, 1.9);
  s.v.copy(dir).multiplyScalar(sp * (1 - 0.45 * front) * KV * (s.cen.y < 0.9 ? 1.45 : 1));
  s.v.y += (1.6 + rnd() * 2.8 + (s.cen.y > 2.6 ? 1.4 : 0)) * KV;
  s.w.set(rnd() - 0.5, rnd() - 0.5, rnd() - 0.5).normalize().multiplyScalar((1.5 + rnd() * 8) / (0.6 + s.vol * 4));
}
function resetShards() {
  physT = 0; plantDone = false;
  shards.forEach((s) => { s.p.copy(s.cen); s.v.set(0, 0, 0); s.q.identity(); s.w.set(0, 0, 0); s.live = false; s.sleep = false; s.mesh.position.copy(s.cen); s.mesh.quaternion.identity(); });
}
const _h = new THREE.Vector3(), _dq = new THREE.Quaternion();
let plantDone = false;
function stepShards(tTarget) {
  while (physT + PSTEP <= tTarget) {
    physT += PSTEP;
    if (!plantDone && physT >= SEQ.plant) {
      plantDone = true;
      const r = ICE.mulberry(4242);
      for (const s of shards) {
        if (!s.live) continue;
        const d = V(s.p.x - KING.butt.x, 0, s.p.z - KING.butt.z); const dist = d.length(); d.normalize();
        const k = Math.max(0, 1 - dist / 5.5);
        if (k <= 0) continue;
        s.sleep = false;
        s.v.addScaledVector(d, (2.5 + r() * 3) * k * KV).add(V(0, (0.8 + r() * 1.6) * k * KV, 0));
        s.w.add(V(r() - 0.5, r() - 0.5, r() - 0.5).multiplyScalar(5 * k));
      }
    }
    for (const s of shards) {
      if (!s.live) {
        if (physT >= s.detach) { if (physT >= SEQ.shatter) camAtShatter.copy(camPath(SEQ.shatter).pos).multiplyScalar(1 / S); launchShard(s, s.detach < SEQ.shatter, ICE.mulberry(s.idx * 31 + 7)); }
        else continue;
      }
      if (s.sleep) continue;
      s.v.y -= G * PSTEP;
      s.v.multiplyScalar(1 - 0.08 * PSTEP);
      s.p.addScaledVector(s.v, PSTEP);
      const wl = s.w.length();
      if (wl > 1e-5) { _dq.setFromAxisAngle(_h.copy(s.w).multiplyScalar(1 / wl), wl * PSTEP); s.q.premultiply(_dq).normalize(); }
      const sc = shardMelt(s, physT);
      if (s.p.y < s.rad * sc + 0.02) {
        let minY = 9;
        for (const h of s.hull) { _h.copy(h).applyQuaternion(s.q); minY = Math.min(minY, _h.y * sc); }
        const low = s.p.y + minY;
        if (low < 0) {
          s.p.y -= low;
          if (s.v.y < 0) s.v.y *= -0.26;
          s.v.x *= 0.82; s.v.z *= 0.82; s.w.multiplyScalar(0.8);
          if (s.v.lengthSq() < 0.02 && s.w.lengthSq() < 0.05) { s.sleep = true; }
        }
      }
    }
  }
  for (const s of shards) { s.mesh.position.copy(s.p); s.mesh.quaternion.copy(s.q); s.melt = shardMelt(s, tTarget); }
}
// once the pieces have landed the debris sublimates: big slabs shrink most, small chips keep some size
function shardMelt(s, t) {
  if (!s.live) return 1;
  const m = smooth(SEQ.shatter + 1.6, SEQ.shatter + 4.6 + (s.idx % 7) * 0.25, t);
  return 1 - m * (s.vol > 0.08 ? 0.72 : 0.45);
}
function cullNearCamera() {
  for (const s of shards) {
    if (!s.live) { s.mesh.scale.setScalar(1); continue; }
    const d = _h.copy(s.mesh.position).multiplyScalar(S).distanceTo(camera.position) - s.rad * S;
    s.mesh.scale.setScalar(Math.max(0.0001, smooth(0.3, 2.2, d) * (s.melt ?? 1)));
  }
}

// ---------------------------------------------------------------- particles
const SNOW_N = 2400, DUST_N = 1600, SPARK_N = 5200;
function pointsMaterial(frag, vert, extra = {}) {
  return new THREE.ShaderMaterial({
    uniforms: { uTime: U.time, uScale: U.scale, uShatter: U.shatterT, uStage: U.stage, uGlow: U.glow, uFlash: U.flash, uGS: U.gs, uKV: U.kv, ...extra },
    vertexShader: vert, fragmentShader: frag, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
  });
}
{
  const r = ICE.mulberry(5), a = new Float32Array(SNOW_N * 4);
  for (let i = 0; i < a.length; i++) a[i] = r();
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(SNOW_N * 3), 3));
  g.setAttribute('aSeed', new THREE.BufferAttribute(a, 4));
  const snow = new THREE.Points(g, pointsMaterial(
    `uniform float uStage, uFlash; varying float vA;
void main(){ vec2 d = gl_PointCoord - 0.5; float r = length(d); float a = smoothstep(0.5, 0.0, r);
  gl_FragColor = vec4(vec3(0.75, 0.88, 1.0) * a * a * vA * (0.18 + uStage * 0.4 + uFlash * 2.0), 1.0); }`,
    `attribute vec4 aSeed; uniform float uTime, uScale, uShatter; varying float vA;
void main(){
  float fall = 0.28 + aSeed.w * 0.3;
  vec3 p = vec3(aSeed.x * 76.0 - 38.0, mod(aSeed.y * 26.0 - uTime * fall, 26.0), aSeed.z * 76.0 - 38.0);
  p.x += sin(uTime * 0.6 + aSeed.w * 40.0) * 0.35; p.z += cos(uTime * 0.45 + aSeed.x * 30.0) * 0.35;
  float st = uTime - uShatter;
  if (st > 0.0) { float r = length(p.xz); vec2 dir = p.xz / max(r, 0.01); float push = 16.0 * (1.0 - exp(-st * 1.6)) * exp(-r * 0.05); p.xz += dir * push; p.y += push * 0.15; }
  vec4 mv = modelViewMatrix * vec4(p, 1.0);
  float size = (0.018 + aSeed.w * 0.03);
  gl_PointSize = clamp(size * uScale / -mv.z, 0.0, 48.0);
  vA = smoothstep(0.0, 1.5, p.y) * smoothstep(70.0, 14.0, -mv.z) * smoothstep(0.3, 1.2, -mv.z);
  gl_Position = projectionMatrix * mv; }`));
  snow.frustumCulled = false; scene.add(snow);
}
{
  const r = ICE.mulberry(9), a = new Float32Array(DUST_N * 4);
  for (let i = 0; i < a.length; i++) a[i] = r();
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(DUST_N * 3), 3));
  g.setAttribute('aSeed', new THREE.BufferAttribute(a, 4));
  const dust = new THREE.Points(g, pointsMaterial(
    `uniform float uStage, uGlow, uFlash; varying float vA, vTw; varying vec3 vP;
void main(){ vec2 d = gl_PointCoord - 0.5; float r = length(d);
  float core = exp(-r * r * 90.0); float star = exp(-abs(d.x) * 38.0) * exp(-abs(d.y) * 5.0) + exp(-abs(d.y) * 38.0) * exp(-abs(d.x) * 5.0);
  vec3 gq = (vP - vec3(0.0, 3.6, 0.8)) / 2.55; float gl = uGlow / (1.0 + dot(gq, gq) * 0.35);
  vec3 c = vec3(0.75, 0.92, 1.0) * (core + star * 0.6) * vTw * vA * (0.4 + uStage * 1.4 + gl * 1.5 + uFlash * 4.0);
  gl_FragColor = vec4(c, 1.0); }`,
    `attribute vec4 aSeed; uniform float uTime, uScale, uShatter; varying float vA, vTw; varying vec3 vP;
void main(){
  float ang = aSeed.x * 6.2832 + uTime * (0.02 + aSeed.w * 0.03); float rad = 2.5 + pow(aSeed.y, 0.7) * 34.0;
  vec3 p = vec3(cos(ang) * rad, 0.05 + aSeed.z * aSeed.z * 2.2 + sin(uTime * 0.4 + aSeed.w * 20.0) * 0.08, sin(ang) * rad);
  float st = uTime - uShatter;
  if (st > 0.0) { float r = length(p.xz); vec2 dir = p.xz / max(r, 0.01); float push = 11.0 * (1.0 - exp(-st * 1.4)) * exp(-r * 0.06); p.xz += dir * push; }
  vec4 mv = modelViewMatrix * vec4(p, 1.0);
  gl_PointSize = clamp((0.05 + aSeed.w * 0.05) * uScale / -mv.z, 1.5, 28.0);
  vTw = pow(max(0.5 + 0.5 * sin(uTime * (2.0 + aSeed.w * 7.0) + aSeed.x * 90.0), 0.0), 10.0);
  vA = smoothstep(60.0, 10.0, -mv.z) * smoothstep(0.4, 1.5, -mv.z);
  vP = p;
  gl_Position = projectionMatrix * mv; }`));
  dust.frustumCulled = false; scene.add(dust);
}
{
  // shatter burst: analytic ballistic motion with drag (deterministic in time)
  const r = ICE.mulberry(13);
  const p0 = new Float32Array(SPARK_N * 3), v0 = new Float32Array(SPARK_N * 3), sd = new Float32Array(SPARK_N * 4);
  const main = PRISON.crystals[0];
  for (let i = 0; i < SPARK_N; i++) {
    let p;
    for (let k = 0; k < 50; k++) { p = V((r() - 0.5) * 2.6, r() * 4.2, (r() - 0.5) * 3); if (ICE.insideCrystal(main, p)) break; }
    const dir = p.clone().sub(BURST_C).normalize().add(V((r() - 0.5) * 0.5, r() * 0.35, (r() - 0.5) * 0.5)).normalize();
    const sp = 2 + Math.pow(r(), 2) * 16;
    p0.set([p.x, p.y, p.z], i * 3); v0.set([dir.x * sp, dir.y * sp + 1, dir.z * sp], i * 3);
    sd.set([1.2 + r() * 3.2, 0.012 + r() * 0.03, r(), 1.2 + r() * 2.5], i * 4);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(p0, 3));
  g.setAttribute('aV', new THREE.BufferAttribute(v0, 3));
  g.setAttribute('aS', new THREE.BufferAttribute(sd, 4));
  const sparks = new THREE.Points(g, pointsMaterial(
    `uniform float uStage, uFlash; varying float vA, vTw;
void main(){ vec2 d = gl_PointCoord - 0.5; float r = length(d);
  float core = exp(-r * r * 70.0); float star = exp(-abs(d.x) * 30.0) * exp(-abs(d.y) * 5.0) + exp(-abs(d.y) * 30.0) * exp(-abs(d.x) * 5.0);
  gl_FragColor = vec4(vec3(0.7, 0.9, 1.0) * (core * 1.4 + star * 0.5) * vA * vTw * (1.2 + uFlash * 3.0), 1.0); }`,
    `attribute vec3 aV; attribute vec4 aS; uniform float uTime, uScale, uShatter, uGS, uKV; varying float vA, vTw;
void main(){
  float t = uTime - uShatter;
  if (t <= 0.0) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); gl_PointSize = 0.0; vA = 0.0; return; }
  float k = aS.w; vec3 g = vec3(0.0, -2.6 / uGS, 0.0);
  float e = 1.0 - exp(-k * t);
  vec3 p = position + (aV * uKV - g / k) * e / k + g * t / k;
  p.y = max(p.y, 0.02);
  vec4 mv = modelViewMatrix * vec4(p, 1.0);
  gl_PointSize = clamp(aS.y * 1.8 * uScale / -mv.z, 1.0, 40.0);
  float life = clamp(1.0 - t / aS.x, 0.0, 1.0);
  vA = life * life * smoothstep(0.0, 0.03, t);
  vTw = 0.45 + 0.55 * pow(max(0.5 + 0.5 * sin(uTime * 23.0 * (0.5 + aS.z) + aS.z * 60.0), 0.0), 4.0);
  gl_Position = projectionMatrix * mv; }`));
  sparks.frustumCulled = false; giant.add(sparks);
}
// frost smoke: instanced billboards (crack puffs, shatter cloud, ground shock ring)
const smoke = (() => {
  const items = [];
  const r = ICE.mulberry(21);
  SEQ.cracks.forEach((c, ci) => {
    const n = ci === SEQ.cracks.length - 1 ? 0 : 7;
    for (let i = 0; i < n; i++) {
      const d = V(r() - 0.5, r() * 0.4 - 0.25, r() - 0.5).normalize();
      const out = c.o.clone().sub(V(0, c.o.y, 0)).normalize();
      items.push([c.o.x + out.x * 0.1, c.o.y, c.o.z + out.z * 0.1, out.x * 0.6 + d.x * 0.4, d.y * 0.3 - 0.15, out.z * 0.6 + d.z * 0.4, c.t + r() * 0.1, 2.2 + r() * 1.5, 0.15, 0.6 + r() * 0.5, r()]);
    }
  });
  for (let i = 0; i < 120; i++) {
    const a = r() * Math.PI * 2, y = 0.2 + Math.pow(r(), 1.5) * 3.6;
    const d = V(Math.cos(a), (y - 1.4) * 0.15, Math.sin(a) * 1.1).normalize();
    const p = d.clone().multiplyScalar(1.15).setY(y);
    const sp = 4 + r() * 8;
    items.push([p.x, p.y, p.z, d.x * sp, d.y * sp * 0.5 + 0.4, d.z * sp, SEQ.shatter + r() * 0.04, 1.8 + r() * 1.8, 0.4 + r() * 0.4, 1.4 + r() * 1.6, r()]);
  }
  for (let i = 0; i < 26; i++) {
    const a = (i / 26) * Math.PI * 2 + r() * 0.2;
    const d = V(Math.cos(a), 0, Math.sin(a));
    const b = KING.butt;
    items.push([b.x + d.x * 0.15, 0.12, b.z + d.z * 0.15, d.x * (2.5 + r() * 2), 0.25 + r() * 0.3, d.z * (2.5 + r() * 2), SEQ.plant + r() * 0.04, 1.6 + r() * 1.2, 0.18, 0.6 + r() * 0.45, r()]);
  }
  for (let i = 0; i < 70; i++) {
    const a = (i / 70) * Math.PI * 2 + r() * 0.08;
    const d = V(Math.cos(a), 0, Math.sin(a));
    items.push([d.x * 1.4, 0.25 + r() * 0.3, d.z * 1.4, d.x * (11 + r() * 4), 0.15, d.z * (11 + r() * 4), SEQ.shatter + 0.02, 2.6 + r() * 1.6, 0.7, 2.6 + r() * 1.5, r()]);
  }
  const base = new THREE.PlaneGeometry(1, 1);
  const g = new THREE.InstancedBufferGeometry();
  g.index = base.index; g.attributes.position = base.attributes.position; g.attributes.uv = base.attributes.uv;
  const O = new Float32Array(items.length * 3), Vv = new Float32Array(items.length * 3), P = new Float32Array(items.length * 4), Sd = new Float32Array(items.length);
  items.forEach((it, i) => { O.set(it.slice(0, 3), i * 3); Vv.set(it.slice(3, 6).map((v) => v * KV), i * 3); P.set(it.slice(6, 10), i * 4); Sd[i] = it[10]; });
  g.setAttribute('iO', new THREE.InstancedBufferAttribute(O, 3));
  g.setAttribute('iV', new THREE.InstancedBufferAttribute(Vv, 3));
  g.setAttribute('iP', new THREE.InstancedBufferAttribute(P, 4));
  g.setAttribute('iS', new THREE.InstancedBufferAttribute(Sd, 1));
  g.instanceCount = items.length;
  const m = new THREE.ShaderMaterial({
    uniforms: { uTime: U.time, tNoise: U.tNoise, uStage: U.stage, uGlow: U.glow, uFlash: U.flash, uGS: U.gs },
    vertexShader: `attribute vec3 iO, iV; attribute vec4 iP; attribute float iS; uniform float uTime, uGS; varying vec2 vUv; varying float vA, vS; varying vec3 vC;
void main(){
  float t = uTime - iP.x; float life = iP.y; float k = clamp(t / life, 0.0, 1.0);
  vec3 c = iO + iV * (1.0 - exp(-t * 2.4)) / 2.4 + vec3(0.0, 0.1, 0.0) * max(t, 0.0);
  c.y = max(c.y, 0.15);
  float size = mix(iP.z, iP.w, 1.0 - pow(1.0 - k, 2.5));
  vec4 mv = modelViewMatrix * vec4(c, 1.0);
  float a = iS * 6.2832 + t * 0.35 * (iS - 0.5);
  mv.xy += mat2(cos(a), -sin(a), sin(a), cos(a)) * position.xy * size * uGS;
  gl_Position = projectionMatrix * mv;
  vUv = position.xy + 0.5; vS = iS; vC = c;
  vA = (t < 0.0 || t > life) ? 0.0 : smoothstep(0.0, 0.06, k) * (1.0 - smoothstep(0.3, 1.0, k)) * smoothstep(0.5, 3.0, -mv.z);
}`,
    fragmentShader: `precision highp sampler3D; uniform sampler3D tNoise; uniform float uTime, uStage, uGlow, uFlash; varying vec2 vUv; varying float vA, vS; varying vec3 vC;
void main(){
  if (vA <= 0.001) discard;
  vec2 d = vUv - 0.5; float r = length(d) * 2.0;
  float n = texture(tNoise, vec3(vUv * 0.5 + vS * 7.0, uTime * 0.03 + vS)).r;
  float n2 = texture(tNoise, vec3(vUv * 1.3 + vS * 3.0, uTime * 0.05)).r;
  float a = smoothstep(1.0, 0.15, r + (n - 0.5) * 0.9) * (0.55 + n2 * 0.6) * vA;
  vec3 g = vC - vec3(0.0, 1.4, 0.3); float gl = uGlow / (1.0 + dot(g, g) * 0.6);
  vec3 col = vec3(0.30, 0.40, 0.52) * (0.16 + uStage * 0.42) + vec3(0.35, 0.7, 1.0) * (gl * 0.3 + uFlash * 1.2);
  gl_FragColor = vec4(col, a * 0.32);
}`,
    transparent: true, depthWrite: false,
  });
  const mesh = new THREE.Mesh(g, m); mesh.frustumCulled = false; giant.add(mesh);
  return mesh;
})();
// ice chips: small solid pieces, cheap instanced, analytic ballistic flight + landing
const chips = (() => {
  const r = ICE.mulberry(33);
  const list = [];
  SEQ.cracks.forEach((c, ci) => {
    const n = ci === SEQ.cracks.length - 1 ? 0 : Math.round(10 + c.s * 22);
    for (let i = 0; i < n; i++) {
      const out = V(c.o.x, 0, c.o.z).normalize();
      const v = out.multiplyScalar(0.6 + r() * 1.6).add(V((r() - 0.5) * 1.2, r() * 1.3, (r() - 0.5) * 1.2));
      list.push({ t0: c.t + r() * 0.08, p0: c.o.clone().add(V((r() - 0.5) * 0.15, (r() - 0.5) * 0.15, (r() - 0.5) * 0.15)), v, s: 0.012 + Math.pow(r(), 2) * 0.035 });
    }
  });
  for (let i = 0; i < 46; i++) {
    const a = r() * Math.PI * 2, up = 0.6 + r() * 1.4;
    list.push({ t0: SEQ.plant, p0: KING.butt.clone().add(V(0, 0.05, 0)), v: V(Math.cos(a) * (0.8 + r() * 2), up * 2.2, Math.sin(a) * (0.8 + r() * 2)), s: 0.01 + Math.pow(r(), 2) * 0.03 });
  }
  for (let i = 0; i < 420; i++) {
    const p = V((r() - 0.5) * 2.2, r() * 3.8, (r() - 0.5) * 2.6);
    const d = p.clone().sub(BURST_C).normalize();
    const sp = 3 + r() * 9;
    list.push({ t0: SEQ.shatter, p0: p, v: d.multiplyScalar(sp).add(V(0, 1.5 + r() * 2.5, 0)), s: 0.015 + Math.pow(r(), 2.5) * 0.07 });
  }
  list.forEach((c) => {
    c.v.multiplyScalar(KV);
    c.axis = V(r() - 0.5, r() - 0.5, r() - 0.5).normalize(); c.spin = 4 + r() * 14;
    const a = -0.5 * G, b = c.v.y, cc = c.p0.y - c.s;
    c.tl = (-b - Math.sqrt(Math.max(0, b * b - 4 * a * cc))) / (2 * a);
  });
  const geo = new THREE.IcosahedronGeometry(1, 0);
  const pos = geo.attributes.position;
  for (let i = 0; i < pos.count; i++) pos.setXYZ(i, pos.getX(i) * (0.6 + Math.abs(Math.sin(i * 7.1)) * 0.6), pos.getY(i) * 1.4, pos.getZ(i) * 0.7);
  geo.computeVertexNormals();
  const mat = new THREE.MeshPhysicalMaterial({ color: 0xcfeeff, roughness: 0.08, metalness: 0, clearcoat: 1, envMapIntensity: 2.2, emissive: 0x2a6f9a, emissiveIntensity: 0.25, flatShading: true });
  const mesh = new THREE.InstancedMesh(geo, mat, list.length);
  mesh.frustumCulled = false; mesh.castShadow = false;
  giant.add(mesh);
  const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), p = new THREE.Vector3(), sc = new THREE.Vector3();
  mesh.update = (t) => {
    list.forEach((c, i) => {
      const tt = t - c.t0;
      if (tt <= 0) { m4.makeScale(0, 0, 0); mesh.setMatrixAt(i, m4); return; }
      const tf = Math.min(tt, c.tl);
      p.copy(c.p0).addScaledVector(c.v, tf); p.y += -0.5 * G * tf * tf;
      if (tt > c.tl) { const sl = (1 - Math.exp(-(tt - c.tl) * 5)) / 5 * 0.25; p.x += c.v.x * sl; p.z += c.v.z * sl; p.y = c.s * 0.6; }
      q.setFromAxisAngle(c.axis, c.spin * tf);
      const melt = 1 - smooth(4.5, 7.5, tt);
      sc.setScalar(c.s * melt);
      m4.compose(p, q, sc); mesh.setMatrixAt(i, m4);
    });
    mesh.instanceMatrix.needsUpdate = true;
  };
  return mesh;
})();

// ---------------------------------------------------------------- camera choreography (time-parameterised Hermite spline)
const CAM = [
  [0.0, [2.5, 23, 47], [0, 1.5, 0], 30],
  [3.4, [-10, 9.5, 29], [0, 3.6, 0], 31],
  [6.6, [-7.2, 4.4, 18.5], [0, 4.3, 0.6], 32],
  [9.5, [-3.9, 2.6, 12.4], [0, 4.7, 0.9], 35],
  [10.0, [-3.4, 2.45, 11.3], [0, 4.9, 0.9], 35],
  [10.4, [-5.8, 1.9, 16.5], [0, 5.6, 0.3], 42],
  [12.3, [7.6, 3.4, 17.0], [-1.0, 4.8, 0.4], 40],
  [SEQ.end, [10.5, 2.6, 16.2], [-0.6, 4.6, 0.3], 38],
].map(([t, p, g, f]) => ({ t, p: V(...p), g: V(...g), f }));
function hermite(keys, t, prop) {
  const n = keys.length;
  if (t <= keys[0].t) return keys[0][prop].clone !== undefined ? keys[0][prop].clone() : keys[0][prop];
  if (t >= keys[n - 1].t) return keys[n - 1][prop].clone !== undefined ? keys[n - 1][prop].clone() : keys[n - 1][prop];
  let i = 0; while (keys[i + 1].t < t) i++;
  const k0 = keys[i], k1 = keys[i + 1], h = k1.t - k0.t, s = (t - k0.t) / h;
  const tan = (j) => {
    if (j === 0 || j === n - 1) return null;
    const a = keys[j - 1], b = keys[j + 1], dt = b.t - a.t;
    return a[prop].clone ? b[prop].clone().sub(a[prop]).multiplyScalar(1 / dt) : (b[prop] - a[prop]) / dt;
  };
  const m0 = tan(i), m1 = tan(i + 1);
  const h00 = 2 * s * s * s - 3 * s * s + 1, h10 = s * s * s - 2 * s * s + s, h01 = -2 * s * s * s + 3 * s * s, h11 = s * s * s - s * s;
  if (k0[prop].clone) {
    const out = k0[prop].clone().multiplyScalar(h00).addScaledVector(k1[prop], h01);
    if (m0) out.addScaledVector(m0, h10 * h); if (m1) out.addScaledVector(m1, h11 * h);
    return out;
  }
  return k0[prop] * h00 + k1[prop] * h01 + (m0 || 0) * h10 * h + (m1 || 0) * h11 * h;
}
// keep the composition on tall screens: widen the vertical field of view as the frame narrows
function fitFov(f) {
  const k = Math.pow(Math.max(1, 1.9 / camera.aspect), 0.62);
  return (2 * Math.atan(Math.tan((f * Math.PI) / 360) * k) * 180) / Math.PI;
}
function camPath(t) { return { pos: hermite(CAM, t, 'p'), tgt: hermite(CAM, t, 'g'), fov: hermite(CAM, t, 'f') }; }
function trauma(t) {
  let k = 0;
  for (const c of SEQ.cracks) if (t > c.t) k += c.s * 0.42 * Math.exp(-(t - c.t) * 4);
  if (t > SEQ.burst - 0.05) k += 0.25 * Math.exp(-(t - SEQ.burst) * 6);
  if (t > SEQ.shatter) k += 1.15 * Math.exp(-realSince(t - SEQ.shatter) * 0.9);
  if (t > SEQ.plant) k += 0.75 * Math.exp(-(t - SEQ.plant) * 4.5);
  if (t < SEQ.shatter) k += smooth(8.5, 9.8, t) * 0.12;
  return Math.min(1.3, k) * (REDUCED ? 0 : 1);
}

// ---------------------------------------------------------------- per-frame look (lights, uniforms, VFX levels)
function crackProgress(t) { let n = 0; SEQ.cracks.forEach((c) => { if (t >= c.t) n++; }); return n / SEQ.cracks.length; }
function heartbeat(t) {
  if (t < SEQ.heart) return 0;
  const rate = 0.95 - 0.5 * smooth(SEQ.heart, SEQ.shatter, t);
  const ph = ((t - SEQ.heart) / rate) % 1;
  return Math.exp(-ph * 9) + 0.55 * Math.exp(-Math.max(0, ph - 0.22) * 11) * (ph > 0.22 ? 1 : 0);
}
const _proj = new THREE.Vector3(), _hw = new THREE.Vector3();
function look(t, realT) {
  const pre = t < SEQ.shatter;
  const ds = t - SEQ.shatter;
  const prog = crackProgress(t);
  const beat = heartbeat(t);
  const gatherG = smooth(SEQ.gather, SEQ.shatter, t);
  const glow = pre ? 0.12 + smooth(SEQ.heart - 0.3, SEQ.heart + 0.6, t) * 0.25 + prog * 1.25 + beat * (0.35 + prog * 0.6) + gatherG * 2.6 : 0;
  U.time.value = t;
  U.glow.value = glow;
  U.vis.value = pre ? 1 : 0;
  const rs = realSince(ds);
  const flash = ds > 0 ? Math.exp(-rs * 7) : 0;
  U.flash.value = flash;
  const stageK = smooth(SEQ.shatter + 0.15, SEQ.shatter + 2.4, t);
  U.stage.value = 0.15 + stageK * 0.85;
  U.frostR.value = 14 * S * smooth(0.4, 6.5, t);
  U.shockR.value = ds > 0 ? 15 * S * (1 - Math.exp(-ds * 2.0)) : 0;
  const dp = t - SEQ.plant;
  U.plantC.value.set(KING.butt.x * S, KING.butt.z * S);
  U.plantR.value = dp > 0 ? 6.5 * (1 - Math.exp(-dp * 3.2)) : 0;
  U.plantI.value = dp > 0 ? 1.4 * Math.exp(-dp * 1.6) : 0; U.plantF.value = dp > 0 ? 1 : 0;
  U.shockI.value = ds > 0 ? 1.1 * Math.exp(-ds * 1.4) : 0;
  // fog
  const fu = fogPass.material.uniforms;
  fu.uSpread.value = 3 * S + 46 * (0.5 - 0.5 * Math.cos(Math.PI * clamp01(t / 5.2))) + 200 * smooth(5.2, 12, t);
  fu.uGlowCol.value.set(0.25, 0.62, 1.0).multiplyScalar((glow * 0.55 + flash * 3.5) * 1.6);
  const amb = 0.09 + stageK * 0.12 + flash * 0.18;
  fu.uAmb.value.set(amb * 0.52, amb * 0.82, amb * 1.25);
  fu.uHaze.value.set(0.016, 0.026, 0.038).multiplyScalar(1 + stageK * 1.3 + flash * 2);
  fu.uSkyK.value = 1;
  const sr = U.shockR.value;
  fu.uShock.value.set(sr, ds > 0 ? 1.5 * Math.exp(-ds * 0.9) : 0, ds > 0 ? sr * (1 - smooth(0.8, 5.5, ds)) : 0, 0);
  fu.uPlantR.value = U.plantR.value * 1.2; fu.uPlantI.value = U.plantI.value;
  fu.uTime.value = t;
  fu.uFrame.value = (fu.uFrame.value + 1) % 64;
  // lights
  heartLight.intensity = pre ? glow * 9 * S2 : 0;
  flashLight.intensity = flash * 140 * S2;
  hemi.intensity = 0.06 + stageK * 0.5;
  key.intensity = 0.12 + stageK * 2.3;
  rim.intensity = 0.5 + stageK * 2.8 + flash * 4;
  rim2.intensity = 0.25 + stageK * 1.3;
  fillLight.intensity = stageK * 5 * S2;
  // ignition of the armour's frost veins, spreading out from the heart
  let ir = 0;
  if (t > SEQ.heart) ir = 0.13 * smooth(SEQ.heart, SEQ.heart + 0.8, t);
  if (t > SEQ.cracks[0].t) ir += 0.3 * smooth(SEQ.cracks[0].t, SEQ.eyes, t);
  if (t > SEQ.eyes) ir += 3.6 * easeOutCubic((t - SEQ.eyes) / 1.8);
  U.ignR.value = ir;
  if (B.Spine2) { B.Spine2.getWorldPosition(U.ignC.value); U.ignC.value.y -= 0.05 * S; U.ignC.value.z += 0.12 * S; }
  U.emBoost.value = 1 + flash * 1.5 + (dp > 0 ? 1.6 * Math.exp(-dp * 3) : 0) + (pre ? beat * 0.35 : 0);
  // eyes: two flickers, then they catch
  let eye = 0;
  if (t > SEQ.eyes - 0.35) {
    const e = t - (SEQ.eyes - 0.35);
    const flick = (e < 0.08 ? 1 : 0) + (e > 0.16 && e < 0.21 ? 0.7 : 0);
    eye = Math.max(flick * 0.6, smooth(0.3, 0.55, e)) * (1 + 1.8 * Math.exp(-Math.max(0, e - 0.4) * 3));
  }
  eye *= 1 + flash * 2;
  if (eyeGroup.length) {
    eyeGroup[0].scale.setScalar(0.07 * eye + 0.0001); eyeGroup[1].scale.setScalar(0.07 * eye + 0.0001);
    eyeGroup[0].material.color.setScalar(1.6); eyeGroup[1].material.color.setScalar(1.6);
    eyeGroup[2].scale.set(0.62 * eye + 0.0001, 0.035 * eye + 0.0001, 1); eyeGroup[2].material.color.setScalar(0.9 * Math.min(eye, 1.6));
  }
  // frost heart sprite inside the ice
  if (B.Spine2) { B.Spine2.getWorldPosition(_hw); giant.worldToLocal(heartSprite.position.copy(_hw)); heartSprite.position.y -= 0.05; heartSprite.position.z += 0.3; }
  const hs = pre ? smooth(SEQ.heart - 0.2, SEQ.heart + 0.4, t) * (0.25 + beat * 0.35 + prog * 0.3 + gatherG * 0.9) : 0;
  heartSprite.scale.setScalar(hs + 0.0001);
  heartSprite.material.color.setScalar(1.2 + gatherG * 2);
  U.heart.value.copy(heartSprite.position);
  heartLight.position.copy(heartSprite.position).multiplyScalar(S);
  fu.uGlowPos.value.copy(heartLight.position);
  // exposure / lens
  renderer.toneMappingExposure = 1.0 + flash * 0.45 + gatherG * 0.12;
  bloom.strength = 0.5 + gatherG * 0.3 + flash * 0.9;
  const lu = lensPass.uniforms;
  lu.uTime.value = realT;
  lu.uFade.value = smooth(0, 1.6, t);
  lu.uFlash.value = (ds > 0 ? Math.exp(-rs * 16) * 0.8 : 0) * (REDUCED ? 0.3 : 1);
  lu.uCA.value = (REDUCED ? 0 : 1) * ((ds > 0 ? 0.012 * Math.exp(-rs * 1.6) : 0) + gatherG * 0.004 + trauma(t) * 0.004);
  lu.uZoom.value = REDUCED ? 0 : (ds > 0 ? 0.75 * Math.exp(-rs * 2.2) : gatherG * 0.18);
  _proj.copy(BURST_C).multiplyScalar(S).project(camera);
  lu.uCenter.value.set(_proj.x * 0.5 + 0.5, _proj.y * 0.5 + 0.5);
  if (DBG.nolens) { lu.uZoom.value = 0; lu.uCA.value = 0; lu.uFlash.value = 0; renderer.toneMappingExposure = 1; }
}

// ---------------------------------------------------------------- driver
let simT = 0, playing = false, finished = false, wall = 0;
const clock = new THREE.Clock(false);
function seek(t) {
  simT = t;
  resetShards();
  stepShards(t);
  CLOTH.reset();
}
function setCamera(t, realT) {
  if (finished && controls.enabled) return;
  const c = camPath(t);
  const k = trauma(t);
  const k2 = k * k;
  const nt = realT * 1.0;
  c.pos.x += sn(nt * 23, 1) * 0.09 * k2; c.pos.y += sn(nt * 27, 2) * 0.09 * k2; c.pos.z += sn(nt * 19, 3) * 0.07 * k2;
  camera.position.copy(c.pos);
  camera.fov = fitFov(c.fov); camera.updateProjectionMatrix();
  camera.lookAt(c.tgt);
  camera.rotateZ(sn(nt * 21, 4) * 0.02 * k2);
  controls.target.copy(c.tgt);
}
function frame(dt) {
  const t0 = simT;
  if (playing && !finished) {
    let rem = dt;
    while (rem > 1e-6) { const s = Math.min(rem, 1 / 240); simT += s * simSpeed(simT); rem -= s; }
    if (simT >= SEQ.end) { simT = SEQ.end; endIntro(); }
  } else if (finished) {
    simT += dt;
  }
  const dtCine = finished ? dt : simT - t0;            // the cloth lives in cinematic time (bullet time slows it too)
  wall += dt;
  stepShards(Math.min(simT, 60));
  if (ATK && !ATK.done) attackStep(dt);
  const atk = ATK && !ATK.done;                      // re-read: the step may have just finished the action and moved HOME
  if (atk) attackPose(); else if (IDLE_MODE) idlePose(wall); else poseAt(simT);
  clothFrame(simT, t0, dtCine);
  chips.update(simT);
  if (atk) attackCamera(wall); else setCamera(Math.min(simT, SEQ.end), wall);
  cullNearCamera();
  U.scale.value = rtSize.y / (2 * Math.tan((camera.fov * Math.PI) / 360));
  look(simT, wall);
  updateAttackFX(dt, wall);
  if (finished && !(ATK && !ATK.done)) controls.update();
  composer.render();
  updateUI();
}
// cloth state that follows the cinematic: frozen in the ice, blown open by the burst, then in the wind
function clothFrame(t, tPrev, dt) {
  const st = CLOTH.st;
  st.frozen = t < SEQ.shatter ? 1 : 1 - smooth(SEQ.shatter, SEQ.shatter + 0.1, t);
  st.wind = smooth(SEQ.shatter + 0.2, SEQ.shatter + 2.2, t);
  CLOTH.update(dt);
  if (tPrev < SEQ.shatter && t >= SEQ.shatter) CLOTH.impulse(BURST_C.clone().multiplyScalar(S).add(V(0, 0, 1.2)), 16, 16 * S, 0.25);
  if (tPrev < SEQ.plant && t >= SEQ.plant) CLOTH.impulse(KING.butt.clone().multiplyScalar(S), 5, 9 * S, 0.5);
  if (dt > 0 && tPrev < SEQ.shatter && t >= SEQ.shatter) SHOCK.spawn(BURST_C.clone().multiplyScalar(S), 46, 70, 1.5, false, 4.5);
  if (dt > 0 && tPrev < SEQ.plant && t >= SEQ.plant) { const b = KING.butt.clone().multiplyScalar(S); SHOCK.spawn(b, 34, 26, 0.8); FLARE.spawn(b.clone().setY(0.5), 5, 0.7, 0.14); PILLAR.spawn(b, 16, 1.5);
    SPIKES.ring(b, 1.25, 7, 1.7, { lean: 0.55, life: 4.2, skip: (a) => Math.abs(Math.atan2(Math.sin(a - 1.9), Math.cos(a - 1.9))) < 0.7 }); }
}
function endIntro() {
  if (finished) return;
  finished = true;
  const c = camPath(SEQ.end);
  camera.position.copy(c.pos); controls.target.copy(c.tgt); camera.fov = fitFov(c.fov); camera.updateProjectionMatrix();
  controls.enabled = true; controls.update();
  if (window.matchMedia && window.matchMedia('(pointer: coarse)').matches) $('hint').textContent = '드래그해서 둘러보기 · 두 손가락으로 확대';
  $('hint').hidden = false;
  $('btnSkip').disabled = true;
  syncAttackButtons();
}
function startIntro(from = 0) {
  finished = false; controls.enabled = false; playing = true;
  resetCombat(); CLOTH.reset();
  $('hint').hidden = true; $('btnSkip').disabled = false;
  seek(from);
}

function resetCombat() {
  if (typeof ATK === 'undefined') return;
  ATK = null; IDLE_MODE = false; ATK_UI.busy = false;
  RUBBLE.t0 = -1; shards.forEach((s) => { s.mesh.visible = true; }); chips.visible = true;
  HOME.pos.set(0, 0, 0); HOME.yaw = 0;
  if (model) { model.position.set(0, 0, 0); model.rotation.set(0, 0, 0); }
  DUMMY.g.visible = false; DUMMY.frost = 0;
  PUFF.clear(); SPARK.clear(); DEBRIS.clear(); SHARDS.clear();
  Object.assign(COLD, { eye: 0, haze: 0, dim: 0, blastT0: -99, frost: 0, tint: 0, steam: 0, crackle: 0, gather: 0 }); BOLTS.clear(); lensPass.uniforms.uHzK.value = 0;
  SPIKES.clear(); FLARE.clear(); SHOCK.clear(); DOME.clear(); PILLAR.clear(); WAVE.clear(); smearPass.enabled = false;
  DMG.forEach((d) => d.el.remove()); DMG.length = 0;
  syncAttackButtons();
}

// ---------------------------------------------------------------- UI
function fmt(t) { const s = Math.max(0, t); return `${String(Math.floor(s / 60)).padStart(2, '0')}:${(s % 60).toFixed(1).padStart(4, '0')}`; }
let lastPhase = -1;
function updateUI() {
  if (TEST) return;
  if (ATK && !ATK.done) { $('hudTime').textContent = fmt(ATK.t); return; }
  const t = Math.min(simT, SEQ.end);
  $('progFill').style.width = ((t / SEQ.end) * 100).toFixed(2) + '%';
  let ph = 0; PHASES.forEach((p, i) => { if (t >= p.t) ph = i; });
  if (ph !== lastPhase) {
    lastPhase = ph;
    $('hudPhase').textContent = PHASES[ph].name;
    document.querySelectorAll('.phase').forEach((el, i) => el.classList.toggle('on', i === ph));
  }
  $('hudTime').textContent = fmt(t) + (simSpeed(t) < 0.9 ? ' · 슬로모션' : '');
}
function buildPhaseBar() {
  const bar = $('phases');
  PHASES.forEach((p, i) => {
    const end = i + 1 < PHASES.length ? PHASES[i + 1].t : SEQ.end;
    const el = document.createElement('div');
    el.className = 'phase'; el.style.flexGrow = String(end - p.t);
    el.innerHTML = `<span>${p.name}</span>`;
    bar.appendChild(el);
  });
}
if (!TEST) {
  buildPhaseBar();
  $('btnReplay').addEventListener('click', () => startIntro(0));
  $('btnSkip').addEventListener('click', () => { seek(SEQ.end); endIntro(); });
}

// ---------------------------------------------------------------- boot
async function boot() {
  const setLoad = (p, msg) => { if (TEST) return; $('loadBar').style.width = Math.round(p * 100) + '%'; if (msg) $('loadText').textContent = msg; };
  setLoad(0.1, '봉인된 군주를 불러오는 중…');
  await new Promise((r) => setTimeout(r, 30));
  const bytes = base64Bytes($('hv-glb').textContent);
  setLoad(0.35);
  const gltf = await new Promise((res, rej) => loader.parse(bytes.buffer, '', res, rej));
  const axeBytes = base64Bytes($('hv-axe').textContent);
  const axeGltf = await new Promise((res, rej) => loader.parse(axeBytes.buffer, '', res, rej));
  setLoad(0.7, '얼음 결정을 맞추는 중…');
  setupModel(gltf, axeGltf);
  poseAt(0); look(0, 0); setCamera(0, 0);
  // compile every material up front (hidden combat props and the post-fog FX layer included) so nothing stalls mid-motion
  warmupFX(true);
  try { await renderer.compileAsync(scene, camera); await renderer.compileAsync(fxScene, camera); } catch (e) { renderer.compile(scene, camera); renderer.compile(fxScene, camera); }
  warmupFX(false);
  setLoad(1);
  $('loading').hidden = true;
  window.__hvReady = true;
  if (TEST) return;
  startIntro(0);
  clock.start();
  let acc = 0, frames = 0, tuned = false;
  const tick = () => {
    const dt = Math.min(clock.getDelta(), 1 / 20);
    if (!document.hidden) frame(dt);
    if (!tuned) {
      frames++; acc += dt;
      if (frames % 60 === 0) {
        const ms = (acc / 60) * 1000;
        acc = 0;
        if (ms > 24 && QUALITY.pr > 0.8) {
          QUALITY.pr = Math.max(0.75, QUALITY.pr * 0.75);
          QUALITY.steps = Math.max(22, QUALITY.steps - 8);
          fogPass.material.uniforms.uSteps.value = QUALITY.steps;
          resize();
        } else if (frames >= 180) tuned = true;
      }
    }
    requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
}
boot().catch((err) => {
  window.__hvError = String(err && err.stack ? err.stack : err);
  if (!TEST) $('loadText').textContent = '장면을 불러오지 못했습니다: ' + (err && err.message ? err.message : err);
});
// debug cameras for still frames: explicit { p, g, f } or a named view that follows the boss ({ view: 'side', dist, f })
function dbgCam(cam) {
  if (!cam) return;
  if (cam.view) {
    const c = model.getWorldPosition(new THREE.Vector3()); c.y = cam.y ?? 4.2;
    const d = { side: [-1, 0.12, 0.15], sideR: [1, 0.12, 0.15], front: [0.1, 0.1, 1], back: [0.2, 0.25, -1], '3q': [-0.75, 0.25, 0.8], '3qb': [0.8, 0.3, -0.8], top: [0, 1, 0.05] }[cam.view] || [0, 0, 1];
    camera.position.copy(c).addScaledVector(V(...d).normalize().applyAxisAngle(AX.y, HOME.yaw), cam.dist || 26);
    camera.fov = cam.f || 36; camera.updateProjectionMatrix(); camera.lookAt(c);
  } else { camera.position.set(...cam.p); camera.lookAt(...cam.g); if (cam.f) { camera.fov = cam.f; camera.updateProjectionMatrix(); } }
}
// deterministic still frames for checks: __hv.shot(t)
window.__hv = {
  shot(t, cam) { simT = t; finished = false; playing = false; resetShards(); stepShards(t);
    // the cloth has history: replay the pose from a little earlier so it arrives at t in motion
    { CLOTH.reset(); const from = t <= SEQ.shatter ? t : Math.max(SEQ.shatter - 1 / 60, t - 4), n = Math.round((t - from) * 60); let tp = from;
      for (let i = 0; i <= n; i++) { const ti = from + (t - from) * (n ? i / n : 1); poseAt(ti); clothFrame(ti, tp, i ? ti - tp : 0); tp = ti; } }
    poseAt(t); CLOTH.update(0); chips.update(t); setCamera(Math.min(t, SEQ.end), t);
    dbgCam(cam);
    cullNearCamera();
    U.scale.value = rtSize.y / (2 * Math.tan((camera.fov * Math.PI) / 360));
    look(t, t); composer.render(); return true; },
  stats: () => PRISON.stats,
  bodyRadii() {
    // distance of armour vertices from their dominant torso bone segment, GUARD pose (world metres)
    applyPose('GUARD'); giant.updateMatrixWorld(true);
    const segs = { Hips: ['Hips', 'Spine'], Spine: ['Spine', 'Spine1'], Spine1: ['Spine1', 'Spine2'], Spine2: ['Spine2', 'Neck'], Neck: ['Neck', 'Head'], Head: ['Head', null] };
    const out = {}; const acc = {};
    model.traverse((o) => {
      if (!o.isSkinnedMesh || !/Armor/.test(o.material.name)) return;
      const si = o.geometry.attributes.skinIndex, sw = o.geometry.attributes.skinWeight, v = new THREE.Vector3();
      for (let i = 0; i < si.count; i += 3) {
        let best = -1, bw = 0; const J = [si.getX(i), si.getY(i), si.getZ(i), si.getW(i)], W = [sw.getX(i), sw.getY(i), sw.getZ(i), sw.getW(i)];
        for (let k = 0; k < 4; k++) if (W[k] > bw) { bw = W[k]; best = J[k]; }
        const name = o.skeleton.bones[best].name; if (!segs[name]) continue;
        o.getVertexPosition(i, v); v.applyMatrix4(o.matrixWorld);
        const a = B[segs[name][0]].getWorldPosition(new THREE.Vector3()), b = segs[name][1] ? B[segs[name][1]].getWorldPosition(new THREE.Vector3()) : a.clone();
        const ab = b.clone().sub(a), t = ab.lengthSq() > 1e-8 ? THREE.MathUtils.clamp(v.clone().sub(a).dot(ab) / ab.lengthSq(), 0, 1) : 0;
        const q = v.clone().sub(a.clone().addScaledVector(ab, t));
        (acc[name] = acc[name] || []).push(q.length()); (acc[name + '.x'] = acc[name + '.x'] || []).push(Math.abs(q.x)); (acc[name + '.zf'] = acc[name + '.zf'] || []).push(q.z); 
      }
    });
    for (const k in acc) { const d = acc[k].sort((x, y) => x - y); out[k] = { n: d.length, p05: +d[Math.floor(d.length * 0.05)].toFixed(2), p50: +d[d.length >> 1].toFixed(2), p80: +d[Math.floor(d.length * 0.8)].toFixed(2), p95: +d[Math.floor(d.length * 0.95)].toFixed(2) }; }
    return out;
  },
  armAt(id, ts) {
    // model-space (boss frame, model units) right shoulder / elbow / hand and blade tip at given times of an action
    if (!finished) { seek(SEQ.end); finished = true; playing = false; simT = SEQ.end + 0.5; }
    const A = getActions(), def = A[id], out = [];
    for (const t of ts) {
      ATK = { def, t, real: t, fired: new Set(), done: false, trauma: 0 };
      const P = evalParams(def.tr, t); const arc = def.rootArc && def.rootArc(t); if (arc) P.root = arc;
      solveRig(P, t); giant.updateMatrixWorld(true);
      const L = (o) => model.worldToLocal(o.getWorldPosition(new THREE.Vector3())).toArray().map((v) => +v.toFixed(3));
      const w = { O: B.Weapon.getWorldPosition(new THREE.Vector3()), Q: B.Weapon.getWorldQuaternion(new THREE.Quaternion()) };
      const tip = model.worldToLocal(AXE_PTS.tip.clone().multiplyScalar(WS * S).applyQuaternion(w.Q).add(w.O)).toArray().map((v) => +v.toFixed(3));
      const tipW = AXE_PTS.tip.clone().multiplyScalar(WS * S).applyQuaternion(w.Q).add(w.O).toArray().map((v) => +v.toFixed(2));
      out.push({ t, sh: L(B.RightArm), el: L(B.RightForeArm), hand: L(B.RightHand), lsh: L(B.LeftArm), lel: L(B.LeftForeArm), lhand: L(B.LeftHand), sp2: L(B.Spine2), neck: L(B.Neck), hips: L(B.Hips), head: L(B.Head), tip, tipW, rhP: P.rh.map((v) => +v.toFixed(3)), root: model.position.toArray().map((v) => +v.toFixed(3)) });
    }
    ATK = null;
    return out;
  },
  bladePath(id, dt = 1 / 60) {
    if (!finished) { seek(SEQ.end); finished = true; playing = false; simT = SEQ.end + 0.5; }
    ATK = null; poseAt(simT); giant.updateMatrixWorld(true); startAttack(id);
    const out = [], r = (v) => v.toArray().map((x) => +x.toFixed(3));
    const W = (b) => b.getWorldPosition(new THREE.Vector3());
    while (ATK && !ATK.done) {
      FXT.value += dt; attackStep(dt); if (ATK.done) break; attackPose(); giant.updateMatrixWorld(true);   // FX clock runs as in playback (the elbow pole limiter reads it)
      const w = { O: B.Weapon.getWorldPosition(new THREE.Vector3()), Q: B.Weapon.getWorldQuaternion(new THREE.Quaternion()) };
      const pt = (l) => l.clone().multiplyScalar(WS * S).applyQuaternion(w.Q).add(w.O);
      out.push({ t: +ATK.t.toFixed(3), tw: Object.fromEntries(TWIST_NAMES.filter((k) => B[k]).map((k) => [k.replace('Left', 'L').replace('Right', 'R'), Math.round(2 * Math.atan2(B[k].quaternion.y, B[k].quaternion.w) * 57.3)])), tip: r(pt(AXE_PTS.tip)), inner: r(pt(AXE_PTS.inner)), back: r(pt(AXE_PTS.back)), butt: r(pt(AXE_PTS.butt)), head_: r(pt(AXE_PTS.head)), rh: r(W(B.RightHand)), lh: r(W(B.LeftHand)), re: r(W(B.RightForeArm)), le: r(W(B.LeftForeArm)), rs: r(W(B.RightArm)), ls: r(W(B.LeftArm)),
        hips: r(W(B.Hips)), sp0: r(W(B.Spine)), sp1: r(W(B.Spine1)), sp2: r(W(B.Spine2)), neck: r(W(B.Neck)), head: r(W(B.Head)), lk: r(W(B.LeftLeg)), rk: r(W(B.RightLeg)), lup: r(W(B.LeftUpLeg)), rup: r(W(B.RightUpLeg)) });
      updateAttackFX(dt, ATK.real);
    }
    return out;
  },
  state() { const r = (v) => v.toArray().map((x) => +x.toFixed(2)); return { cam: r(camera.position), tgt: r(controls.target), fov: camera.fov, model: r(model.getWorldPosition(new THREE.Vector3())), home: [HOME.pos.x, HOME.pos.z, HOME.yaw].map((x) => +x.toFixed(2)), dummy: r(DUMMY.g.position), atk: ATK ? [ATK.id, ATK.done] : null }; },
  attack(id, t, cam) {
    if (!finished) { seek(SEQ.end); finished = true; playing = false; simT = SEQ.end + 0.5; }
    if (!ATK || ATK.done || ATK.id !== id || ATK.t > t) {
      ATK = null; resetCombat(); poseAt(simT); giant.updateMatrixWorld(true);
      CLOTH.st.frozen = 0; CLOTH.st.wind = 1; CLOTH.settle(240);
      startAttack(id);
    }
    const dt = 1 / 60;
    while (ATK && !ATK.done && ATK.t < t - 1e-6) { attackStep(dt); if (ATK.done) break; attackPose(); CLOTH.update(dt); updateAttackFX(dt, ATK.real); }
    if (ATK && !ATK.done) attackPose(); else idlePose(wall);
    CLOTH.update(0);
    if (ATK && !ATK.done) attackCamera(ATK.real);
    dbgCam(cam);
    U.scale.value = rtSize.y / (2 * Math.tan((camera.fov * Math.PI) / 360));
    look(simT, simT); updateAttackFX(0, ATK ? ATK.real : 0); composer.render(); return ATK ? +ATK.t.toFixed(3) : -1;
  },
  // the standing idle after t seconds (solver stance + cloth), for stills
  idle(t, cam) {
    if (!finished) { seek(SEQ.end); finished = true; playing = false; simT = SEQ.end + 0.5; }
    ATK = null; resetCombat(); IDLE_MODE = true; wall = 0; RUBBLE.t0 = FXT.value - 5;
    CLOTH.st.frozen = 0; CLOTH.st.wind = 1; idlePose(0); CLOTH.settle(240);
    const dt = 1 / 60; for (let i = 0; i < Math.round(t * 60); i++) { wall += dt; simT += dt; idlePose(wall); CLOTH.update(dt); updateAttackFX(dt, wall); }
    idlePose(wall); CLOTH.update(0);
    setCamera(SEQ.end, wall); dbgCam(cam);
    U.scale.value = rtSize.y / (2 * Math.tan((camera.fov * Math.PI) / 360));
    look(simT, simT); updateAttackFX(0, wall); composer.render(); return true;
  },
  cloth: () => CLOTH.dump(),
  // anything not finite in the rig, the camera or the shared uniforms (a single NaN pixel blacks out the bloom chain)
  nan() {
    const bad = []; const chk = (name, v) => { const arr = typeof v === 'number' ? [v] : v && v.toArray ? v.toArray() : v && v.elements ? v.elements : null; if (arr && arr.some((x) => !Number.isFinite(x))) bad.push(name); };
    scene.updateMatrixWorld(true);
    bones.forEach((b) => { chk('bone ' + b.name, b.matrixWorld); });
    chk('camera', camera.matrixWorld); chk('camera.proj', camera.projectionMatrix);
    for (const [k, u] of Object.entries(U)) chk('U.' + k, u.value);
    for (const [k, u] of Object.entries(lensPass.uniforms)) { if (Array.isArray(u.value)) u.value.forEach((v, i) => chk('lens.' + k + i, v)); else chk('lens.' + k, u.value); }
    for (const [k, u] of Object.entries(fogPass.material.uniforms)) chk('fog.' + k, u.value);
    scene.traverse((o) => { if (o.isLight) { chk('light ' + o.type, o.matrixWorld); chk('lightI ' + o.type, o.intensity); } });
    return bad;
  },
  // a raw library pose, for looking at the key poses
  pose(name, cam) { simT = SEQ.end; finished = false; playing = false; applyPose(name); model.position.set(0, 0, 0); model.rotation.set(0, 0, 0); CLOTH.st.frozen = 1; CLOTH.reset(); CLOTH.update(0);
    setCamera(SEQ.end, 0); dbgCam(cam); U.scale.value = rtSize.y / (2 * Math.tan((camera.fov * Math.PI) / 360)); look(SEQ.end, SEQ.end); composer.render(); return true; },
  bones: () => bones.length,
  probe() {
    applyPose('GUARD'); giant.updateMatrixWorld(true);
    const w = (b) => b.getWorldPosition(new THREE.Vector3()).multiplyScalar(1 / S).toArray().map((v) => +v.toFixed(3));
    const kq = kingAxeQuat(); const hq = kq.clone().multiply(WEAPON_Q0.clone().invert());
    return { gripGuard: GRIP.GUARD.p.toArray().map((v) => +v.toFixed(3)), RArm: w(B.RightArm), LArm: w(B.LeftArm), RHand: w(B.RightHand), LHand: w(B.LeftHand),
      hips: w(B.Hips), head: w(B.Head), spine2: w(B.Spine2), king: kingHand(hq, KING.slide, WEAPON_P0).multiplyScalar(1 / S).toArray().map((v) => +v.toFixed(3)),
      wp0: WEAPON_P0.toArray().map((v) => +v.toFixed(3)), footY: +(FOOT.GUARD.lp.y / S).toFixed(3), lf: FOOT.GUARD.lp.clone().multiplyScalar(1 / S).toArray().map((v) => +v.toFixed(3)), rf: FOOT.GUARD.rp.clone().multiplyScalar(1 / S).toArray().map((v) => +v.toFixed(3)),
      upper: B.RightArm.position.length() , fore: B.RightForeArm.position.length(), hand: B.RightHand.position.length() };
  },
  dbg(o) {
    if ('nolens' in o) DBG.nolens = o.nolens;
    if ('notwist' in o) DBG.notwist = o.notwist;
    if ('noclear' in o) DBG.noclear = o.noclear;
    if ('rdt' in o) { ribbonMat.depthTest = o.rdt; ribbonMat.needsUpdate = true; }
    if ('rorder' in o) ribbons.renderOrder = o.rorder;
    if ('fog' in o) fogPass.enabled = o.fog;
    if ('bloom' in o) bloom.enabled = o.bloom;
    if ('lens' in o) lensPass.uniforms.uGrain.value = o.lens ? 0.035 : 0;
    if ('eyes' in o) eyeGroup.forEach((e) => { e.visible = o.eyes; });
    if ('heart' in o) heartSprite.visible = o.heart;
    if ('ice' in o) iceGroup.visible = o.ice;
    if ('fx' in o) { smoke.visible = o.fx; chips.visible = o.fx; }
    if ('model' in o) model.visible = o.model;
    if ('cracks' in o) { ribbons.visible = o.cracks; sheets.visible = o.cracks; }
    return true;
  },
};

// ================================================================ attacks: procedural rig solver, four actions, combat FX
// Everything here is authored from scratch: no clip data. A pose is a handful of parameters (axe placement as
// hand position + swing angles, feet, hips, spine, gaze); the solver turns them into the skeleton with IK.
// Spaces: "model" = the boss's own frame (moves/turns with root motion), "home" = where the action started.
// Units: model units (x S = metres). The boss faces +Z in his own frame; his right hand is on -X.

// ---------------------------------------------------------------- small math
const R2D = 180 / Math.PI;
const mix = (a, b, t) => a + (b - a) * t;
const v3 = (a) => new THREE.Vector3(a[0], a[1], a[2]);
const qAxis = (ax, deg) => new THREE.Quaternion().setFromAxisAngle(ax, deg * D2R);
// axe orientation from swing angles: psi = heading (0 = forward, +90 = boss's left), eps = elevation (90 = up,
// >90 tips backwards over the head), rho = roll of the blade edge around the shaft (0 = edge "up" along +eps).
function axeBasis(psi, eps, rho) {
  const p = psi * D2R, e = eps * D2R, r = rho * D2R;
  const dir = V(Math.sin(p) * Math.cos(e), Math.sin(e), Math.cos(p) * Math.cos(e));
  const up = V(-Math.sin(p) * Math.sin(e), Math.cos(e), -Math.cos(p) * Math.sin(e));
  const side = new THREE.Vector3().crossVectors(dir, up);
  const edge = up.clone().multiplyScalar(Math.cos(r)).addScaledVector(side, Math.sin(r)).normalize();
  return { dir, edge };
}
function axeAngles(dir, edge) {
  const eps = Math.asin(THREE.MathUtils.clamp(dir.y, -1, 1)) * R2D;
  const psi = Math.atan2(dir.x, dir.z) * R2D;
  const b = axeBasis(psi, eps, 0);
  const side = new THREE.Vector3().crossVectors(b.dir, b.edge);
  return [psi, eps, Math.atan2(edge.dot(side), edge.dot(b.edge)) * R2D];
}
function quatFromAxe(dir, edge) {
  const z = edge.clone().addScaledVector(dir, -edge.dot(dir)).normalize();
  const x = new THREE.Vector3().crossVectors(dir, z);
  return new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, dir, z));
}

// ---------------------------------------------------------------- keyframe tracks (non-uniform Catmull-Rom / Hermite)
// keys: [{ t, v:[...], mode }]  mode 'stop' = zero tangent, 'hit' = arrive fast and stop dead
class Track {
  constructor(keys) {
    this.k = keys;
    const n = keys.length, dim = keys[0].v.length;
    this.mi = []; this.mo = [];
    for (let i = 0; i < n; i++) {
      const m = new Array(dim).fill(0);
      if (i > 0 && i < n - 1) for (let d = 0; d < dim; d++) m[d] = (keys[i + 1].v[d] - keys[i - 1].v[d]) / (keys[i + 1].t - keys[i - 1].t);
      let mi = m.slice(), mo = m.slice();
      if (keys[i].mode === 'stop') { mi.fill(0); mo.fill(0); }
      if (keys[i].mode === 'hit' && i > 0) { for (let d = 0; d < dim; d++) mi[d] = 1.7 * (keys[i].v[d] - keys[i - 1].v[d]) / (keys[i].t - keys[i - 1].t); mo.fill(0); }
      if (keys[i].mode === 'flow' && i > 0) { mo.fill(0); }
      if (keys[i].mode === 'start') { mi.fill(0); }
      this.mi.push(mi); this.mo.push(mo);
    }
  }
  eval(t, out) {
    const k = this.k, n = k.length;
    if (t <= k[0].t) { for (let d = 0; d < out.length; d++) out[d] = k[0].v[d]; return out; }
    if (t >= k[n - 1].t) { for (let d = 0; d < out.length; d++) out[d] = k[n - 1].v[d]; return out; }
    let i = 0; while (k[i + 1].t < t) i++;
    const h = k[i + 1].t - k[i].t, s = (t - k[i].t) / h, s2 = s * s, s3 = s2 * s;
    const h00 = 2 * s3 - 3 * s2 + 1, h10 = s3 - 2 * s2 + s, h01 = -2 * s3 + 3 * s2, h11 = s3 - s2;
    for (let d = 0; d < out.length; d++) out[d] = h00 * k[i].v[d] + h10 * h * this.mo[i][d] + h01 * k[i + 1].v[d] + h11 * h * this.mi[i + 1][d];
    return out;
  }
}
const FIELDS = { root: 3, ry: 1, hp: 3, hr: 3, sp: 3, nk: 2, lf: 4, rf: 4, lfa: 4, rfa: 4, air: 1, ad: 3, ae: 3, aw: 1, rh: 3, wa: 3, sl: 1, lw: 1, ld: 1, lh: 3, per: 3, pel: 3, fg: 2 };
const SP_LAG = [0.012, 0.03, 0.048, 0.066];           // spine joints, bottom to top
// group time offsets give overlapping action: the axe leads, the spine follows, the head trails
const LAG = { sp: 0.035, nk: 0.07, hr: 0.02 };
// Each field gets a key only where it is actually given, so it flows through the keys that only move something else
// (no stop-and-go). Planted feet and the airborne flag hold their value until changed. A key's mode applies to that key
// only. Angles (turn, foot yaw) take the short way from one key to the next.
const HOLD_FIELDS = new Set(['lf', 'rf', 'lfa', 'rfa', 'air']);
const ANGLE_IDX = { ry: [0], lf: [2], rf: [2], lfa: [2], rfa: [2] };
function buildTracks(keys) {
  const tr = {};
  for (const f in FIELDS) {
    const ks = []; let last = null;
    keys.forEach((k, i) => {
      const has = k[f] !== undefined;
      if (has) last = (Array.isArray(k[f]) ? k[f] : [k[f]]).slice(0, FIELDS[f]);
      if (!last) return;
      if (!(has || HOLD_FIELDS.has(f) || i === keys.length - 1 || k.mode === 'stop')) return;
      const v = last.slice();
      if (ANGLE_IDX[f] && ks.length) for (const j of ANGLE_IDX[f]) { const pv = ks[ks.length - 1].v[j]; while (v[j] - pv > 180) v[j] -= 360; while (v[j] - pv < -180) v[j] += 360; }
      ks.push({ t: k.t, v, mode: (k.modes && k.modes[f]) || k.mode });
    });
    tr[f] = new Track(ks);
  }
  return tr;
}
const PARAM = {};
for (const f in FIELDS) PARAM[f] = new Array(FIELDS[f]).fill(0);
function evalParams(tr, t, out = PARAM) {
  for (const f in FIELDS) tr[f].eval(Math.max(0, t - (LAG[f] || 0)), out[f]);
  return out;
}

// ---------------------------------------------------------------- rig solver
const HOME = { pos: V(0, 0, 0), yaw: 0 };              // in giant (model-unit) space
let ATK = null;                                       // running action state
const _m4 = new THREE.Matrix4(), _qa = new THREE.Quaternion(), _qb = new THREE.Quaternion();
let GUARD_IDX = null;
let LEG_REACH = 0;
let TORSO_YAW = null;
function bodyAxis(a) { return a.clone().applyQuaternion(model.getWorldQuaternion(_qa)); }
function rotBody(bone, axisLocal, deg) {
  if (!deg) return;
  rotWorld(bone, bodyAxis(axisLocal), deg * D2R);
}
function M2W(v) { return v.clone().applyMatrix4(model.matrixWorld); }
function H2W(v) {                                     // home space -> world
  const p = v.clone().applyAxisAngle(AX.y, HOME.yaw).add(HOME.pos);
  return p.applyMatrix4(giant.matrixWorld);
}
const POLE_MEM = {};
const MIDJOINT = { LeftHand: 'LeftForeArm', RightHand: 'RightForeArm', LeftFoot: 'LeftLeg', RightFoot: 'RightLeg' };
function poleTwist(a, c, poleW, key = null) {
  const pa = a.getWorldPosition(new THREE.Vector3()), pc = c.getWorldPosition(new THREE.Vector3());
  const b = MIDJOINT[c.name] ? B[MIDJOINT[c.name]] : c.parent; const pb = b.getWorldPosition(new THREE.Vector3());
  const ax = pc.clone().sub(pa).normalize();
  const vb = pb.clone().sub(pa); vb.addScaledVector(ax, -vb.dot(ax));
  const vp = poleW.clone(); vp.addScaledVector(ax, -vp.dot(ax));
  // a pole lying almost along the limb has no stable direction (the joint would snap over): lean on "down" instead
  const pl = vp.length() / Math.max(poleW.length(), 1e-6);
  if (pl < 0.5) {
    const fb = V(0, -1, 0); fb.addScaledVector(ax, -fb.dot(ax));
    const bk = bodyAxis(V(0, 0, -1)); bk.addScaledVector(ax, -bk.dot(ax));
    const fl = fb.length(); fb.normalize().multiplyScalar(clamp01(fl / 0.5)); if (bk.lengthSq() > 1e-8) fb.addScaledVector(bk.normalize(), 1 - clamp01(fl / 0.5));
    if (fb.lengthSq() > 1e-8) { if (vp.lengthSq() > 1e-12) vp.normalize(); vp.multiplyScalar(pl / 0.5).addScaledVector(fb.normalize(), 1 - pl / 0.5); }
  }
  if (vb.lengthSq() < 1e-8 || vp.lengthSq() < 1e-8) return;
  vb.normalize(); vp.normalize();
  if (key) {
    // The elbow may only swing round the limb so fast. The limit is measured from where it ended the PREVIOUS frame:
    // a second call in the same frame (the torso clearance) refines this frame and is held to the same limit, so the
    // clearance can no longer throw the elbow across in a single frame.
    const m = POLE_MEM[key], now = FXT.value;
    const ref = m ? (now > m.t ? m : m.p) : null;
    if (ref && now > ref.t && now - ref.t < 0.1) {
      const prev = ref.d.clone().addScaledVector(ax, -ref.d.dot(ax));
      if (prev.lengthSq() > 1e-6) {
        prev.normalize();
        const ca = Math.acos(THREE.MathUtils.clamp(prev.dot(vp), -1, 1)), maxA = (now - ref.t) * 10.5;
        if (ca > maxA) { const r = new THREE.Vector3().crossVectors(prev, vp); if (r.lengthSq() < 1e-10) r.copy(ax); vp.copy(prev).applyAxisAngle(r.normalize(), maxA); }
      }
    }
    POLE_MEM[key] = { d: vp.clone(), t: now, p: m ? (now > m.t ? { d: m.d, t: m.t } : m.p) : null };
  }
  const ang = Math.atan2(new THREE.Vector3().crossVectors(vb, vp).dot(ax), vb.dot(vp));
  rotWorld(a, ax, ang);
}
// torso volume, measured from the armour mesh (world metres): [from, to, half-width, half-depth, centre offset forward]
const TORSO = [['Hips', 'Spine', 0.45, 0.53, -0.17], ['Spine', 'Spine1', 0.65, 0.5, -0.1], ['Spine1', 'Spine2', 0.7, 0.53, 0.07], ['Spine2', 'Neck', 0.72, 0.68, 0.12], ['Neck', 'Head', 0.4, 0.45, 0.05]];
function torsoFrame() {
  const W = (n) => B[n].getWorldPosition(new THREE.Vector3());
  const P = {}; for (const n of ['Hips', 'Spine', 'Spine1', 'Spine2', 'Neck', 'Head']) P[n] = W(n);
  const up = P.Neck.clone().sub(P.Hips).normalize(), x0 = W('LeftArm').sub(W('RightArm')).normalize();
  const fw = new THREE.Vector3().crossVectors(x0, up).normalize(), xb = new THREE.Vector3().crossVectors(up, fw);
  return { P, up, fw, xb, headC: P.Head.clone().addScaledVector(up, 0.25).addScaledVector(fw, 0.1) };
}
function torsoDepth(F, p, pad) {
  let best = 0;
  for (const [a, b, hw, hd, zc] of TORSO) {
    const A = F.P[a], ab = F.P[b].clone().sub(A), L2 = Math.max(ab.lengthSq(), 1e-9), tr = p.clone().sub(A).dot(ab) / L2, L = Math.sqrt(L2);
    if (tr < -0.12 / L || tr > 1 + 0.12 / L) continue;                 // beyond this section's ends: the neighbour covers it
    const d = p.clone().sub(A.clone().addScaledVector(ab, clamp01(tr)));
    const e = Math.hypot(d.dot(F.xb) / (hw + pad), (d.dot(F.fw) - zc) / (hd + pad));
    best = Math.max(best, (1 - e) * Math.min(hw + pad, hd + pad));
  }
  const dh = p.clone().sub(F.headC);
  if (Math.abs(dh.dot(F.up)) < 0.55) best = Math.max(best, 0.48 + pad - dh.length());
  return best;
}
// if the elbow or forearm would sink into the torso, swing the elbow out and down (blended by how deep it went)
function armClear(UA, LA, H, target, pole, side, key) {
  if (DBG.noclear) return;
  const F = torsoFrame();
  const samp = () => { const a = UA.getWorldPosition(new THREE.Vector3()), e = LA.getWorldPosition(new THREE.Vector3()), h = H.getWorldPosition(new THREE.Vector3());
    return Math.max(torsoDepth(F, e, 0.2), torsoDepth(F, a.clone().lerp(e, 0.6), 0.2), torsoDepth(F, e.clone().lerp(h, 0.5), 0.18)); };
  const d = samp(); if (d <= 0) return;
  const out = F.xb.clone().multiplyScalar(side).addScaledVector(F.up, -0.55).addScaledVector(F.fw, -0.15).normalize();
  const w = smooth(0, 0.18, d);
  const pl = pole.clone().normalize().lerp(out, w);
  twoBoneIK(UA, LA, H, target, 1e-4, ARM_SOFT);
  poleTwist(UA, H, pl, key);
}
// weapon placement implied by the parameters (also used by trails / impacts without touching bones)
function axeFromParams(P, modelMatrixWorld, modelQuat) {
  let dir, edge;
  if (P.aw[0] > 0.5) {                                   // vector mode: haft direction + edge direction (no pole singularity)
    dir = v3(P.ad).normalize(); edge = v3(P.ae); edge.addScaledVector(dir, -edge.dot(dir));
    if (edge.lengthSq() < 1e-8) edge = Math.abs(dir.y) < 0.9 ? V(0, 1, 0).addScaledVector(dir, -dir.y) : V(1, 0, 0).addScaledVector(dir, -dir.x);
    edge.normalize();
  } else ({ dir, edge } = axeBasis(P.wa[0], P.wa[1], P.wa[2]));
  const qM = quatFromAxe(dir, edge);                                   // model frame
  const qW = modelQuat.clone().multiply(qM);
  const handQ = qW.clone().multiply(WEAPON_Q0.clone().invert());
  const H = v3(P.rh).applyMatrix4(modelMatrixWorld);
  const wp = WEAPON_P0.clone().addScaledVector(V(0, 1, 0).applyQuaternion(WEAPON_Q0), -P.sl[0] * WS);
  const O = H.clone().add(wp.applyQuaternion(handQ).multiplyScalar(S));
  return { O, Q: qW, handQ, H, dirW: dir.clone().applyQuaternion(modelQuat) };
}
const AXE_PTS = { tip: V(0, 1.55, 1.0), inner: V(0, 1.6, 0.32), head: V(0, 1.55, 0.35), cm: V(0, 0.95, 0.1), back: V(0, 1.6, -0.62), butt: V(0, -1.2, 0) };
function axePoint(ax, local) { return local.clone().multiplyScalar(WS * S).applyQuaternion(ax.Q).add(ax.O); }

function solveRig(P, t) {
  // 0) neutral standing body
  for (let i = 0; i < bones.length; i++) { bones[i].quaternion.copy(PQ.GUARD[i]); bones[i].position.copy(PP.GUARD[i]); }
  // 1) root motion: place and turn the whole model inside the giant group
  const rp = v3(P.root).applyAxisAngle(AX.y, HOME.yaw).add(HOME.pos);
  model.position.copy(rp); model.rotation.set(0, HOME.yaw + P.ry[0] * D2R, 0);
  model.updateMatrixWorld(true);
  // 2) hips
  B.Hips.position.add(v3(P.hp));
  rootBone.updateMatrixWorld(true);
  rotBody(B.Hips, AX.y, P.hr[1]); rotBody(B.Hips, AX.x, P.hr[0]); rotBody(B.Hips, AX.z, P.hr[2]);
  // 3) spine (distributed), neck/head
  // (each joint up the column reads the spine track a little later: the bend travels up like a whip)
  const SW = [[B.Spine, 0.2], [B.Spine1, 0.25], [B.Spine2, 0.27], [B.Spine3, 0.28]];
  SW.forEach(([bn, w], j) => { const sp = P.spJ ? P.spJ[j] : P.sp; rotBody(bn, AX.y, sp[1] * w); rotBody(bn, AX.x, sp[0] * w); rotBody(bn, AX.z, sp[2] * w); });
  for (const [bn, w] of [[B.Neck, 0.28], [B.Neck1, 0.3], [B.Head, 0.42]]) { rotBody(bn, AX.y, P.nk[1] * w); rotBody(bn, AX.x, P.nk[0] * w); }
  if (P.br) {                                             // breathing: ribs lift, shoulders rise and settle
    const b = P.br[0]; rotBody(B.Spine2, AX.x, -0.9 * b); rotBody(B.Spine3, AX.x, -1.1 * b); rotBody(B.Neck, AX.x, 1.2 * b);
    rotBody(B.LeftShoulder, AX.z, 1.6 * b); rotBody(B.RightShoulder, AX.z, -1.6 * b);
  }
  // 4) legs: planted in home space, or carried by the root while airborne
  const air = clamp01(P.air[0]);
  const footY = FOOT.GUARD.lp.y / S;
  // feet: lf/rf planted in home space; lfa/rfa carried in model space while airborne (separate, so blending never mixes spaces)
  const LEGS = [[B.LeftUpLeg, B.LeftLeg, B.LeftFoot, P.lf, FOOT.GUARD.lq, 1, P.lfa], [B.RightUpLeg, B.RightLeg, B.RightFoot, P.rf, FOOT.GUARD.rq, -1, P.rfa]];
  if (!LEG_REACH) LEG_REACH = B.LeftUpLeg.getWorldPosition(V(0, 0, 0)).distanceTo(B.LeftLeg.getWorldPosition(V(0, 0, 0))) + B.LeftLeg.getWorldPosition(V(0, 0, 0)).distanceTo(B.LeftFoot.getWorldPosition(V(0, 0, 0)));
  const legT = LEGS.map(([, , , p, , , pa]) => H2W(V(p[0], footY + p[3], p[1])).lerp(M2W(V(pa[0], footY + pa[3], pa[1])), air));
  // pelvis: sink the hips just enough that neither leg is asked to over-stretch (a straight leg makes the knee snap)
  for (let it = 0; it < 3; it++) {
    let drop = 0;
    LEGS.forEach(([UL], i) => {
      const hp = UL.getWorldPosition(V(0, 0, 0)), d = hp.distanceTo(legT[i]), ex = d - LEG_REACH * 0.975;
      if (ex > 0) drop = Math.max(drop, ex / Math.max(0.35, (hp.y - legT[i].y) / d));
    });
    if (drop < 1e-5) break;
    const hw = B.Hips.getWorldPosition(V(0, 0, 0)); hw.y -= drop;
    B.Hips.position.copy(B.Hips.parent.worldToLocal(hw)); B.Hips.updateMatrixWorld(true);
  }
  for (const [[UL, L, F, p, q0, side, pa], target] of LEGS.map((l, i) => [l, legT[i]])) {
    twoBoneIK(UL, L, F, target);
    const fyaw = HOME.yaw + mix(p[2], P.ry[0] + pa[2], air) * D2R;
    const knee = V(Math.sin(fyaw) + side * 0.25 * Math.cos(fyaw), 0, Math.cos(fyaw) - side * 0.25 * Math.sin(fyaw));
    poleTwist(UL, F, knee);
    setWorldQuat(F, qAxis(AX.y, fyaw * R2D).multiply(q0.clone()));
  }
  // 5) shoulders rise when the hands go overhead
  const shrug = (y) => clamp01((y - 2.15) / 0.9);
  rotBody(B.RightShoulder, AX.z, -16 * shrug(P.rh[1]));
  rotBody(B.LeftShoulder, AX.z, 16 * shrug(mix(P.lh[1], P.rh[1], clamp01(P.lw[0]))));
  // 6) axe + right arm
  const mq = model.getWorldQuaternion(new THREE.Quaternion());
  const ax = axeFromParams(P, model.matrixWorld, mq);
  twoBoneIK(B.RightArm, B.RightForeArm, B.RightHand, ax.H, 1e-4, ARM_SOFT);
  poleTwist(B.RightArm, B.RightHand, v3(P.per).applyQuaternion(mq), 'R');
  armClear(B.RightArm, B.RightForeArm, B.RightHand, ax.H, v3(P.per).applyQuaternion(mq), -1, 'R');
  const free = ATK && ATK.def.freeAxe ? ATK.def.freeAxe(t) : null;
  if (free && free.w > 0) {
    // axe in flight / stuck in the ice: hand keeps its own shape, weapon placed in the world
    setWorldQuat(B.RightHand, ax.handQ);
    B.RightHand.updateMatrixWorld(true);
    let fO = free.O, fQ = free.Q;
    if (free.w < 1) {
      B.Weapon.scale.setScalar(WS);
      B.Weapon.position.copy(WEAPON_P0).addScaledVector(V(0, 1, 0).applyQuaternion(WEAPON_Q0), -P.sl[0] * WS);
      B.Weapon.quaternion.copy(WEAPON_Q0); B.Weapon.updateMatrixWorld(true);
      fO = B.Weapon.getWorldPosition(new THREE.Vector3()).lerp(free.O, free.w);
      fQ = B.Weapon.getWorldQuaternion(new THREE.Quaternion()).slerp(free.Q, free.w);
    }
    const inv = B.RightHand.matrixWorld.clone().invert();
    _m4.compose(fO, fQ, V(WS * S, WS * S, WS * S));
    _m4.premultiply(inv).decompose(B.Weapon.position, B.Weapon.quaternion, B.Weapon.scale);
    B.Weapon.updateMatrixWorld(true);
  } else {
    setWorldQuat(B.RightHand, ax.handQ);
    B.Weapon.scale.setScalar(WS);
    B.Weapon.position.copy(WEAPON_P0).addScaledVector(V(0, 1, 0).applyQuaternion(WEAPON_Q0), -P.sl[0] * WS);
    B.Weapon.quaternion.copy(WEAPON_Q0);
    B.Weapon.updateMatrixWorld(true);
  }
  // 7) left arm: on the shaft (grip offset ld along the haft) or free
  const lw = clamp01(P.lw[0]);
  const gripP = GRIP.GUARD.p.clone().add(V(0, P.ld[0], 0));
  const onShaft = B.Weapon.localToWorld(gripP.clone());
  const freeT = M2W(v3(P.lh));
  const ltarget = freeT.lerp(onShaft, lw);
  const fkLeftQ = B.LeftHand.getWorldQuaternion(new THREE.Quaternion());
  twoBoneIK(B.LeftArm, B.LeftForeArm, B.LeftHand, ltarget, 1e-4, ARM_SOFT);
  poleTwist(B.LeftArm, B.LeftHand, v3(P.pel).applyQuaternion(mq), 'L');
  armClear(B.LeftArm, B.LeftForeArm, B.LeftHand, ltarget, v3(P.pel).applyQuaternion(mq), 1, 'L');
  const wq = B.Weapon.getWorldQuaternion(new THREE.Quaternion());
  setWorldQuat(B.LeftHand, fkLeftQ.slerp(wq.multiply(GRIP.GUARD.q), lw));
  fingerCurl('Left', mix(P.fg[1], 1, lw)); if (P.fg[0] !== 1) fingerCurl('Right', P.fg[0]);
  applyTwists();
  return ax;
}

// ================================================================ combat FX (world space, metres)
const FXT = { value: 0 };                                   // FX clock (wall seconds)
const fxRoot = new THREE.Group(); scene.add(fxRoot);
// translucent attack FX are drawn after the fog/haze pass (so haze never eats them on one surface and keeps them on
// another), with a soft depth test against the scene depth instead of the hardware one
const fxScene = new THREE.Scene();
const SD = { tSD: { value: null }, uSDRes: { value: new THREE.Vector2(1, 1) }, uNF: { value: new THREE.Vector2(0.15, 420) }, uSDOn: { value: 0 } };
const SOFT_GLSL = `uniform sampler2D tSD; uniform vec2 uSDRes, uNF; uniform float uSDOn;
float softVis(float vz, float k){ if (uSDOn < 0.5) return 1.0; float d = texture2D(tSD, gl_FragCoord.xy / uSDRes).r;
  float sz = uNF.x * uNF.y / ((uNF.y - uNF.x) * d - uNF.y); return clamp((vz - sz) / k, 0.0, 1.0); }
`;
class FXPass extends Pass {
  constructor() { super(); this.needsSwap = false; }
  render(r, writeBuffer, readBuffer) {
    const on = fogPass.enabled;                       // after the fog pass swapped, writeBuffer still holds the scene + its depth
    SD.uSDOn.value = on ? 1 : 0;
    if (on) { SD.tSD.value = writeBuffer.depthTexture; SD.uSDRes.value.set(writeBuffer.width, writeBuffer.height); }
    SD.uNF.value.set(camera.near, camera.far);
    const ac = r.autoClear; r.autoClear = false;
    r.setRenderTarget(this.renderToScreen ? null : readBuffer); r.render(fxScene, camera); r.autoClear = ac;
  }
}
composer.insertPass(new FXPass(), composer.passes.indexOf(fogPass) + 1);
// smear: on a burst the bright parts of the last frames stay on screen (afterimage of the axe, the eyes, the armour glints)
const smearPass = new AfterimagePass(0); smearPass.enabled = false;
composer.insertPass(smearPass, composer.passes.indexOf(bloom));
const SMEAR = { k: 0, stale: true };
{ const base = smearPass.render.bind(smearPass);          // after a pause its history is old: the first render back only refreshes it
  smearPass.render = function (r, w, rd, dt, m) { const d = this.uniforms.damp.value; if (SMEAR.stale) this.uniforms.damp.value = 0; base(r, w, rd, dt, m); this.uniforms.damp.value = d; SMEAR.stale = false; }; }
function updateSmear(target) {
  SMEAR.k = REDUCED ? 0 : target;
  if (SMEAR.k < 0.02) { smearPass.enabled = false; SMEAR.stale = true; return; }
  smearPass.enabled = true; smearPass.uniforms.damp.value = Math.min(0.9, SMEAR.k);
}

// ---- frost puffs: pooled billboards with analytic motion
const PUFF = (() => {
  const N = 560;
  const base = new THREE.PlaneGeometry(1, 1);
  const g = new THREE.InstancedBufferGeometry();
  g.index = base.index; g.attributes.position = base.attributes.position; g.attributes.uv = base.attributes.uv;
  const O = new THREE.InstancedBufferAttribute(new Float32Array(N * 3), 3), Vv = new THREE.InstancedBufferAttribute(new Float32Array(N * 3), 3);
  const Pp = new THREE.InstancedBufferAttribute(new Float32Array(N * 4).fill(-99), 4), Cc = new THREE.InstancedBufferAttribute(new Float32Array(N * 4), 4);
  const Bb = new THREE.InstancedBufferAttribute(new Float32Array(N * 3), 3);
  for (let i = 0; i < N; i++) Bb.setXYZ(i, 0.35, 2.0, 1.0);
  for (const a of [O, Vv, Pp, Cc, Bb]) a.setUsage(THREE.DynamicDrawUsage);
  g.setAttribute('iO', O); g.setAttribute('iV', Vv); g.setAttribute('iP', Pp); g.setAttribute('iC', Cc); g.setAttribute('iB', Bb);
  g.instanceCount = N;
  const m = new THREE.ShaderMaterial({
    uniforms: { uT: FXT, tNoise: U.tNoise, uStage: U.stage, ...SD },
    vertexShader: `attribute vec3 iO, iV; attribute vec4 iP, iC; attribute vec3 iB; uniform float uT; varying vec2 vUv; varying float vA; varying vec4 vC; varying float vSeed; varying float vVZ, vRot, vK;
void main(){
  float t = uT - iP.x, life = iP.y, k = clamp(t / life, 0.0, 1.0); vK = k;
  float tt = max(t, 0.0);
  vec3 c = iO + iV * (1.0 - exp(-tt * iB.y)) / iB.y + vec3(0.0, iB.x, 0.0) * tt;
  float size = mix(iP.z, iP.w, 1.0 - pow(1.0 - k, 2.2));
  c.y = max(c.y, size * 0.2);
  vec4 mv = modelViewMatrix * vec4(c, 1.0);
  float seed = fract(iO.x * 13.1 + iO.z * 7.7 + iP.x * 3.3);
  float a = seed * 6.2832 + t * 0.4 * (seed - 0.5);
  vec2 off = mat2(cos(a), -sin(a), sin(a), cos(a)) * position.xy * size; off.y *= iB.z;
  mv.xy += off;
  gl_Position = projectionMatrix * mv; vVZ = mv.z; vRot = a;
  vUv = position.xy + 0.5; vC = iC; vSeed = seed;
  vA = (t < 0.0 || t > life) ? 0.0 : smoothstep(0.0, 0.06, k) * (1.0 - k * k * k) * smoothstep(1.2, 6.0, -mv.z);
}`,
    fragmentShader: `precision highp sampler3D; uniform sampler3D tNoise; uniform float uT, uStage; varying vec2 vUv; varying float vA; varying vec4 vC; varying float vSeed; varying float vVZ, vRot, vK;
${SOFT_GLSL}
void main(){
  if (vA <= 0.002) discard;
  vec2 d = vUv - 0.5; float r = length(d) * 2.0;
  float n = texture(tNoise, vec3(vUv * 0.55 + vSeed * 7.0, uT * 0.04 + vSeed)).r;
  float n2 = texture(tNoise, vec3(vUv * 1.4 + vSeed * 3.0, uT * 0.06)).r;
  // the body is eaten away from its thin parts as it ages (no flat alpha fade), wisps break off the edge
  float dens = (1.0 - r) + (n - 0.5) * 0.95 + (n2 - 0.5) * 0.3;
  float thr = mix(0.04, 0.62, pow(vK, 1.4));
  float a = smoothstep(thr, thr + 0.34, dens) * (0.55 + n2 * 0.6) * vA * vC.a * softVis(vVZ, 1.8);
  float hy = -sin(vRot) * d.x + cos(vRot) * d.y;                   // height inside the puff on screen: lit from above
  vec3 col = vC.rgb * vec3(0.9, 0.98, 1.08) * (0.55 + 0.6 * n) * (0.4 + uStage * 0.7) * (0.78 + 0.5 * hy);
  col += vec3(0.45, 0.72, 1.0) * exp(-vK * 16.0) * 0.7 * smoothstep(0.2, 0.9, dens);      // lit from inside by the flash that made it
  gl_FragColor = vec4(col, a * 0.55);
}`,
    transparent: true, depthWrite: false,
  });
  const mesh = new THREE.Mesh(g, m); mesh.frustumCulled = false; fxScene.add(mesh);
  let head = 0;
  return {
    spawn(o, v, life, s0, s1, col = [0.62, 0.74, 0.86], alpha = 1, delay = 0, buoy = 0.35, drag = 2.0, squash = 1) {
      const i = head; head = (head + 1) % N;
      O.setXYZ(i, o.x, o.y, o.z); Vv.setXYZ(i, v.x, v.y, v.z); Pp.setXYZW(i, FXT.value + delay, life, s0, s1); Cc.setXYZW(i, col[0], col[1], col[2], alpha); Bb.setXYZ(i, buoy, drag, squash);
      O.needsUpdate = Vv.needsUpdate = Pp.needsUpdate = Cc.needsUpdate = Bb.needsUpdate = true;
    },
    clear() { Pp.array.fill(-99); Pp.needsUpdate = true; },
  };
})();

// ---- ice sparks / glitter: pooled points, ballistic with drag
const SPARK = (() => {
  const N = 2400;
  const g = new THREE.BufferGeometry();
  const P0 = new THREE.BufferAttribute(new Float32Array(N * 3), 3), V0 = new THREE.BufferAttribute(new Float32Array(N * 3), 3), SD = new THREE.BufferAttribute(new Float32Array(N * 4).fill(-99), 4);
  for (const a of [P0, V0, SD]) a.setUsage(THREE.DynamicDrawUsage);
  g.setAttribute('position', P0); g.setAttribute('aV', V0); g.setAttribute('aS', SD);
  const m = new THREE.ShaderMaterial({
    uniforms: { uT: FXT, uScale: U.scale, ...SD },
    vertexShader: `attribute vec3 aV; attribute vec4 aS; uniform float uT, uScale; varying float vA, vTw, vVZ;
void main(){
  float t = uT - aS.x; vVZ = 0.0;
  if (t <= 0.0 || t > aS.y) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); gl_PointSize = 0.0; vA = 0.0; return; }
  float k = aS.w; vec3 g = vec3(0.0, -9.8 * 0.6, 0.0);
  float e = 1.0 - exp(-k * t);
  vec3 p = position + (aV - g / k) * e / k + g * t / k; p.y = max(p.y, 0.03);
  vec4 mv = modelViewMatrix * vec4(p, 1.0);
  gl_PointSize = clamp(aS.z * uScale / -mv.z, 1.0, 36.0); vVZ = mv.z;
  float life = 1.0 - t / aS.y; vA = life * life;
  vTw = 0.5 + 0.5 * pow(max(0.5 + 0.5 * sin(uT * 31.0 + position.x * 40.0 + position.z * 17.0), 0.0), 3.0);
  gl_Position = projectionMatrix * mv; }`,
    fragmentShader: `varying float vA, vTw, vVZ;
${SOFT_GLSL}
void main(){ vec2 d = gl_PointCoord - 0.5; float r = length(d);
  float core = exp(-r * r * 70.0); float star = exp(-abs(d.x) * 30.0) * exp(-abs(d.y) * 5.0) + exp(-abs(d.y) * 30.0) * exp(-abs(d.x) * 5.0);
  gl_FragColor = vec4(vec3(0.68, 0.88, 1.0) * (core * 1.6 + star * 0.55) * vA * vTw * 1.5 * softVis(vVZ, 0.3), 1.0); }`,
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
  });
  const pts = new THREE.Points(g, m); pts.frustumCulled = false; fxScene.add(pts);
  let head = 0;
  return {
    spawn(p, v, life, size = 0.06, drag = 1.6) {
      const i = head; head = (head + 1) % N;
      P0.setXYZ(i, p.x, p.y, p.z); V0.setXYZ(i, v.x, v.y, v.z); SD.setXYZW(i, FXT.value, life, size, drag);
      P0.needsUpdate = V0.needsUpdate = SD.needsUpdate = true;
    },
    clear() { SD.array.fill(-99); SD.needsUpdate = true; },
  };
})();

// ---- ice chunks: instanced, CPU physics with bounce, melt away
function shardGeo(seed, stretch) {
  const r = ICE.mulberry(seed);
  // a broken crystal: a few hard planes, one long axis, nothing rounded
  const geo = new THREE.OctahedronGeometry(1, 0);
  const p = geo.attributes.position, seen = new Map();
  for (let i = 0; i < p.count; i++) {
    const key = `${p.getX(i).toFixed(2)},${p.getY(i).toFixed(2)},${p.getZ(i).toFixed(2)}`;
    if (!seen.has(key)) seen.set(key, [0.6 + r() * 0.7, 0.75 + r() * 0.5, (r() - 0.5) * 0.35]);
    const [k, ky, sh] = seen.get(key);
    p.setXYZ(i, p.getX(i) * k * 0.62 + p.getY(i) * sh, p.getY(i) * ky * stretch, p.getZ(i) * k * 0.5);
  }
  const g2 = geo.toNonIndexed(); g2.computeVertexNormals();
  return g2;
}
const chunkMat = new THREE.MeshPhysicalMaterial({ color: 0x6f9dc2, roughness: 0.09, metalness: 0, ior: 1.31, specularIntensity: 1, clearcoat: 1, clearcoatRoughness: 0.08, envMapIntensity: 2.3, emissive: 0x0d3a66, emissiveIntensity: 0.75, flatShading: true, transparent: true, opacity: 0.88 });
function chunkPool(N, geo, opts = {}) {
  const mesh = new THREE.InstancedMesh(geo, chunkMat, N);
  mesh.frustumCulled = false; mesh.castShadow = !!opts.shadow;
  fxRoot.add(mesh);
  const list = [];
  for (let i = 0; i < N; i++) list.push({ on: false, p: V(0, 0, 0), v: V(0, 0, 0), q: new THREE.Quaternion(), w: V(0, 0, 0), s: 1, t0: 0, life: 6, hit: false });
  const m4 = new THREE.Matrix4(), sc = V(1, 1, 1), dq = new THREE.Quaternion(), hv = V(0, 0, 0);
  let head = 0;
  const api = {
    list,
    spawn(p, v, size, life = 6, spin = 8) {
      const c = list[head]; head = (head + 1) % N;
      c.on = true; c.p.copy(p); c.v.copy(v); c.s = size; c.t0 = FXT.value; c.life = life; c.hit = false; c.rest = false;
      c.q.setFromEuler(new THREE.Euler(Math.random() * 6, Math.random() * 6, Math.random() * 6));
      c.w.set(Math.random() - 0.5, Math.random() - 0.5, Math.random() - 0.5).normalize().multiplyScalar(spin * (0.4 + Math.random()));
      return c;
    },
    step(dt) {
      for (const c of list) {
        if (!c.on) continue;
        if (!c.rest) {
          c.v.y -= GRAV * dt; c.v.multiplyScalar(1 - 0.15 * dt);
          c.p.addScaledVector(c.v, dt);
          const wl = c.w.length(); if (wl > 1e-4) { dq.setFromAxisAngle(hv.copy(c.w).multiplyScalar(1 / wl), wl * dt); c.q.premultiply(dq); }
          const floor = c.s * 0.45;
          if (c.p.y < floor) { c.p.y = floor; if (c.v.y < 0) c.v.y *= -0.28; c.v.x *= 0.7; c.v.z *= 0.7; c.w.multiplyScalar(0.7); if (c.v.lengthSq() < 0.2) c.rest = true; }
          if (opts.onMove) opts.onMove(c);
        }
        if (FXT.value - c.t0 > c.life) c.on = false;
      }
    },
    sync() {
      list.forEach((c, i) => {
        const age = FXT.value - c.t0;
        const melt = c.on ? 1 - smooth(c.life - 1.6, c.life, age) : 0;
        m4.compose(c.p, c.q, sc.setScalar(c.s * melt + 1e-5)); mesh.setMatrixAt(i, m4);
      });
      mesh.instanceMatrix.needsUpdate = true;
    },
    clear() { list.forEach((c) => { c.on = false; }); },
  };
  return api;
}
const DEBRIS = chunkPool(260, shardGeo(5, 1.5));
const SHARDS = chunkPool(72, shardGeo(9, 2.6), { shadow: true, onMove: (c) => shardHitTest(c) });

// ---- ground decals: radial impact cracks with a shock ring, or a crack line racing toward the target
const decalMat = (mode) => new THREE.ShaderMaterial({
  uniforms: { uAge: { value: 99 }, uR: { value: 6 }, uLen: { value: 1 }, uSeed: { value: 0 }, uMode: { value: mode }, uSpeed: { value: 30 } },
  vertexShader: 'varying vec2 vUv; void main(){ vUv = uv * 2.0 - 1.0; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
  fragmentShader: `uniform float uAge, uR, uLen, uSeed, uMode, uSpeed; varying vec2 vUv;
float h21(vec2 p){ p = fract(p * vec2(123.34, 456.21) + uSeed); p += dot(p, p + 45.32); return fract(p.x * p.y); }
vec2 vor(vec2 x){ vec2 n = floor(x), f = fract(x); float d1 = 8.0, d2 = 8.0;
  for (int j=-1;j<=1;j++) for (int i=-1;i<=1;i++){ vec2 g = vec2(i,j); vec2 o = vec2(h21(n+g), h21(n+g+7.3)); float d = length(g + o - f); if (d < d1){ d2 = d1; d1 = d; } else if (d < d2) d2 = d; }
  return vec2(d1, d2 - d1); }
float vn(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.0-2.0*f); return mix(mix(h21(i), h21(i+vec2(1,0)), f.x), mix(h21(i+vec2(0,1)), h21(i+vec2(1,1)), f.x), f.y); }
void main(){
  vec3 col = vec3(0.0); float a = 0.0;
  float glowK = exp(-uAge * 2.0) * 1.7 + 0.12;
  float fade = 1.0 - smoothstep(3.5, 6.0, uAge);
  if (uMode < 0.5) {
    float r = length(vUv), ang = atan(vUv.y, vUv.x);
    float grow = smoothstep(0.0, 1.0, (uAge * uSpeed / uR) * 1.6 - r);
    vec2 pc = vec2(ang * 2.2, log(max(r, 0.02)) * 2.6) + vec2(vn(vUv * 3.0) * 0.8);
    vec2 v = vor(pc);
    float crack = (1.0 - smoothstep(0.0, 0.06 + 0.05 * (1.0 - r), v.y)) * smoothstep(1.0, 0.25, r) * grow;
    float fine = (1.0 - smoothstep(0.0, 0.035, vor(vUv * 9.0 + vn(vUv * 5.0)).y)) * smoothstep(0.55, 0.0, r) * grow;
    float crater = smoothstep(0.32, 0.0, r + (vn(vUv * 6.0) - 0.5) * 0.12);
    float ringR = min(uAge * uSpeed / uR, 1.6);
    float rq = (r - ringR) / 0.05; float ring = exp(-rq * rq) * exp(-uAge * 2.2);
    float rim = crater * (0.35 + 0.65 * vn(vUv * 14.0));
    a = clamp(crack * 0.85 + fine * 0.5 + rim * 0.7 + ring * 0.6, 0.0, 1.0) * fade;
    col = mix(vec3(0.02, 0.04, 0.07), vec3(0.8, 0.93, 1.0) * 0.5, rim) + vec3(0.35, 0.75, 1.0) * (crack + fine * 0.6) * glowK + vec3(0.6, 0.9, 1.0) * ring * 1.2;
  } else {
    // crack line along +y of the quad, revealed by a moving front
    float u = (vUv.y * 0.5 + 0.5) * uLen;                 // metres along the line
    float front = uAge * uSpeed;
    float w = 1.0 - smoothstep(front - 1.5, front, u);
    float wob = (vn(vec2(u * 0.35, uSeed)) - 0.5) * 0.9 + (vn(vec2(u * 1.7, uSeed + 3.0)) - 0.5) * 0.25;
    float x = vUv.x * uR - wob;
    float main = 1.0 - smoothstep(0.03, 0.12 + 0.06 * vn(vec2(u, 2.0)), abs(x));
    float br = 0.0;
    for (int i = 0; i < 3; i++) { float fi = float(i); float bx = x - (vn(vec2(u * 0.6 + fi * 9.0, fi)) - 0.5) * 2.4 * smoothstep(0.0, 1.0, fract(u * 0.18 + fi * 0.37));
      br += (1.0 - smoothstep(0.02, 0.07, abs(bx))) * step(0.55, vn(vec2(u * 0.25 + fi * 4.0, 5.0 + fi))); }
    float side = vor(vec2(x * 2.0, u * 0.8)).y;
    float shat = (1.0 - smoothstep(0.0, 0.05, side)) * smoothstep(1.2, 0.0, abs(x));
    float edgeFade = smoothstep(uLen, uLen * 0.85, u) * smoothstep(0.0, 0.6, u);
    float c = clamp(main + br * 0.7 + shat * 0.55, 0.0, 1.0) * w * edgeFade;
    float hq = (u - front) / 1.2; float headGlow = exp(-hq * hq) * main;
    a = clamp(c, 0.0, 1.0) * fade;
    col = vec3(0.02, 0.04, 0.07) + vec3(0.35, 0.75, 1.0) * c * glowK + vec3(0.8, 0.95, 1.0) * headGlow * 3.0;
  }
  if (a < 0.003) discard;
  gl_FragColor = vec4(col, a);
}`,
  transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4,
});
const DECALS = [];
for (let i = 0; i < 11; i++) {
  const m = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), decalMat(i < 6 ? 0 : 1));
  m.rotation.x = -Math.PI / 2; m.visible = false; m.renderOrder = 2; fxRoot.add(m); DECALS.push({ mesh: m, t0: -99, line: i >= 6 });
}
function spawnDecal(pos, radius, speed = 30) {
  const d = DECALS.filter((x) => !x.line).sort((a, b) => a.t0 - b.t0)[0];
  d.t0 = FXT.value; d.mesh.visible = true;
  d.mesh.position.set(pos.x, 0.04, pos.z); d.mesh.scale.set(radius * 2, radius * 2, 1);
  d.mesh.rotation.set(-Math.PI / 2, 0, Math.random() * 6.28);
  Object.assign(d.mesh.material.uniforms, {}); d.mesh.material.uniforms.uR.value = radius; d.mesh.material.uniforms.uSeed.value = Math.random() * 10; d.mesh.material.uniforms.uSpeed.value = speed;
}
function spawnCrackLine(from, to, width = 5, speed = 34) {
  const d = DECALS.filter((x) => x.line).sort((a, b) => a.t0 - b.t0)[0];
  const dir = to.clone().sub(from).setY(0); const len = dir.length(); dir.normalize();
  d.t0 = FXT.value; d.mesh.visible = true;
  d.mesh.position.set((from.x + to.x) / 2, 0.045, (from.z + to.z) / 2);
  d.mesh.scale.set(width * 2, len, 1);
  d.mesh.rotation.set(-Math.PI / 2, 0, Math.atan2(dir.x, dir.z) + Math.PI);
  const u = d.mesh.material.uniforms; u.uR.value = width; u.uLen.value = len; u.uSeed.value = Math.random() * 10; u.uSpeed.value = speed;
}

// ---- axe trail: ribbon between the blade's inner line and cutting edge, sampled from the parameter tracks
const TRAIL_N = 34;
const trail = (() => {
  const g = new THREE.BufferGeometry();
  const pos = new Float32Array(TRAIL_N * 2 * 3), age = new Float32Array(TRAIL_N * 2), side = new Float32Array(TRAIL_N * 2), spd = new Float32Array(TRAIL_N * 2);
  for (let i = 0; i < TRAIL_N; i++) { age[i * 2] = age[i * 2 + 1] = i / (TRAIL_N - 1); side[i * 2] = 0; side[i * 2 + 1] = 1; }
  const idx = [];
  for (let i = 0; i < TRAIL_N - 1; i++) { const a = i * 2; idx.push(a, a + 1, a + 3, a, a + 3, a + 2); }
  g.setIndex(idx);
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3).setUsage(THREE.DynamicDrawUsage));
  g.setAttribute('aAge', new THREE.BufferAttribute(age, 1)); g.setAttribute('aSide', new THREE.BufferAttribute(side, 1));
  g.setAttribute('aSpd', new THREE.BufferAttribute(spd, 1).setUsage(THREE.DynamicDrawUsage));
  const m = new THREE.ShaderMaterial({
    uniforms: { tNoise: U.tNoise, uT: FXT, uK: { value: 0 }, ...SD },
    vertexShader: 'attribute float aAge, aSide, aSpd; varying float vAge, vSide, vSpd, vVZ; varying vec3 vW; void main(){ vAge = aAge; vSide = aSide; vSpd = aSpd; vW = position; vec4 mv = modelViewMatrix * vec4(position, 1.0); vVZ = mv.z; gl_Position = projectionMatrix * mv; }',
    fragmentShader: `precision highp sampler3D; uniform sampler3D tNoise; uniform float uT, uK; varying float vAge, vSide, vSpd, vVZ; varying vec3 vW;
${SOFT_GLSL}
void main(){
  float age = clamp(vAge, 0.0, 1.0), sd = clamp(vSide, 0.0, 1.0);
  float n = texture(tNoise, vW * 0.06 + vec3(0.0, -uT * 0.6, 0.0)).r;
  float st = texture(tNoise, vec3(sd * 2.6, age * 0.35 + uT * 0.05, 0.37)).r;          // streaks drawn out along the arc
  float edge = pow(sd, 3.0);
  float lead = exp(-age * 9.0);                                                         // the freshest sliver, right behind the blade
  float tear = smoothstep(age * 1.25 - 0.3, age * 1.25 + 0.05, n * 0.65 + st * 0.5 + sd * 0.25);   // the tail tears off, edge last
  float body = (1.0 - age) * (0.1 + 0.9 * edge) * (0.35 + 0.65 * smoothstep(0.3, 0.75, st + sd * 0.3));
  float core = edge * edge * (1.0 - age) * 1.6 + lead * (0.25 + 0.75 * sd);
  float a = (body + core) * tear * clamp(vSpd, 0.0, 1.0) * uK * softVis(vVZ, 0.4);
  vec3 c = mix(vec3(0.1, 0.34, 0.95), vec3(0.42, 0.78, 1.0), edge) * body + vec3(0.9, 0.97, 1.0) * core;
  vec3 o = c * tear * clamp(vSpd, 0.0, 1.0) * uK * softVis(vVZ, 0.4) * 1.25;
  gl_FragColor = vec4(o.r == o.r && o.g == o.g && o.b == o.b ? min(o, vec3(20.0)) : vec3(0.0), 1.0);
}`,
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
  });
  const mesh = new THREE.Mesh(g, m); mesh.frustumCulled = false; fxScene.add(mesh);
  return { mesh, pos, spd, m };
})();

// ---- ice spikes: crystal lances that erupt from the floor (instanced; grow with a snap, hold, then crumble)
const SPIKES = (() => {
  const N = 180;
  // a faceted lance: hexagonal base, a shoulder, an off-centre point (unit height, unit base radius)
  const pos = [], ring = (y, r, tw) => Array.from({ length: 6 }, (_, i) => { const a = (i / 6) * 6.2832 + tw; return [Math.cos(a) * r * (i % 2 ? 0.86 : 1), y, Math.sin(a) * r]; });
  const r0 = ring(0, 1, 0), r1 = ring(0.5, 0.74, 0.22), r2 = ring(0.8, 0.38, 0.5), tip = [0.06, 1, -0.04];
  const quad = (a, b, c, d) => pos.push(...a, ...b, ...c, ...a, ...c, ...d);
  for (let i = 0; i < 6; i++) { const j = (i + 1) % 6; quad(r0[i], r1[i], r1[j], r0[j]); quad(r1[i], r2[i], r2[j], r1[j]); pos.push(...r2[i], ...tip, ...r2[j]); }
  const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); geo.computeVertexNormals();
  const iG = new THREE.InstancedBufferAttribute(new Float32Array(N * 2), 2).setUsage(THREE.DynamicDrawUsage);   // heat (birth flash), seed
  geo.setAttribute('iG', iG);
  const mat = new THREE.ShaderMaterial({
    uniforms: { uT: FXT, uStage: U.stage, tNoise: U.tNoise },
    vertexShader: `attribute vec2 iG; varying vec3 vW, vN, vL; varying vec2 vG;
void main(){ vG = iG; vL = position; vec4 w = modelMatrix * instanceMatrix * vec4(position, 1.0); vW = w.xyz;
  vN = normalize(mat3(modelMatrix) * mat3(instanceMatrix) * normal); gl_Position = projectionMatrix * viewMatrix * w; }`,
    fragmentShader: `precision highp sampler3D; uniform sampler3D tNoise; uniform float uT, uStage; varying vec3 vW, vN, vL; varying vec2 vG;
void main(){
  vec3 n = normalize(cross(dFdx(vW), dFdy(vW)));              // true facet normal: hard crystal planes
  vec3 v = normalize(cameraPosition - vW); if (dot(n, v) < 0.0) n = -n;
  float fr = pow(1.0 - max(dot(n, v), 0.0), 2.6);
  float ns = texture(tNoise, vW * 0.11 + vG.y * 3.0).r;
  float vein = smoothstep(0.52, 0.6, texture(tNoise, vW * vec3(0.5, 0.12, 0.5) + vG.y * 7.0).r);   // frozen-in fractures
  vec3 key = normalize(vec3(-0.45, 0.8, 0.4));
  float dif = max(dot(n, key), 0.0), spec = pow(max(dot(reflect(-key, n), v), 0.0), 60.0);
  float sky = 0.5 + 0.5 * n.y;
  vec3 deep = vec3(0.006, 0.026, 0.065), body = vec3(0.04, 0.13, 0.26);
  float core = (1.0 - vL.y) * (1.0 - vL.y);                    // light trapped in the root
  float fac = fract(sin(dot(floor(n * 5.0 + 0.5), vec3(12.9, 78.2, 37.7))) * 43758.5);   // every plane catches the light differently
  vec3 c = mix(deep, body, 0.2 + 0.5 * ns) * (0.2 + 0.9 * dif + 0.3 * sky) * (0.45 + 0.9 * fac) * (0.35 + 0.65 * uStage);
  c += vec3(0.14, 0.4, 0.85) * core * (0.2 + 0.3 * ns) + vec3(0.4, 0.72, 1.0) * fr * (0.22 + 0.3 * sky) + vec3(0.85, 0.95, 1.0) * spec * 1.4;
  c += vec3(0.35, 0.7, 1.0) * vein * 0.14 * (0.3 + core);
  c += vec3(0.7, 0.9, 1.0) * vG.x * (0.35 + 1.5 * core + 0.5 * fr);      // white-hot at birth
  gl_FragColor = vec4(c, 1.0);
}`,
  });
  const mesh = new THREE.InstancedMesh(geo, mat, N); mesh.frustumCulled = false; mesh.castShadow = true; scene.add(mesh);
  const list = []; for (let i = 0; i < N; i++) list.push({ on: false, p: V(0, 0, 0), q: new THREE.Quaternion(), r: 1, h: 1, t0: 0, life: 3, grow: 0.12, done: false });
  const m4 = new THREE.Matrix4(), sc = V(1, 1, 1), zero = new THREE.Matrix4().makeScale(0, 0, 0), up = V(0, 1, 0), _l = V(0, 0, 0);
  for (let i = 0; i < N; i++) mesh.setMatrixAt(i, zero);
  let head = 0;
  const api = {
    list, mesh,
    // p: base on the floor, lean: horizontal vector (tilt = its length, ~0.3 is a clear lean), r/h in metres
    spawn(p, lean, r, h, delay = 0, life = 3.2, grow = 0.13) {
      const s = list[head]; head = (head + 1) % N;
      s.on = true; s.done = false; s.born = false; s.onBirth = null; s.p.copy(p).setY(-0.05); s.r = r; s.h = h; s.t0 = FXT.value + delay; s.life = life; s.grow = grow;
      s.q.setFromUnitVectors(up, _l.set(lean.x, 1, lean.z).normalize()).multiply(new THREE.Quaternion().setFromAxisAngle(up, Math.random() * 6.283));
      s.seed = Math.random();
      return s;
    },
    // a crown of lances around a point, leaning outward; the big ones stand between smaller teeth
    ring(c, R, n, h, o = {}) {
      for (let i = 0; i < n; i++) {
        const a = (i / n) * 6.283 + (Math.random() - 0.5) * (4.4 / n) + (o.a0 || 0), big = i % 3 === 0 ? 1 : 0.45 + Math.random() * 0.3;
        if (o.skip && o.skip(a)) continue;
        const rr = R * (0.85 + Math.random() * 0.3), d = V(Math.sin(a), 0, Math.cos(a));
        api.spawn(V(c.x + d.x * rr, 0, c.z + d.z * rr), d.multiplyScalar(o.lean ?? 0.42), h * 0.2 * big * (0.8 + Math.random() * 0.4), h * big * (0.75 + Math.random() * 0.5), (o.delay || 0) + Math.random() * (o.jit ?? 0.07), (o.life ?? 3.0) + Math.random() * 1.2, o.grow ?? 0.12);
      }
    },
    // lances racing along a line, each a little later and taller than the last
    line(from, to, n, h0, h1, speed, o = {}) {
      const d = to.clone().sub(from).setY(0), L = d.length(); d.normalize(); const side = V(d.z, 0, -d.x);
      for (let i = 0; i < n; i++) {
        const u = (i + 0.5) / n, s = (Math.random() - 0.5) * (o.width ?? 1.6), h = mix(h0, h1, u) * (0.7 + Math.random() * 0.6) * (i % 2 ? 1 : 0.6);
        api.spawn(from.clone().addScaledVector(d, u * L).addScaledVector(side, s), d.clone().multiplyScalar(0.34).addScaledVector(side, s * 0.25), h * 0.19, h, (u * L) / speed + Math.random() * 0.03, (o.life ?? 2.6) + (1 - u) * 0.8 + Math.random() * 0.6, 0.1);
      }
    },
    update(dt) {
      for (let i = 0; i < N; i++) {
        const s = list[i]; if (!s.on) continue;
        const age = FXT.value - s.t0;
        if (age < 0) { mesh.setMatrixAt(i, zero); iG.setXY(i, 0, s.seed); continue; }
        if (!s.born) { s.born = true; if (s.onBirth) s.onBirth(s); }
        if (age > s.life) { s.on = false; s.born = false; s.onBirth = null; mesh.setMatrixAt(i, zero); continue; }
        const g = easeOutBack(age / s.grow, 1.9), gx = easeOutCubic(age / (s.grow * 0.7));
        const end = s.life - 0.55;
        let ky = g, kx = gx;
        if (age > end) {                                   // crumble: cracks, sags and drops into the floor, shedding chunks
          const k = (age - end) / 0.55; ky *= 1 - k * k; kx *= 1 - k * 0.5;
          if (!s.done) { s.done = true; const top = s.p.clone().addScaledVector(up.clone().applyQuaternion(s.q), s.h * 0.6);
            for (let j = 0; j < 2 + (s.h > 2.5 ? 2 : 0); j++) DEBRIS.spawn(top.clone().add(V((Math.random() - 0.5) * s.r, (Math.random() - 0.5) * s.h * 0.5, (Math.random() - 0.5) * s.r)), V((Math.random() - 0.5) * 3, Math.random() * 2, (Math.random() - 0.5) * 3), s.r * (0.3 + Math.random() * 0.4), 2.2 + Math.random(), 5);
            PUFF.spawn(s.p.clone().setY(0.3), V((Math.random() - 0.5) * 1.5, 0.4, (Math.random() - 0.5) * 1.5), 1.8, s.r * 1.6, s.r * 5, [0.7, 0.82, 0.95], 0.35); }
        }
        m4.compose(s.p, s.q, sc.set(s.r * kx, s.h * ky, s.r * kx)); mesh.setMatrixAt(i, m4);
        iG.setXY(i, Math.exp(-age * 6.5), s.seed);
      }
      mesh.instanceMatrix.needsUpdate = true; iG.needsUpdate = true;
    },
    clear() { list.forEach((s, i) => { s.on = false; s.born = false; s.onBirth = null; mesh.setMatrixAt(i, zero); }); mesh.instanceMatrix.needsUpdate = true; },
  };
  return api;
})();

// ---- impact flare: a white-hot core with anamorphic streaks, alive for a few frames (camera-facing, after the fog)
const FLARE = (() => {
  const N = 10;
  const g = new THREE.InstancedBufferGeometry(); const base = new THREE.PlaneGeometry(1, 1);
  g.index = base.index; g.attributes.position = base.attributes.position; g.attributes.uv = base.attributes.uv;
  const iP = new THREE.InstancedBufferAttribute(new Float32Array(N * 4), 4).setUsage(THREE.DynamicDrawUsage), iS = new THREE.InstancedBufferAttribute(new Float32Array(N * 4).fill(-99), 4).setUsage(THREE.DynamicDrawUsage);
  g.setAttribute('iP', iP); g.setAttribute('iS', iS); g.instanceCount = N;
  const m = new THREE.ShaderMaterial({
    uniforms: { uT: FXT, ...SD },
    vertexShader: `attribute vec4 iP, iS; uniform float uT; varying vec2 vUv; varying float vK, vVZ, vSeed;
void main(){ float t = uT - iS.x, k = clamp(t / iS.y, 0.0, 1.0); vK = (t < 0.0 || t > iS.y) ? 0.0 : (1.0 - k) * (1.0 - k) * iS.z; vSeed = iS.w;
  vec4 mv = viewMatrix * vec4(iP.xyz, 1.0); mv.xy += position.xy * iP.w * (0.55 + 0.75 * sqrt(k)); vVZ = mv.z + iP.w * 0.2;
  vUv = position.xy * 2.0; gl_Position = projectionMatrix * mv; }`,
    fragmentShader: `varying vec2 vUv; varying float vK, vVZ, vSeed;
${SOFT_GLSL}
void main(){ if (vK <= 0.001) discard; float r = length(vUv);
  float core = exp(-r * r * 26.0) * 3.2 + exp(-r * r * 5.0) * 0.55;
  float a = atan(vUv.y, vUv.x) + vSeed * 6.28;
  float rays = pow(abs(sin(a * 4.0)), 26.0) + 0.6 * pow(abs(sin(a * 7.0 + 1.3)), 40.0);
  float star = rays * exp(-r * 2.6) * 0.9 + exp(-abs(vUv.y) * 34.0) * exp(-abs(vUv.x) * 2.2) * 1.3;
  float edge = smoothstep(1.0, 0.7, r);
  vec3 c = (vec3(0.9, 0.97, 1.0) * core + vec3(0.45, 0.75, 1.0) * star) * vK * edge * softVis(vVZ, 1.2);
  gl_FragColor = vec4(min(c, vec3(30.0)), 1.0); }`,
    transparent: true, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending,
  });
  const mesh = new THREE.Mesh(g, m); mesh.frustumCulled = false; mesh.renderOrder = 5; fxScene.add(mesh);
  let head = 0;
  return { spawn(p, size, power = 1, life = 0.16) { const i = head; head = (head + 1) % N; iP.setXYZW(i, p.x, p.y, p.z, size); iS.setXYZW(i, FXT.value, life, power, Math.random()); iP.needsUpdate = iS.needsUpdate = true; },
    clear() { iS.array.fill(-99); iS.needsUpdate = true; } };
})();

// ---- pressure waves: the air (the image) bends in a ring that runs out from an impact — screen-space refraction
const SHOCK = (() => {
  const list = [0, 1, 2].map(() => ({ on: false, p: V(0, 0, 0), t0: 0, speed: 30, maxR: 30, k: 1, flat: true, width: 2 }));
  const _p = V(0, 0, 0), _c = V(0, 0, 0);
  return {
    spawn(p, speed = 34, maxR = 34, k = 1, flat = true, width = 2.2) {
      const s = list.find((x) => !x.on) || list.reduce((a, b) => (a.t0 < b.t0 ? a : b));
      Object.assign(s, { on: true, t0: FXT.value, speed, maxR, k, flat, width }); s.p.copy(p);
    },
    update() {
      const u = lensPass.uniforms, tanH = Math.tan((camera.fov * Math.PI) / 360);
      list.forEach((s, i) => {
        const age = FXT.value - s.t0, R = s.maxR * (1 - Math.exp(-age * s.speed / s.maxR));
        const fade = s.on ? Math.exp(-age * 2.4) * smooth(0, 0.03, age) : 0;
        if (!s.on || fade < 0.01 || age < 0) { s.on = s.on && age < 0.001; u.uSW.value[i].w = 0; return; }
        _p.copy(s.p).project(camera);
        const dist = camera.position.distanceTo(s.p), el = Math.abs(_c.copy(camera.position).sub(s.p).normalize().y);
        u.uSW.value[i].set(_p.x * 0.5 + 0.5, _p.y * 0.5 + 0.5, R / (2 * dist * tanH), _p.z < 1 ? fade * s.k : 0);
        u.uSWs.value[i].set(Math.max(0.012, s.width / (2 * dist * tanH)), s.flat ? 1 / Math.max(0.22, el) : 1);
      });
    },
    clear() { list.forEach((s) => { s.on = false; }); lensPass.uniforms.uSW.value.forEach((v) => { v.w = 0; }); },
  };
})();

// ---- cold dome: the shell of the burst — a sphere of frozen air racing outward, eaten away by noise as it thins
const DOME = (() => {
  const m = new THREE.ShaderMaterial({
    uniforms: { uT: FXT, uAge: { value: 99 }, uR: { value: 1 }, tNoise: U.tNoise, ...SD },
    vertexShader: 'varying vec3 vN, vW, vO; varying float vVZ; void main(){ vO = position; vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xyz; vN = normalize(mat3(modelMatrix) * normal); vec4 mv = viewMatrix * w; vVZ = mv.z; gl_Position = projectionMatrix * mv; }',
    fragmentShader: `precision highp sampler3D; uniform sampler3D tNoise; uniform float uT, uAge, uR; varying vec3 vN, vW, vO; varying float vVZ;
${SOFT_GLSL}
void main(){
  vec3 v = normalize(cameraPosition - vW); float nv = abs(dot(normalize(vN), v));
  float rim = pow(1.0 - nv, 3.4);
  float n = texture(tNoise, vO * 1.7 + vec3(0.0, -uT * 0.2, 0.0)).r * 0.6 + texture(tNoise, vO * 4.3 + 0.37).r * 0.4;
  float life = clamp(uAge / 0.9, 0.0, 1.0);
  float hole = smoothstep(0.3 + life * 0.55, 0.52 + life * 0.55, n);     // only the dense wisps of the shell show, and they tear apart
  float band = smoothstep(0.0, 0.35, vO.y + 0.25);                       // nothing below the ice
  float a = rim * 1.3 * hole * band * (1.0 - life) * (1.0 - life) * softVis(vVZ, 1.5);
  vec3 c = mix(vec3(0.3, 0.62, 1.0), vec3(0.9, 0.97, 1.0), rim * hole) * a * 0.75;
  gl_FragColor = vec4(min(c, vec3(20.0)), 1.0); }`,
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
  });
  const mesh = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 28), m); mesh.frustumCulled = false; mesh.visible = false; fxScene.add(mesh);
  const st = { t0: -99, speed: 30, maxR: 30 };
  return {
    spawn(p, speed = 34, maxR = 30) { st.t0 = FXT.value; st.speed = speed; st.maxR = maxR; mesh.position.copy(p); },
    update() { const age = FXT.value - st.t0; mesh.visible = age >= 0 && age < 0.9; if (!mesh.visible) return; m.uniforms.uAge.value = age; mesh.scale.setScalar(Math.max(0.01, st.maxR * (1 - Math.exp(-age * st.speed / st.maxR)))); },
    clear() { st.t0 = -99; mesh.visible = false; },
  };
})();

// ---- gathering: motes of cold drawn in toward a point before a release (GPU-animated points on spiral paths)
const GATHER = (() => {
  const N = 420, g = new THREE.BufferGeometry(), seed = new Float32Array(N * 4), r = ICE.mulberry(311);
  for (let i = 0; i < N * 4; i++) seed[i] = r();
  g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(N * 3), 3)); g.setAttribute('aSeed', new THREE.BufferAttribute(seed, 4));
  const m = new THREE.ShaderMaterial({
    uniforms: { uT: FXT, uScale: U.scale, uC: { value: V(0, 0, 0) }, uK: { value: 0 }, uR: { value: 9 }, ...SD },
    vertexShader: `attribute vec4 aSeed; uniform float uT, uScale, uK, uR; uniform vec3 uC; varying float vA, vVZ;
void main(){
  float period = 0.7 + aSeed.y * 0.7, age = fract(uT / period + aSeed.x);
  float th = aSeed.z * 6.2832 + age * (2.2 + aSeed.w * 2.0), ph = (aSeed.w - 0.35) * 1.9;
  float rad = uR * (0.35 + 0.65 * aSeed.y) * pow(1.0 - age, 1.6);
  vec3 p = uC + vec3(cos(th) * cos(ph), sin(ph) * 0.8 + 0.1, sin(th) * cos(ph)) * rad; p.y = max(p.y, 0.05);
  vec4 mv = modelViewMatrix * vec4(p, 1.0); vVZ = mv.z;
  gl_PointSize = clamp((0.05 + 0.12 * age) * uScale / -mv.z, 1.0, 40.0);
  vA = smoothstep(0.0, 0.15, age) * (0.25 + 0.75 * age) * uK; gl_Position = projectionMatrix * mv; }`,
    fragmentShader: `varying float vA, vVZ;
${SOFT_GLSL}
void main(){ vec2 d = gl_PointCoord - 0.5; float r = length(d) * 2.0; float a = exp(-r * r * 5.0) + exp(-r * r * 40.0) * 2.0;
  gl_FragColor = vec4(vec3(0.5, 0.8, 1.0) * a * vA * softVis(vVZ, 0.25), 1.0); }`,
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
  });
  const pts = new THREE.Points(g, m); pts.frustumCulled = false; fxScene.add(pts);
  return m;
})();

// ---- light pillar: the column a slam throws up — full height on its first frame, then thinning and tearing away
const PILLAR = (() => {
  const mk = () => { const m = new THREE.ShaderMaterial({
    uniforms: { uT: FXT, uAge: { value: 99 }, uP: { value: V(0, 0, 0) }, uWH: { value: new THREE.Vector2(3, 30) }, uSeed: { value: 0 }, tNoise: U.tNoise, ...SD },
    vertexShader: `uniform vec3 uP; uniform vec2 uWH; uniform float uAge; varying vec2 vUv; varying float vVZ;
void main(){ vUv = uv; vec3 tc = cameraPosition - uP; tc.y = 0.0; vec3 right = normalize(cross(vec3(0.0, 1.0, 0.0), tc));
  float w = uWH.x * (1.0 + 2.2 * exp(-uAge * 22.0)) * (1.0 + 2.5 * (1.0 - uv.y) * (1.0 - uv.y) * exp(-uAge * 5.0));
  vec3 p = uP + right * position.x * w + vec3(0.0, uv.y * uWH.y, 0.0); vec4 mv = viewMatrix * vec4(p, 1.0); vVZ = mv.z; gl_Position = projectionMatrix * mv; }`,
    fragmentShader: `precision highp sampler3D; uniform sampler3D tNoise; uniform float uT, uAge, uSeed; varying vec2 vUv; varying float vVZ;
${SOFT_GLSL}
void main(){ float x = vUv.x * 2.0 - 1.0, k = clamp(uAge / 0.9, 0.0, 1.0);
  float st = texture(tNoise, vec3(x * 0.35 + uSeed, vUv.y * 0.9 - uT * 1.6, uSeed * 3.0)).r;
  float core = exp(-x * x * 60.0) * 2.6 + exp(-x * x * 9.0) * 0.7 * (0.5 + st);
  float tear = smoothstep(k * 1.1 - 0.2, k * 1.1 + 0.15, st * 0.8 + (1.0 - abs(x)) * 0.35);
  float vert = (1.0 - smoothstep(0.45, 1.0, vUv.y)) * smoothstep(0.0, 0.03, vUv.y);
  float I = (uAge < 0.05 ? 1.7 : exp(-(uAge - 0.05) * 4.2)) * tear * vert * softVis(vVZ, 1.0);
  vec3 c = mix(vec3(0.25, 0.6, 1.0), vec3(0.92, 0.98, 1.0), clamp(core * 0.5, 0.0, 1.0)) * core * I;
  gl_FragColor = vec4(min(c, vec3(24.0)), 1.0); }`,
    transparent: true, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide });
    const mesh = new THREE.Mesh(new THREE.PlaneGeometry(1, 1, 1, 12), m); mesh.frustumCulled = false; mesh.visible = false; fxScene.add(mesh); return { mesh, m, t0: -99 }; };
  const pool = [mk(), mk(), mk()];
  return {
    spawn(p, h = 28, w = 2.6) { const o = pool.reduce((a, b) => (a.t0 < b.t0 ? a : b)); o.t0 = FXT.value; o.m.uniforms.uP.value.copy(p).setY(0); o.m.uniforms.uWH.value.set(w, h); o.m.uniforms.uSeed.value = Math.random(); },
    update() { for (const o of pool) { const age = FXT.value - o.t0; o.mesh.visible = age >= 0 && age < 0.9; o.m.uniforms.uAge.value = age; } },
    clear() { for (const o of pool) { o.t0 = -99; o.mesh.visible = false; } },
  };
})();
// ---- slash wave: a ground-hugging crescent thrown off a sweep — at full size on its first frame, racing out, torn from behind
const WAVE = (() => {
  const geo = new THREE.RingGeometry(0.66, 1.0, 56, 3, Math.PI * 0.5 - 1.25, 2.5); geo.rotateX(-Math.PI / 2);
  const mk = () => { const m = new THREE.ShaderMaterial({
    uniforms: { uT: FXT, uAge: { value: 99 }, uLife: { value: 0.55 }, uSeed: { value: 0 }, tNoise: U.tNoise, ...SD },
    vertexShader: 'varying vec3 vL; varying float vVZ; void main(){ vL = position; vec4 mv = modelViewMatrix * vec4(position, 1.0); vVZ = mv.z; gl_Position = projectionMatrix * mv; }',
    fragmentShader: `precision highp sampler3D; uniform sampler3D tNoise; uniform float uT, uAge, uLife, uSeed; varying vec3 vL; varying float vVZ;
${SOFT_GLSL}
void main(){ float r = length(vL.xz), e = clamp((r - 0.66) / 0.34, 0.0, 1.0), a = atan(vL.x, -vL.z), k = clamp(uAge / uLife, 0.0, 1.0);
  float n = texture(tNoise, vec3(a * 0.9 + uSeed, r * 2.2 - uT * 0.5, uSeed * 5.0)).r;
  float ends = smoothstep(1.25, 0.55, abs(a));
  float tear = smoothstep(k * 1.3 - 0.35, k * 1.3, e * 0.75 + n * 0.5);          // eaten from the inside edge outward
  float edge = pow(e, 5.0), body = e * e * (0.35 + 0.65 * smoothstep(0.35, 0.7, n));
  float I = (uAge < 0.04 ? 1.6 : 1.0 - k * k) * ends * tear * softVis(vVZ, 0.8);
  vec3 c = (vec3(0.14, 0.42, 1.0) * body * 1.4 + vec3(0.9, 0.98, 1.0) * edge * 3.2) * I;
  gl_FragColor = vec4(min(c, vec3(24.0)), 1.0); }`,
    transparent: true, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide });
    const mesh = new THREE.Mesh(geo, m); mesh.frustumCulled = false; mesh.visible = false; fxScene.add(mesh); return { mesh, m, t0: -99, o: V(0, 0, 0), d: V(0, 0, 1), r0: 5, r1: 11, travel: 9, life: 0.55 }; };
  const pool = [mk(), mk(), mk()];
  return {
    spawn(origin, dir, r0 = 5.5, r1 = 11, travel = 9, life = 0.55) { const w = pool.reduce((a, b) => (a.t0 < b.t0 ? a : b)); Object.assign(w, { t0: FXT.value, r0, r1, travel, life }); w.o.copy(origin); w.d.copy(dir).setY(0).normalize();
      w.m.uniforms.uSeed.value = Math.random(); w.m.uniforms.uLife.value = life; w.mesh.rotation.set(0, Math.atan2(-w.d.x, -w.d.z), 0); },
    update() { for (const w of pool) { const age = FXT.value - w.t0; w.mesh.visible = age >= 0 && age < w.life; if (!w.mesh.visible) continue; const u = 1 - Math.pow(1 - age / w.life, 2.2);
      w.m.uniforms.uAge.value = age; w.mesh.scale.setScalar(mix(w.r0, w.r1, u)); w.mesh.position.copy(w.o).addScaledVector(w.d, w.travel * u).setY(0.45); } },
    clear() { for (const w of pool) { w.t0 = -99; w.mesh.visible = false; } },
  };
})();

// ---- the player stand-in: neutral mannequin, 5 studs tall, faces the boss
const DUMMY = (() => {
  const g = new THREE.Group();
  const mat = new THREE.MeshStandardMaterial({ color: 0x8d9aac, roughness: 0.55, metalness: 0.1, emissive: 0x000000 });
  const part = (geo, x, y, z, rx = 0, rz = 0) => { const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); m.rotation.set(rx, 0, rz); m.castShadow = true; g.add(m); return m; };
  const H = AVATAR * STUD;                                                        // 1.4 m
  part(new THREE.CapsuleGeometry(0.17, 0.32, 4, 10), 0, H * 0.62, 0);               // torso
  part(new THREE.SphereGeometry(0.13, 16, 12), 0, H * 0.9, 0);                     // head
  part(new THREE.CapsuleGeometry(0.06, 0.34, 4, 8), -0.24, H * 0.6, 0, 0, 0.12);    // arms
  part(new THREE.CapsuleGeometry(0.06, 0.34, 4, 8), 0.24, H * 0.6, 0, 0, -0.12);
  part(new THREE.CapsuleGeometry(0.075, 0.38, 4, 8), -0.09, H * 0.22, 0);          // legs
  part(new THREE.CapsuleGeometry(0.075, 0.38, 4, 8), 0.09, H * 0.22, 0);
  const ringM = new THREE.MeshBasicMaterial({ color: 0x7fd6ff, transparent: true, opacity: 0.55, depthWrite: false });
  const ring = new THREE.Mesh(new THREE.RingGeometry(0.42, 0.48, 48), ringM); ring.rotation.x = -Math.PI / 2; ring.position.y = 0.03; g.add(ring);
  g.position.set(0, 0, 9.5); g.rotation.y = Math.PI;
  g.visible = false;
  scene.add(g);
  return { g, mat, ring, hitT: -99, frost: 0, stagger: 0, base: g.position.clone(), H };
})();
const dmgLayer = (() => { const d = document.createElement('div'); d.className = 'dmg-layer'; stage.appendChild(d); return d; })();
const DMG = [];
function damage(amount, kind = 'hit', merge = false) {
  DUMMY.hitT = FXT.value;
  const last = DMG[DMG.length - 1];
  if (merge && last && last.merge && FXT.value - last.t0 < 0.12) {          // rapid shard hits add up into one number
    last.sum += amount; last.el.textContent = last.sum.toLocaleString('ko-KR'); last.t0 = FXT.value; if (kind === 'crit') last.el.className = 'dmg crit';
    return;
  }
  if (kind !== 'cold') DUMMY.stagger = 1;
  const el = document.createElement('div');
  el.className = 'dmg ' + kind; el.textContent = (kind === 'cold' ? '❄ ' : '') + amount.toLocaleString('ko-KR');
  dmgLayer.appendChild(el);
  const recent = DMG.filter((d) => FXT.value - d.t0 < 0.35).length;
  DMG.push({ el, t0: FXT.value, x: (recent % 2 ? 1 : -1) * Math.min(1.4, 0.25 + recent * 0.18) + (Math.random() - 0.5) * 0.2, y: Math.min(1.8, recent * 0.32), kind, merge, sum: amount });
}
function updateDamage() {
  const p = new THREE.Vector3();
  for (let i = DMG.length - 1; i >= 0; i--) {
    const d = DMG[i], age = FXT.value - d.t0;
    if (age > 1.3) { d.el.remove(); DMG.splice(i, 1); continue; }
    p.copy(DUMMY.g.position).add(V(d.x, DUMMY.H + 0.35 + (d.y || 0) + age * 0.9, 0)).project(camera);
    const w = stage.clientWidth, h = stage.clientHeight;
    d.el.style.transform = `translate(${((p.x * 0.5 + 0.5) * w).toFixed(1)}px, ${((-p.y * 0.5 + 0.5) * h).toFixed(1)}px) translate(-50%, -50%) scale(${(1 + 0.6 * Math.exp(-age * 9)).toFixed(3)})`;
    d.el.style.opacity = String(Math.min(1, (1.3 - age) / 0.35));
    d.el.hidden = p.z > 1;
  }
}
function updateDummy(dt) {
  const age = FXT.value - DUMMY.hitT;
  const flash = Math.exp(-age * 9);
  DUMMY.stagger = Math.max(0, DUMMY.stagger - dt * 2.4);
  const st = DUMMY.stagger;
  DUMMY.g.rotation.x = -Math.sin(st * Math.PI) * 0.35;
  DUMMY.mat.emissive.setRGB(0.9 * flash + 0.25 * DUMMY.frost, 0.35 * flash + 0.5 * DUMMY.frost, 0.3 * flash + 0.75 * DUMMY.frost);
  DUMMY.mat.color.setRGB(mix(0.55, 0.85, DUMMY.frost), mix(0.6, 0.93, DUMMY.frost), mix(0.67, 1.0, DUMMY.frost));
  DUMMY.ring.material.opacity = 0.35 + 0.4 * flash;
}
function shardHitTest(c) {
  if (c.hit || !DUMMY.g.visible) return;
  const d = DUMMY.g.position;
  const dx = c.p.x - d.x, dz = c.p.z - d.z;
  if (dx * dx + dz * dz < 0.5 * 0.5 + c.s * c.s && c.p.y < DUMMY.H + 0.3) {
    c.hit = true;
    if ((ATK && ATK.shardHits !== undefined ? ++ATK.shardHits : 1) <= 8) damage(Math.round(60 + Math.random() * 50), Math.random() < 0.2 ? 'crit' : 'hit', true);
    for (let i = 0; i < 14; i++) SPARK.spawn(c.p, V((Math.random() - 0.5) * 6, Math.random() * 4, (Math.random() - 0.5) * 6), 0.6 + Math.random() * 0.5, 0.05, 2.2);
    c.v.multiplyScalar(-0.15); c.life = Math.min(c.life, FXT.value - c.t0 + 0.6);
  }
}

// ---- attack 4 FX: eye energy wisps, converging aura, blast shell, light
const EYEFX = (() => {
  const N = 700;
  const g = new THREE.BufferGeometry();
  const seed = new Float32Array(N * 4); const r = ICE.mulberry(77);
  for (let i = 0; i < N * 4; i++) seed[i] = r();
  g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(N * 3), 3));
  g.setAttribute('aSeed', new THREE.BufferAttribute(seed, 4));
  const m = new THREE.ShaderMaterial({
    uniforms: { uT: FXT, uScale: U.scale, uEyeL: { value: V(0, 0, 0) }, uEyeR: { value: V(0, 0, 0) }, uBack: { value: V(0, 0, -1) }, uSide: { value: V(1, 0, 0) }, uK: { value: 0 }, tNoise: U.tNoise, ...SD },
    vertexShader: `precision highp sampler3D; attribute vec4 aSeed; uniform float uT, uScale, uK; uniform vec3 uEyeL, uEyeR, uBack, uSide; uniform sampler3D tNoise; varying float vA, vB, vVZ;
void main(){
  float period = 0.5 + aSeed.y * 0.55;
  float age = fract(uT / period + aSeed.x);
  float sgn = aSeed.z < 0.5 ? -1.0 : 1.0;
  vec3 eye = aSeed.z < 0.5 ? uEyeL : uEyeR;
  vec3 n = vec3(texture(tNoise, vec3(aSeed.w, age * 0.6, uT * 0.07)).r, texture(tNoise, vec3(age * 0.6, aSeed.w, uT * 0.07 + 0.3)).r, texture(tNoise, vec3(uT * 0.07, age * 0.6, aSeed.w + 0.6)).r) - 0.5;
  vec3 dir = normalize(uSide * sgn * 0.62 + uBack);
  vec3 p = eye + dir * age * (1.0 + aSeed.y * 1.3) + vec3(0.0, age * age * 1.5 + age * 0.3, 0.0) + n * age * age * 1.6;
  vec4 mv = modelViewMatrix * vec4(p, 1.0);
  gl_PointSize = clamp((0.035 + age * 0.2) * uScale / -mv.z, 1.0, 48.0); vVZ = mv.z;
  vA = (1.0 - age) * (1.0 - age) * smoothstep(0.0, 0.04, age) * uK; vB = age;
  gl_Position = projectionMatrix * mv; }`,
    fragmentShader: `varying float vA, vB, vVZ;
${SOFT_GLSL}
void main(){ vec2 d = gl_PointCoord - 0.5; float r = length(d) * 2.0; float a = smoothstep(1.0, 0.0, r);
  gl_FragColor = vec4(mix(vec3(0.7, 0.93, 1.0), vec3(0.1, 0.42, 1.0), smoothstep(0.0, 0.3, vB)) * a * a * vA * 1.9 * softVis(vVZ, 0.12), 1.0); }`,
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
  });
  const pts = new THREE.Points(g, m); pts.frustumCulled = false; fxScene.add(pts);
  return m;
})();
const fxLight = new THREE.PointLight(0xbfe0ff, 0, 60, 2); scene.add(fxLight);

// ---- lightning: branching discharge arcs drawn as camera-facing ribbons, re-struck every few frames
const hash1 = (x) => { const v = Math.sin(x * 127.1 + 311.7) * 43758.5453; return v - Math.floor(v); };
const BOLTS = (() => {
  const MAXB = 30, LINES = 3, SEG = 16, NSEG = MAXB * LINES * SEG, NV = NSEG * 4;
  const g = new THREE.BufferGeometry();
  const A = new Float32Array(NV * 3), Bq = new Float32Array(NV * 3), Sd = new Float32Array(NV * 2), K = new Float32Array(NV * 2);
  for (let s = 0; s < NSEG; s++) for (let c = 0; c < 4; c++) { Sd[(s * 4 + c) * 2] = c & 1 ? 1 : -1; Sd[(s * 4 + c) * 2 + 1] = c >> 1; }
  const idx = new Uint32Array(NSEG * 6);
  for (let s = 0; s < NSEG; s++) { const v = s * 4; idx.set([v, v + 2, v + 1, v + 1, v + 2, v + 3], s * 6); }
  g.setIndex(new THREE.BufferAttribute(idx, 1));
  const aA = new THREE.BufferAttribute(A, 3).setUsage(THREE.DynamicDrawUsage), aB = new THREE.BufferAttribute(Bq, 3).setUsage(THREE.DynamicDrawUsage), aK = new THREE.BufferAttribute(K, 2).setUsage(THREE.DynamicDrawUsage);
  g.setAttribute('position', aA); g.setAttribute('aB', aB); g.setAttribute('aS', new THREE.BufferAttribute(Sd, 2)); g.setAttribute('aK', aK);
  const m = new THREE.ShaderMaterial({
    uniforms: { ...SD },
    vertexShader: `attribute vec3 aB; attribute vec2 aS, aK; varying float vX, vI, vVZ;
void main(){
  vec3 d = aB - position; float L = length(d);
  vec3 base = mix(position, aB, aS.y);
  if (L > 1e-5) base += d / L * (aS.y * 2.0 - 1.0) * aK.y * 0.2;
  vec3 side = cross(d, cameraPosition - base); float sl = length(side);
  side = sl > 1e-6 ? side / sl : vec3(0.0);
  vec4 mv = viewMatrix * vec4(base + side * aK.y * aS.x, 1.0);
  vX = aS.x; vI = L > 1e-5 ? aK.x : 0.0; vVZ = mv.z;
  gl_Position = projectionMatrix * mv; }`,
    fragmentShader: `varying float vX, vI, vVZ;
${SOFT_GLSL}
void main(){
  if (vI <= 0.001) discard;
  float x2 = vX * vX;
  float core = exp(-x2 * 70.0), inner = exp(-x2 * 16.0), halo = exp(-x2 * 4.0);
  vec3 c = vec3(0.9, 0.95, 1.0) * core * 2.3 + vec3(0.5, 0.68, 1.0) * inner * 0.45 + vec3(0.26, 0.42, 1.0) * halo * 0.12;
  c *= vI * softVis(vVZ, 0.35);
  gl_FragColor = vec4(c.r == c.r ? min(c, vec3(24.0)) : vec3(0.0), 1.0);
}`,
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
  });
  const mesh = new THREE.Mesh(g, m); mesh.frustumCulled = false; fxScene.add(mesh);
  const list = []; for (let i = 0; i < MAXB; i++) list.push({ on: false, lines: [], i });
  const rnd = Math.random;
  const perp = (d) => (Math.abs(d.y) < 0.9 ? V(0, 1, 0) : V(1, 0, 0)).cross(d).normalize();
  function path(a, b, rough, levels = 4) {
    let pts = [a.clone(), b.clone()];
    for (let l = 0; l < levels; l++) {
      const np = [pts[0]];
      for (let i = 0; i < pts.length - 1; i++) {
        const p0 = pts[i], p1 = pts[i + 1], d = p1.clone().sub(p0); const len = d.length(); if (len > 1e-6) d.multiplyScalar(1 / len);
        const u = perp(d), w = d.clone().cross(u), ang = rnd() * 6.283, r = (rnd() - 0.5) * 2 * len * rough;
        const mid = p0.clone().add(p1).multiplyScalar(0.5).addScaledVector(u, Math.cos(ang) * r).addScaledVector(w, Math.sin(ang) * r);
        if (mid.y < 0.04) mid.y = 0.04;
        np.push(mid, p1);
      }
      pts = np;
    }
    return pts;
  }
  function strike(b) {
    const a = b.src.clone().add(V(rnd() - 0.5, rnd() - 0.5, rnd() - 0.5).multiplyScalar(b.jit * 0.4));
    const e = b.dst.clone().add(V(rnd() - 0.5, (rnd() - 0.5) * 0.3, rnd() - 0.5).multiplyScalar(b.jit));
    if (b.ground) e.y = 0.03;
    const main = path(a, e, b.rough);
    b.lines = [{ pts: main, w: b.w, k: 1 }];
    const L = a.distanceTo(e);
    for (let j = 0; j < b.nb; j++) {
      const i0 = 3 + Math.floor(rnd() * 10), st = main[i0];
      const dir = main[Math.min(16, i0 + 3)].clone().sub(st).normalize().add(V(rnd() - 0.5, (rnd() - 0.5) * 0.7, rnd() - 0.5).multiplyScalar(1.4)).normalize();
      const en = st.clone().addScaledVector(dir, L * (0.16 + rnd() * 0.3)); if (en.y < 0.04) en.y = 0.04;
      b.lines.push({ pts: path(st, en, b.rough * 1.15), w: b.w * 0.5, k: 0.55 });
    }
    b.next = FXT.value + 0.04 + rnd() * 0.07;
  }
  const api = {
    list,
    spawn(o) {
      const b = list.find((x) => !x.on) || list.reduce((x, y) => (x.t0 < y.t0 ? x : y));
      Object.assign(b, { on: true, t0: FXT.value, life: 0.4, w: 0.3, rough: 0.2, nb: 2, jit: 0.5, peak: 1, ground: false, struck: false, seed: rnd() * 1000 }, o);
      strike(b); return b;
    },
    clear() { list.forEach((b) => { b.on = false; }); api.update(); },
    level: 0, centre: V(0, 0, 0),
    update() {
      let tot = 0; const cen = V(0, 0, 0);
      for (const b of list) {
        const age = FXT.value - b.t0;
        if (b.on && age > b.life) b.on = false;
        let I = 0;
        if (b.on && age >= 0) {
          if (FXT.value >= b.next) strike(b);
          if (b.ground && !b.struck) { b.struck = true; if (b.onStrike) b.onStrike(b); }
          const env = smooth(0, 0.015, age) * (1 - smooth(b.life * 0.4, b.life, age));
          I = env * b.peak * (hash1(Math.floor(FXT.value * 34) + b.seed) > 0.28 ? 1 : 0.15);
          tot += I; cen.addScaledVector(b.lines[0].pts[8], I);
        }
        for (let l = 0; l < LINES; l++) {
          const ln = I > 0 ? b.lines[l] : null;
          for (let sg = 0; sg < SEG; sg++) {
            const v0 = ((b.i * LINES + l) * SEG + sg) * 4;
            if (!ln) { for (let c = 0; c < 4; c++) K[(v0 + c) * 2] = 0; continue; }
            const p0 = ln.pts[sg], p1 = ln.pts[sg + 1];
            for (let c = 0; c < 4; c++) {
              const v = v0 + c;
              A[v * 3] = p0.x; A[v * 3 + 1] = p0.y; A[v * 3 + 2] = p0.z; Bq[v * 3] = p1.x; Bq[v * 3 + 1] = p1.y; Bq[v * 3 + 2] = p1.z;
              K[v * 2] = I * ln.k; K[v * 2 + 1] = ln.w;
            }
          }
        }
      }
      aA.needsUpdate = aB.needsUpdate = aK.needsUpdate = true;
      api.level = tot; if (tot > 0) api.centre.copy(cen.multiplyScalar(1 / tot));
      return tot;
    },
  };
  return api;
})();
// random points on the armour (bones are inside the body; the soft depth test hides the part of an arc inside it)
const BODY_BONES = ['Spine2', 'Spine1', 'Spine', 'Neck', 'Head', 'LeftShoulder', 'RightShoulder', 'LeftArm', 'LeftForeArm', 'LeftHand', 'RightArm', 'RightForeArm', 'RightHand', 'Hips', 'LeftUpLeg', 'RightUpLeg', 'LeftLeg', 'RightLeg'];
function bodyPoint(upper = false) {
  const names = upper ? BODY_BONES.slice(0, 13) : BODY_BONES;
  const bn = B[names[Math.floor(Math.random() * names.length)]] || B.Spine2;
  return bn.getWorldPosition(new THREE.Vector3()).add(V(Math.random() - 0.5, Math.random() - 0.5, Math.random() - 0.5).multiplyScalar(0.9));
}
function axeWorldPoint(local) { const w = weaponWorld(); return local.clone().multiplyScalar(WS * S).applyQuaternion(w.Q).add(w.O); }
// make every combat material compile before the first swing (hidden props included)
const _warm = [];
function warmupFX(on) {
  if (on) getActions();                                   // build the actions now (they pose the live rig while authoring the arcs)
  if (on) for (const o of [DUMMY.g, ...DECALS.map((d) => d.mesh)]) { _warm.push([o, o.visible]); o.visible = true; }
  else { _warm.forEach(([o, v]) => { o.visible = v; }); _warm.length = 0; }
}

// ================================================================ the four actions (authored parameter keys)
let ACTIONS = null;
function unwrapKeys(keys) {
  let prev = null;
  for (const k of keys) {
    if (!k.wa) continue;
    if (prev) for (const i of [0, 2]) { while (k.wa[i] - prev[i] > 180) k.wa[i] -= 360; while (k.wa[i] - prev[i] < -180) k.wa[i] += 360; }
    prev = k.wa;
  }
  return keys;
}
function getActions() {
  if (ACTIONS) return ACTIONS;
  const kq = kingAxeQuat(), khq = kq.clone().multiply(WEAPON_Q0.clone().invert());
  const KH = kingHand(khq, KING.slide, WEAPON_P0).multiplyScalar(1 / S).toArray();
  const KW = axeAngles(KING.axis, KING.edge);
  const footY = FOOT.GUARD.lp.y / S;
  const LF = [FOOT.GUARD.lp.x / S + 0.1, FOOT.GUARD.lp.z / S + 0.05, 0, 0], RF = [FOOT.GUARD.rp.x / S - 0.08, FOOT.GUARD.rp.z / S, 0, 0];
  const KB = axeBasis(KW[0], KW[1], KW[2]);
  const IDLE = { root: [0, 0, 0], ry: 0, hp: [0, 0, 0], hr: [0, 0, 0], sp: [-6.5, 6, 0], nk: [11, 13], lf: LF, rf: RF, lfa: LF, rfa: RF, air: 0, ad: KB.dir.toArray(), ae: KB.edge.toArray(), aw: 0,
    rh: KH, wa: KW.slice(), sl: KING.slide, lw: 0, ld: 0, lh: KING.fist.toArray(), per: [-1, -0.5, -0.4], pel: [1, -0.6, -0.2], fg: [1, 1.12] };
  const idle = (t, extra = {}) => ({ t, ...IDLE, wa: KW.slice(), ...extra });

  // Overhead chop with a locked wrist: the whole arm swings from the shoulder. For each key the body is posed with the
  // live rig, the real shoulder is read back, the hand is put on an arc around it at arm angle a (0 = forward, 90 = up),
  // and the haft keeps a fixed angle to the arm (a + alpha). With {ground} the angle is searched so the edge just bites
  // the ice at that world height.
  const saved = { p: model.position.clone(), q: model.quaternion.clone(), b: bones.map((b) => [b.quaternion.clone(), b.position.clone(), b.scale.clone()]) };
  const armArc = (ctx, key, a, o = {}) => {
    const alpha = o.alpha ?? 35, psi = o.psi ?? -3, reach = o.reach ?? 0.74, sl = o.sl ?? -1.0;
    const P = freshParams(), src = { ...IDLE, ...ctx, ...key };
    for (const f in FIELDS) { const v = Array.isArray(src[f]) ? src[f] : [src[f]]; for (let i = 0; i < FIELDS[f]; i++) P[f][i] = v[i] ?? 0; }
    const place = (aa) => {
      const d = V(Math.sin(psi * D2R) * Math.cos(aa * D2R), Math.sin(aa * D2R), Math.cos(psi * D2R) * Math.cos(aa * D2R));
      P.wa[0] = psi; P.wa[1] = aa + alpha; P.wa[2] = 180; P.sl[0] = sl;
      for (let it = 0; it < 2; it++) {
        solveRig(P, 0); giant.updateMatrixWorld(true);
        const sh = model.worldToLocal(B.RightArm.getWorldPosition(new THREE.Vector3()));
        const rh = sh.addScaledVector(d, reach); P.rh[0] = rh.x; P.rh[1] = rh.y; P.rh[2] = rh.z;
      }
      solveRig(P, 0); giant.updateMatrixWorld(true);
      const tipY = AXE_PTS.tip.clone().multiplyScalar(WS * S).applyQuaternion(B.Weapon.getWorldQuaternion(new THREE.Quaternion())).add(B.Weapon.getWorldPosition(new THREE.Vector3())).y;
      return { rh: P.rh.slice(), tipY };
    };
    let aa = a;
    if (o.ground !== undefined) {
      let lo = -85, hi = 25;                                            // tip height falls as the arm drops
      for (let i = 0; i < 18; i++) { const m = (lo + hi) / 2; if (place(m).tipY > o.ground) hi = m; else lo = m; }
      aa = (lo + hi) / 2;
    }
    const r = place(aa);
    return { ...key, rh: r.rh.map((v) => +v.toFixed(4)), wa: [psi, +(aa + alpha).toFixed(2), 180], sl };
  };

  // ---- vector-mode authoring (model space; the boss faces +z, his left is +x). Two hands on the haft: right hand at
  // haft position yR, left hand gap further toward the head; M = point between the hands, d = haft direction toward the
  // head, lead = where the big edge faces (the direction the blade is travelling).
  const OFF0 = WEAPON_P0.clone().applyQuaternion(WEAPON_Q0.clone().invert()).multiplyScalar(-1 / WS);
  const tipModel = (rh, d, e, sl) => {
    const ax = axeFromParams({ rh, ad: d, ae: e, aw: [1], sl: [sl], wa: [0, 0, 0] }, new THREE.Matrix4().makeScale(S, S, S), new THREE.Quaternion());
    return axePoint(ax, AXE_PTS.tip).multiplyScalar(1 / S);
  };
  const G = (M, d, lead, o = {}) => {
    const gap = o.gap ?? 0.45, yR = Math.max(o.yR ?? -0.45, -1.08 - Math.min(0, gap));
    const dn = v3(d).normalize(), en = v3(lead); en.addScaledVector(dn, -en.dot(dn)).normalize();
    const sl = yR - OFF0.y, ld = yR + gap - GRIP.GUARD.p.y;
    const m = v3(M), rhOf = (mm) => mm.clone().addScaledVector(dn, -gap * WS * 0.5);
    if (o.ground !== undefined) {                                   // grip height that makes the edge just bite the ice
      let lo = 0.2, hi = 3.6;
      for (let i = 0; i < 26; i++) { const mid = (lo + hi) / 2; m.y = mid; if (tipModel(rhOf(m).toArray(), dn.toArray(), en.toArray(), sl).y * S > o.ground) hi = mid; else lo = mid; }
      m.y = (lo + hi) / 2;
    }
    return { rh: rhOf(m).toArray().map((v) => +v.toFixed(4)), ad: dn.toArray(), ae: en.toArray(), aw: 1, sl, lw: o.lw ?? 1, ld };
  };
  const rotF = (f, ry, rz = 0, lift = 0) => { const a = ry * D2R, c = Math.cos(a), sn2 = Math.sin(a); return [f[0] * c + f[1] * sn2, -f[0] * sn2 + f[1] * c + rz, f[2] + ry, lift]; };

  // ---------- attack 1: the reference combo. Two-handed guard -> step in, overhead slam into the ice (hold) -> rip it
  // out to the left, over the head and down the right -> rising diagonal slash -> full turn with the axe trailing low,
  // finishing in a low sweep -> over the shoulders, straight up, and a final drive into the ice -> crouched finish.
  // keys can give the hands in TORSO space (origin between the shoulders, x = his left, y = up the spine, z = out of the
  // chest), so the grip rides with the bent/twisted upper body instead of the feet. Resolved once against the live rig.
  const torsoResolve = (keys) => {
    const tr = buildTracks(keys);
    const W = (n) => model.worldToLocal(B[n].getWorldPosition(new THREE.Vector3()));
    if (TORSO_YAW === null) {                                        // the guard stance carries the shoulders ~27 deg turned
      const P0 = freshParams(); for (const f in FIELDS) { const v = Array.isArray(IDLE[f]) ? IDLE[f] : [IDLE[f]]; for (let i = 0; i < FIELDS[f]; i++) P0[f][i] = v[i] ?? 0; }
      solveRig(P0, 0); giant.updateMatrixWorld(true);
      const sv = W('LeftArm').sub(W('RightArm')); TORSO_YAW = Math.atan2(sv.z, sv.x);
    }
    for (const k of keys) {
      if (!k.T) continue;
      const P = evalParams(tr, k.t, freshParams());
      solveRig(P, k.t); giant.updateMatrixWorld(true);
      const rs = W('RightArm'), ls = W('LeftArm'), up = W('Neck').sub(W('Hips')).normalize();
      const c = rs.clone().add(ls).multiplyScalar(0.5), x = ls.clone().sub(rs).applyAxisAngle(up, TORSO_YAW).normalize();
      const z = new THREE.Vector3().crossVectors(x, up).normalize(), y = new THREE.Vector3().crossVectors(z, x);
      const tv = (v, o0) => (o0 ? c.clone() : V(0, 0, 0)).addScaledVector(x, v[0]).addScaledVector(y, v[1]).addScaledVector(z, v[2]);
      const { M, d, lead, o = {} } = k.T;
      const m = tv(M, true); let dd = tv(d).normalize(), ll = tv(lead);
      if (o.ground !== undefined) {                                 // pitch the haft until the edge just bites the ice
        const gap = o.gap ?? 0.45, yR = o.yR ?? -0.45, sl = yR - OFF0.y;
        const axis = new THREE.Vector3().crossVectors(dd, V(0, 1, 0)).normalize();
        const at = (b) => { const q = new THREE.Quaternion().setFromAxisAngle(axis, b); const d2 = dd.clone().applyQuaternion(q), l2 = ll.clone().applyQuaternion(q);
          l2.addScaledVector(d2, -l2.dot(d2)).normalize(); const rh = m.clone().addScaledVector(d2, -gap * WS * 0.5);
          return { d2, l2, y: tipModel(rh.toArray(), d2.toArray(), l2.toArray(), sl).y * S + P.root[1] * S }; };
        let lo = -1.3, hi = 0.9;
        for (let i = 0; i < 26; i++) { const mid = (lo + hi) / 2; if (at(mid).y > o.ground) hi = mid; else lo = mid; }
        const r = at((lo + hi) / 2); dd = r.d2; ll = r.l2;
      }
      Object.assign(k, G(m.toArray(), dd.toArray(), ll.toArray(), { ...o, ground: undefined }));
      delete k.T;
    }
    return keys;
  };
  const tk = (M, d, lead, o) => ({ T: { M, d, lead, o } });
  const R1 = 0.35, LFs = [0.58, 0.45, 12], RFs = [-0.58, -0.35, -18];
  const a1 = {
    name: '연속 베기', dur: 7.75, userDist: 8.0,
    keys: torsoResolve([
      { ...idle(0), aw: 1 },
      { t: 0.35, ...tk([-0.04, -0.33, 0.47], [0.55, 0.75, 0.35], [0.3, 0, 1], { yR: -0.8, gap: 0.55 }), hp: [0, -0.12, 0], hr: [0, 6, 0], sp: [2, 12, 0], nk: [6, -8],
        lf: [0.62, 0.42, 15, 0], rf: [-0.6, -0.3, -22, 0], per: [-1, -0.6, -0.3], pel: [1, -0.7, -0.3] },
      { t: 0.58, ...tk([-0.03, 0.33, 0.47], [0.15, 1, -0.25], [0, 0, 1], { yR: -0.85 }), sp: [-8, -16, 0], hr: [-2, -10, 0], hp: [0, -0.1, -0.04], nk: [-4, 10], lf: [0.62, 0.66, 14, 0.12] },
      { t: 0.78, root: [0, 0, 0.18], ...tk([-0.05, 0.46, 0.36], [0.05, 0.85, -0.53], [0, 0, 1], { yR: -0.85 }), sp: [-22, -27, 0], hr: [-8, -16, 0], hp: [0, -0.12, -0.14], nk: [-12, 16],
        lf: [0.62, 1.05, 12, 0], rf: [-0.6, -0.25, -20, 0] },
      { t: 0.9, ...tk([-0.05, 0.41, 0.41], [0.0, 0.8, 0.6], [0, -0.6, 0.8], { yR: -0.8 }), sp: [-4, -8, 0], hr: [0, -4, 0], hp: [0, -0.14, 0.04], nk: [0, 4] },
      { t: 0.97, root: [0, 0, 0.28], ...tk([-0.06, 0.1, 0.57], [0.02, 0.15, 0.99], [0, -1, 0], { yR: -0.6 }), sp: [8, 0, 0], hr: [5, 2, 0], hp: [0, -0.25, 0.1], nk: [6, 0] },
      { t: 1.04, mode: 'hit', root: [0, 0, R1], ...tk([-0.22, -0.33, 0.48], [0.22, -0.2, 0.95], [0, -1, 0], { ground: -0.3 }), hp: [0, -0.45, 0.14], hr: [10, 6, 0], sp: [18, 6, 0], nk: [12, -4],
        rf: [-0.58, -0.15, -18, 0], per: [-1, -0.5, 0], pel: [0.6, -1, 0.2] },
      { t: 1.5, ...tk([-0.22, -0.32, 0.48], [0.22, -0.2, 0.95], [0, -1, 0], { ground: -0.25 }), hp: [0, -0.43, 0.13], sp: [16, 6, 0], nk: [10, -4] },
      { t: 1.72, ...tk([0.08, -0.37, 0.44], [0.75, -0.18, 0.62], [1, 0.3, -0.5], { gap: 0.14, yR: -0.62 }), sp: [10, 28, 0], hr: [4, 18, 0], hp: [0, -0.36, 0.08], nk: [6, -18] },
      { t: 1.934, ...tk([0.1, 0.0, 0.57], [0.7, 0.68, 0.2], [0, 1, -0.2], { gap: 0.14, yR: -0.62 }), sp: [0, 22, 0], hr: [0, 12, 0], hp: [0, -0.22, 0.04], nk: [-2, -12] },
      { t: 2.117, ...tk([0.0, 0.44, 0.37], [-0.15, 0.98, -0.1], [-1, 0, 0], { gap: 0.14, yR: -0.62 }), sp: [-8, 4, 0], hr: [-2, 2, 0], hp: [0, -0.12, 0], nk: [-6, -2] },
      { t: 2.269, ...tk([-0.1, 0.29, 0.5], [-0.9, 0.3, 0.1], [0, -1, 0], { gap: 0.14, yR: -0.62 }), sp: [-4, -16, 0], hr: [0, -10, 0], nk: [0, 10] },
      { t: 2.453, ...tk([-0.1, -0.2, 0.55], [-0.7, -0.55, -0.2], [0.2, -0.4, -1], { gap: 0.14, yR: -0.62 }), sp: [6, -24, 0], hr: [4, -14, 0], hp: [0, -0.25, 0.04], nk: [4, 14] },
      { t: 2.88, ...tk([-0.08, -0.39, 0.43], [-0.55, -0.62, 0.55], [0.6, 0.7, 0.2], { gap: 0.14, yR: -0.62 }), sp: [18, -37, 0], hr: [10, -20, 0], hp: [0, -0.52, 0.06], nk: [8, 22] },
      { t: 3.037, ...tk([0.0, 0.0, 0.58], [-0.05, 0.1, 1.0], [0.6, 0.75, 0], { gap: 0.14, yR: -0.62 }), sp: [6, -6, 0], hr: [4, -4, 0], hp: [0, -0.3, 0.1], nk: [4, 4] },
      { t: 3.18, ...tk([0.08, 0.33, 0.47], [0.55, 0.7, 0.45], [0.4, 0.8, -0.4], { gap: 0.14, yR: -0.62 }), sp: [-8, 24, 0], hr: [-2, 14, 0], hp: [0, -0.15, 0.06], nk: [-6, -14] },
      { t: 3.368, ...tk([0.08, -0.2, 0.6], [0.55, -0.35, -0.75], [0, -1, -0.3], { gap: 0.14, yR: -0.62 }), sp: [4, 26, 0], hr: [2, 16, 0], hp: [0, -0.28, 0.04], nk: [-2, -16] },
      { t: 3.5, ry: 0, modes: { ry: 'start' }, ...tk([0.08, -0.33, 0.52], [0.6, -0.35, -0.72], [-1, 0, -0.5], { gap: 0.14, yR: -0.62 }), sp: [6, 16, 0], hr: [2, 8, 0], hp: [0, -0.32, 0.02], nk: [2, -6] },
      { t: 3.643, lf: rotF(LFs, -30, R1, 0.12) },
      { t: 3.808, ry: -100, lf: rotF(LFs, -120, R1) },
      { t: 3.94, rf: rotF(RFs, -160, R1, 0.12) },
      { t: 4.115, ry: -210, rf: rotF(RFs, -230, R1) },
      { t: 4.269, lf: rotF(LFs, -270, R1, 0.12) },
      { t: 4.467, ry: -315, lf: rotF(LFs, -330, R1), ...tk([0.08, -0.33, 0.52], [0.85, -0.3, 0.42], [-0.2, 0, 1], { gap: 0.14, yR: -0.62 }), sp: [8, 20, 0], hr: [4, 10, 0] },
      { t: 4.599, rf: rotF(RFs, -350, R1, 0.1), ...tk([0.05, -0.34, 0.52], [0.75, -0.3, 0.6], [-0.4, 0, 1], { gap: 0.14, yR: -0.62 }), sp: [10, 8, 0], hr: [5, 4, 0] },
      { t: 4.72, ry: -360, rf: rotF(RFs, -360, R1), ...tk([0.0, -0.34, 0.53], [0.0, -0.28, 0.96], [-1, 0, 0], { gap: 0.14, yR: -0.62 }), sp: [12, -6, 0], hr: [6, -4, 0], hp: [0, -0.4, 0.1], nk: [6, 4] },
      { t: 4.85, ...tk([-0.06, -0.33, 0.53], [-0.85, -0.25, 0.45], [-0.3, 0.2, -1], { gap: 0.14, yR: -0.62 }), sp: [6, -14, 0], hr: [2, -8, 0], nk: [2, 12] },
      { t: 5.041, ...tk([0.0, 0.38, 0.5], [-0.95, 0.2, -0.2], [0, 1, 0], { gap: 0.14, yR: -0.62 }), sp: [-6, -2, 0], hr: [0, -2, 0], hp: [0, -0.18, 0.02], nk: [-4, 0] },
      { t: 5.209, ...tk([-0.02, 0.42, 0.46], [-0.6, 0.78, -0.15], [0.3, 0, 1], { gap: 0.14, yR: -0.62 }), sp: [-12, 0, 0], hp: [0, -0.08, -0.02] },
      { t: 5.333, root: [0, 0.05, R1], ...tk([-0.05, 0.47, 0.33], [0, 0.95, -0.3], [0, 0, 1], { gap: 0.14, yR: -0.62 }), sp: [-16, 0, 0], hr: [-6, 0, 0], hp: [0, 0.04, -0.04], nk: [-10, 0] },
      { t: 5.456, root: [0, 0, 0.38], ...tk([-0.06, 0.1, 0.57], [0.05, 0.3, 0.95], [0, -1, 0.2], { gap: 0.14, yR: -0.62 }), sp: [4, 0, 0], hr: [2, 0, 0], hp: [0, -0.3, 0.08], nk: [0, 0] },
      { t: 5.58, mode: 'hit', root: [0, 0, 0.42], ...tk([-0.2, -0.2, 0.56], [0.2, -0.8, 0.56], [0, -0.5, 1], { ground: -0.6, gap: 0.14, yR: -0.62 }), hp: [0, -0.6, 0.06], hr: [12, 6, 0], sp: [18, 8, 0], nk: [-8, 0],
        per: [-1, -0.5, -0.2], pel: [0.8, -0.8, 0] },
      { t: 5.85, ...tk([-0.2, -0.19, 0.56], [0.2, -0.8, 0.56], [0, -0.5, 1], { ground: -0.6, gap: 0.14, yR: -0.62 }), hp: [0, -0.58, 0.06], sp: [17, 8, 0], nk: [-10, 2] },
      { t: 6.4, hp: [0, -0.57, 0.06], sp: [16, 8, 0], nk: [-9, 2] },
      { t: 6.9, root: [0, 0, 0.2], ...tk([-0.15, 0.0, 0.5], [-0.15, 0.9, 0.25], [0, 0, 1], { yR: -0.62, gap: 0.14, lw: 0.4 }), sp: [0, 0, 0], hr: [0, 0, 0], hp: [0, -0.12, 0.02], nk: [6, 4],
        lf: [LF[0], LF[1] + 0.2, 6, 0.08], rf: RF, per: [-1, -0.5, -0.3], pel: [1, -0.6, -0.2] },
      { ...idle(7.35, { mode: 'stop' }), aw: 1 },
      { ...idle(7.75), aw: 1 },
    ]),
    // long rise, a breath at the top, the cut in four frames; flourish, coil, cut; a whirl, cut; up on the toes, the drive
    warp: [[0, 0, 'lin'], [0.5, 0.35, 'io'], [1.25, 0.78, 'out'], [1.42, 0.88, 'out'], [1.49, 1.04, 'in'], [2.3, 1.5, 'out'], [2.55, 1.72, 'io'], [3.0, 2.453, 'io'], [3.42, 2.88, 'out'],
      [3.5, 3.08, 'in'], [3.98, 3.368, 'out'], [4.22, 3.5, 'io'], [4.6, 4.6, 'in'], [4.64, 4.72, 'lin'], [5.16, 5.041, 'out'], [5.52, 5.333, 'out'], [5.6, 5.58, 'in3'], [6.85, 6.4, 'out'],
      [7.5, 6.9, 'io'], [8.1, 7.35, 'io'], [8.5, 7.75, 'lin']],
    hits: [{ t: 1.04, kind: 'slam', r: 7.5, dmg: [240, 300], stop: 0.085 }, { t: 3.08, kind: 'sweep', dmg: [160, 210], stop: 0.045 }, { t: 4.72, kind: 'sweep', dmg: [160, 210], stop: 0.05 },
      { t: 5.58, kind: 'slam', r: 9.0, dmg: [320, 400], stop: 0.11 }, { t: 7.35, kind: 'plant' }],
    cam: [
      { t: 0.0, p: [-12.5, 3.4, 14.5], g: [0, 4.4, 3.0], f: 42 }, { t: 0.9, p: [-12, 3.8, 14], g: [0, 5.0, 3.2], f: 42 },
      { t: 1.1, p: [-11.2, 2.8, 13.4], g: [0, 3.4, 4.2], f: 42 }, { t: 3.137, p: [-12.5, 3.4, 13.8], g: [0, 4.2, 3.5], f: 43 },
      { t: 4.577, p: [-13, 3.2, 14.2], g: [0, 3.8, 3.5], f: 43 }, { t: 5.333, p: [-12, 3.8, 13.6], g: [0, 4.8, 3.2], f: 42 },
      { t: 5.65, p: [-10.4, 2.4, 12.6], g: [0, 3.0, 3.8], f: 41 }, { t: 6.4, p: [-10, 2.3, 12.2], g: [0, 3.0, 3.8], f: 40 }, { t: 7.75, p: [-12.5, 3.2, 14.5], g: [0, 4.4, 3.0], f: 42 },
    ],
  };

  // ---------- attack 2: one hand, no hop. The axe comes down into the ice well short of the player; the floor bursts
  // and the shards fly at the player.
  const a2 = {
    name: '얼음 파편', dur: 3.2, userDist: 17,
    keys: torsoResolve([
      { ...idle(0), aw: 1 },
      { t: 0.35, ...tk([-0.04, -0.3, 0.52], [0.55, 0.75, 0.35], [0.3, 0, 1], { yR: -0.8, gap: 0.55 }), hp: [0, -0.1, 0], hr: [0, 4, 0], sp: [0, 8, 0], nk: [4, -6],
        lf: [0.6, 0.42, 12, 0], rf: [-0.58, -0.3, -18, 0], per: [-1, -0.6, -0.3], pel: [1, -0.7, -0.3] },
      { t: 0.65, ...tk([-0.03, 0.33, 0.5], [0.15, 1, -0.25], [0, 0, 1], { yR: -0.85 }), sp: [-8, -8, 0], hr: [-2, -4, 0], hp: [0, -0.06, -0.04], nk: [-4, 4], lf: [0.6, 0.6, 10, 0.1] },
      { t: 0.95, ...tk([-0.05, 0.44, 0.42], [0.05, 0.85, -0.53], [0, 0, 1], { yR: -0.85 }), sp: [-18, -4, 0], hr: [-6, 0, 0], hp: [0, -0.06, -0.1], nk: [-10, 2], lf: [0.6, 0.85, 10, 0] },
      { t: 1.12, root: [0, 0, 0.1], ...tk([-0.05, 0.41, 0.46], [0.0, 0.8, 0.6], [0, -0.6, 0.8], { yR: -0.9 }), sp: [-4, 0, 0], hr: [0, 0, 0], hp: [0, -0.12, 0.02], nk: [-2, 0] },
      { t: 1.2, root: [0, 0, 0.18], ...tk([-0.06, 0.1, 0.6], [0.02, 0.15, 0.99], [0, -1, 0], { yR: -0.9 }), sp: [8, 0, 0], hr: [5, 0, 0], hp: [0, -0.25, 0.08], nk: [6, 0] },
      { t: 1.28, mode: 'hit', root: [0, 0, 0.25], ...tk([-0.24, -0.3, 0.5], [0.22, -0.2, 0.95], [0, -1, 0], { ground: -0.3, yR: -0.45, gap: 0.45 }), hp: [0, -0.45, 0.12], hr: [10, 0, 0], sp: [16, 0, 0], nk: [12, 0],
        lf: [0.6, 0.95, 10, 0], rf: [-0.55, -0.15, -15, 0], per: [-1, -0.5, 0], pel: [0.6, -1, 0.2] },
      { t: 1.55, ...tk([-0.24, -0.29, 0.5], [0.22, -0.2, 0.95], [0, -1, 0], { ground: -0.25, yR: -0.45, gap: 0.45 }), hp: [0, -0.42, 0.11], sp: [15, 0, 0], nk: [10, 0] },
      { t: 2.15, root: [0, 0, 0.1], ...tk([-0.16, -0.05, 0.55], [-0.3, 0.85, 0.3], [0, 0, 1], { yR: -0.95, lw: 0.5 }), hp: [0, -0.15, 0.03], hr: [3, 0, 0], sp: [6, 0, 0], nk: [4, 0],
        lf: [LF[0] + 0.02, LF[1] + 0.25, 6, 0.08], rf: [RF[0] - 0.02, RF[1] + 0.05, -6, 0.06] },
      { ...idle(2.75, { lf: LF, rf: RF, mode: 'stop' }), aw: 1 },
      { ...idle(3.2), aw: 1 },
    ]),
    warp: [[0, 0, 'lin'], [0.45, 0.35, 'io'], [1.2, 0.95, 'out'], [1.38, 1.06, 'out'], [1.45, 1.28, 'in'], [2.5, 1.55, 'out'], [3.1, 2.15, 'io'], [3.7, 2.75, 'io'], [4.1, 3.2, 'lin']],
    hits: [{ t: 1.28, kind: 'shatter', r: 6.5, stop: 0.08 }, { t: 2.75, kind: 'plant' }],
    cam: [
      { t: 0, p: [-13, 3.0, 13], g: [0, 5.5, 4], f: 40 }, { t: 1.0, p: [-12, 3.4, 12], g: [0, 5.6, 5], f: 40 },
      { t: 1.28, p: [-15, 3.2, 10], g: [0, 3.4, 6], f: 42 },
      { t: 1.32, cut: true, p: [2.4, 2.2, 22.5], g: [-0.5, 3.2, 8], f: 46 }, { t: 2.25, p: [2.1, 2.4, 22.8], g: [-0.4, 3.4, 7.5], f: 45 },
      { t: 2.26, cut: true, p: [-12, 3.0, 13], g: [0, 5, 4], f: 40 }, { t: 3.2, p: [-13, 3.1, 13.4], g: [0, 5, 4], f: 40 },
    ],
  };

  // ---------- attack 3: a flat, hard throw straight at the player; the axe passes through and bites the ice far
  // behind. He leaps over the player, lands on one knee with a fist in the ice, rips the axe out one-handed, turns.
  const T_REL = 0.86, FLY = 0.8, T_STUCK = T_REL + FLY, T_TAKE = 2.2, T_LAND = 3.5, T_GRAB = 4.6, T_RIP = 4.95, REL_EPS = 15;
  const STUCK_Z = 9.7, LAND_Z = 7.04;
  const stuckBasis = axeBasis(0, -55, 180);
  const stuckQ = quatFromAxe(stuckBasis.dir, stuckBasis.edge);
  const headLocal = AXE_PTS.head.clone().multiplyScalar(WS);
  const stuckHead = V(-0.38, -0.25, STUCK_Z);
  const stuckO = stuckHead.clone().sub(headLocal.clone().applyQuaternion(stuckQ));            // home space, model units
  const grabSl = -1.0;
  const grabHQ = stuckQ.clone().multiply(WEAPON_Q0.clone().invert());
  const grabH = stuckO.clone().addScaledVector(stuckBasis.dir, grabSl * WS).sub(WEAPON_P0.clone().applyQuaternion(grabHQ));
  const grabRH = grabH.clone().sub(V(0, 0, LAND_Z)).toArray();                                 // model space after landing
  const L0 = LAND_Z;
  const a3 = {
    name: '도끼 투척', dur: 7.25, userDist: 15,
    keys: unwrapKeys([
      idle(0),
      { t: 0.3, rh: [-0.8, 2.45, -0.1], wa: [-25, 115, 180], sl: -0.6, lw: 0, lh: [0.6, 2.0, 1.05], sp: [-6, -26, -4], hr: [0, -14, 0], hp: [0, -0.1, -0.06], nk: [-2, 22],
        lf: [LF[0], LF[1] + 0.08, 8, 0], rf: [RF[0], RF[1] - 0.12, -16, 0], per: [-1, -0.4, 0.2], pel: [0.8, -0.6, 0.1] },
      { t: 0.6, rh: [-0.85, 2.7, -0.45], wa: [0, 158, 180], sl: -1.0, sp: [-18, -43, -8], hr: [0, -24, 0], hp: [0, -0.24, -0.17], nk: [-4, 36], lh: [0.62, 2.1, 1.15], lf: [0.56, 0.78, 10, 0.08] },
      { t: T_REL, root: [0, 0, 0.12], rh: [-0.3, 2.4, 1.15], wa: [0, REL_EPS, 180], sp: [22, 20, 4], hr: [10, 12, 0], hp: [0, -0.3, 0.2], nk: [8, -6], lh: [0.75, 1.75, -0.35],
        lf: [0.58, 0.9, 10, 0], pel: [0.6, -0.6, -0.6] },
      { t: 1.12, rh: [0.1, 1.65, 1.2], sp: [34, 30, 6], hp: [0, -0.36, 0.24], nk: [10, -12] },
      { t: 1.55, rh: [-0.6, 1.6, 0.45], lh: [0.62, 1.6, 0.35], sp: [4, 0, 0], hp: [0, -0.1, 0.05], hr: [0, 0, 0], nk: [6, 0], lf: [0.52, 0.62, 6, 0], rf: [-0.46, -0.3, 0, 0], per: [-1, -0.5, -0.2], pel: [1, -0.5, -0.2] },
      { t: 1.95, root: [0, 0, 0.12], modes: { root: 'stop' }, rh: [-0.85, 1.2, -0.7], lh: [0.85, 1.2, -0.7], hp: [0, -0.72, 0.02], hr: [20, 0, 0], sp: [28, 0, 0], nk: [-18, 0], lf: [0.5, 0.5, 4, 0], rf: [-0.48, -0.25, 0, 0],
        lfa: [0.5, 0.38, 4, 0], rfa: [-0.48, -0.37, 0, 0], per: [-0.4, -0.2, -1], pel: [0.4, -0.2, -1] },
      { t: T_TAKE, air: 1, root: [0, 0, 0.12], modes: { root: 'stop' }, rh: [-0.7, 2.7, 0.9], lh: [0.95, 2.2, -0.4], hp: [0, 0.08, 0.1], hr: [-8, 0, 0], sp: [-10, 0, 0], nk: [-10, 0],
        lfa: [0.45, 0.55, 0, 0.75], rfa: [-0.45, -0.55, 0, 0.35], per: [-0.6, -1, 0.2], pel: [0.6, -1, -0.2] },
      { t: 2.8, rh: [-0.85, 2.85, -0.25], lh: [1.0, 2.35, 0.55], hp: [0, 0, 0.08], hr: [6, 0, 0], sp: [18, 0, 0], nk: [24, 0], lfa: [0.45, 0.72, 0, 0.95], rfa: [-0.42, -0.8, 0, 0.32],
        lf: [0.55, L0 + 0.62, 12, 0], rf: [-0.42, L0 - 0.55, -8, 0] },
      { t: 3.24, rh: [-0.75, 2.55, 0.35], lh: [1.0, 2.1, 0.3], hp: [0, 0, 0.08], sp: [24, 0, 0], nk: [6, 0], lfa: [0.55, 0.64, 10, 0.25], rfa: [-0.43, -0.52, -6, 0.3] },
      { t: T_LAND, air: 0, root: [0, 0, L0], rh: [-0.72, 0.9, 0.78], wa: [0, -55, 180], lh: [1.0, 1.7, -0.1], hp: [0, -0.38, 0.12], hr: [10, 0, 0], sp: [26, -4, 0], nk: [-10, 4],
        lfa: [0.55, 0.62, 12, 0], rfa: [-0.42, -0.55, -8, 0], per: [-1, -0.3, 0.3], pel: [0.6, -0.3, -0.8] },
      { t: T_LAND + 0.2, mode: 'stop', rh: [-0.7, 0.42, 0.75], lh: [1.05, 1.5, -0.25], hp: [0, -1.0, 0.18], hr: [16, 0, 0], sp: [34, -6, 0], nk: [-22, 6] },
      { t: 3.95, rh: [-0.7, 0.45, 0.74], hp: [0, -0.96, 0.16], sp: [32, -6, 0], nk: [-18, 6], lh: [1.0, 1.45, -0.2] },
      { t: 4.3, rh: [-0.3, 1.8, 1.05], lh: [0.75, 1.5, 0.1], hp: [0, -0.4, 0.06], hr: [4, 0, 0], sp: [10, 0, 0], nk: [0, 0], lf: [0.5, L0 + 0.45, 6, 0], rf: [-0.45, L0 - 0.3, 0, 0.08] },
      { t: T_GRAB, rh: grabRH, wa: [0, -55, 180], sl: grabSl, hp: [0, -0.3, 0.04], hr: [2, 0, 0], sp: [6, 0, 0], nk: [10, 0], rf: [-0.45, L0 - 0.3, 0, 0], per: [-1, -0.5, -0.2], pel: [0.8, -0.6, -0.3] },
      { t: 4.8, rh: grabRH, hp: [0, -0.45, -0.1], hr: [-6, 0, 0], sp: [-8, 0, 0], nk: [-4, 0] },
      { t: T_RIP, rh: grabRH, wa: [0, -55, 180] },
      { t: 5.25, rh: [-0.35, 2.95, 0.6], wa: [0, 100, 180], sl: -1.0, hp: [0, -0.12, -0.02], hr: [0, 0, 0], sp: [-10, 0, 0], nk: [-6, 0] },
      { t: 5.55, ry: 0, modes: { ry: 'start' }, rh: [-0.6, 2.75, 0.2], wa: [-10, 120, 180], sl: -0.4, sp: [-4, 0, 0] },
      { t: 5.68, lf: [0.42, L0 - 0.03, 48, 0.12] },
      { t: 5.8, ry: 70, rh: [-0.55, 2.6, 0.3], lf: [0.31, L0 - 0.51, 90, 0] },
      { t: 5.95, rf: [-0.01, L0 + 0.08, 90, 0.12] },
      { t: 6.1, ry: 140, rf: [0.43, L0 + 0.45, 180, 0] },
      { t: 6.25, lf: [-0.1, L0 - 0.41, 135, 0.12] },
      { t: 6.4, ry: 180, lf: [-0.51, L0 - 0.31, 180, 0], rh: [-0.55, 2.3, 0.45], sl: 0.1 },
      { t: 6.7, mode: 'stop', ...IDLE, root: [0, 0, L0], ry: 180, wa: KW.slice(), lf: [-0.51, L0 - 0.31, 180, 0], rf: [0.43, L0 + 0.45, 180, 0] },
      { t: 7.25, root: [0, 0, L0], ry: 180, lf: [-0.51, L0 - 0.31, 180, 0], rf: [0.43, L0 + 0.45, 180, 0] },
    ]),
    // slow deep coil, the throw in four frames; crouch, leap with hang time and a gravity dive; long hold in the crater
    warp: [[0, 0, 'lin'], [0.4, 0.3, 'io'], [0.95, 0.6, 'out'], [1.02, T_REL, 'in'], [1.5, T_STUCK, 'lin'], [2.1, 1.95, 'out'], [2.16, T_TAKE, 'in'], [2.75, 2.85, 'out'], [3.0, 2.97, 'lin'], [3.22, T_LAND, 'in'],
      [3.4, 3.7, 'out'], [4.5, 3.95, 'out'], [4.9, 4.3, 'io'], [5.25, T_GRAB, 'io'], [5.6, 4.8, 'out'], [5.66, T_RIP, 'in'], [6.0, 5.25, 'out'], [6.3, 5.55, 'io'], [6.9, 6.4, 'io'], [7.4, 6.7, 'io'], [7.8, 7.25, 'lin']],
    hits: [{ t: T_REL, kind: 'release' }, { t: T_REL + 0.42, kind: 'axepass', dmg: [300, 380] }, { t: T_STUCK, kind: 'axeland' }, { t: T_TAKE, kind: 'takeoff' },
      { t: T_LAND, kind: 'land', stop: 0.09 }, { t: T_RIP, kind: 'rip', stop: 0.04 }, { t: 6.7, kind: 'plant' }],
    rootArc(t) {
      if (t <= T_TAKE || t >= T_LAND) return null;
      const u = (t - T_TAKE) / (T_LAND - T_TAKE);
      return [0, 4 * 2.5 * u * (1 - u), mix(0.12, L0, easeInOut(u) * 0.3 + u * 0.7)];
    },
    endHome: { dz: L0, yaw: 180 },
    freeAxe: null,
    cam: [
      { t: 0, p: [-22, 5.5, 5], g: [0, 5, 7], f: 42 }, { t: T_REL, p: [-22, 5, 7], g: [0, 4.2, 11], f: 42 }, { t: T_REL + 0.45, p: [-19, 3.6, 13], g: [0, 2.6, 19], f: 42 },
      { t: T_STUCK, p: [-11.5, 2.0, 19], g: [0, 1.4, 24.5], f: 40 }, { t: 2.0, p: [-12, 2.2, 18.5], g: [0, 1.8, 24], f: 41 },
      { t: 2.04, cut: true, p: [-22, 5, 9], g: [0, 4.8, 7.5], f: 44 }, { t: T_TAKE, p: [-23, 5.2, 10], g: [0, 5, 8.5], f: 44 }, { t: 2.85, p: [-26, 7.5, 13], g: [0, 7.8, 11], f: 46 }, { t: 3.24, p: [-20, 4, 18], g: [0, 5, 15.5], f: 44 },
      { t: T_LAND, p: [-13, 2.0, 22.5], g: [0, 3.2, 18], f: 42 }, { t: 4.05, p: [-11.5, 1.8, 23], g: [0, 3.4, 18.2], f: 40 },
      { t: T_RIP, p: [-15, 4.0, 25], g: [0, 4.2, 19.5], f: 40 }, { t: 6.4, p: [-15, 4.6, 28], g: [0, 4.8, 19.8], f: 40 }, { t: 7.25, p: [-15, 4.8, 28.5], g: [0, 5, 19.8], f: 40 },
    ],
  };
  a3.freeAxe = (t) => {
    if (t < T_REL || t >= T_RIP + 0.22) return null;
    if (t >= T_RIP) return { w: 1 - smooth(T_RIP, T_RIP + 0.22, t), O: H2W(stuckO), Q: homeQuat().multiply(stuckQ) };
    if (t >= T_STUCK) {
      const tau = t - T_STUCK, A = 9 * D2R * Math.exp(-tau * 4.5) * Math.sin(tau * 40);
      const Q0 = homeQuat().multiply(stuckQ), O0 = H2W(stuckO);
      if (Math.abs(A) < 1e-4) return { w: 1, O: O0, Q: Q0 };
      const pivot = H2W(stuckHead), axis = V(1, 0, 0).applyQuaternion(Q0).normalize(), q = new THREE.Quaternion().setFromAxisAngle(axis, A);
      return { w: 1, O: O0.clone().sub(pivot).applyQuaternion(q).add(pivot), Q: q.multiply(Q0) };
    }
    // flight: centre of mass on a flat ballistic line at the player, end over end (one and a quarter turns)
    const rel = a3._rel || (a3._rel = (() => {
      const P = evalParams(a3.tr, T_REL, freshParams());
      const ax = axeFromParams(P, homeMatrixAt(P), homeQuat().multiply(qAxis(AX.y, P.ry[0])));
      return { cm: axePoint(ax, AXE_PTS.cm) };
    })());
    const T = FLY, tau = t - T_REL;
    const cmEndQ = homeQuat().multiply(stuckQ);
    const cmEnd = AXE_PTS.cm.clone().multiplyScalar(WS * S).applyQuaternion(cmEndQ).add(H2W(stuckO));
    const g = V(0, -GRAV, 0);
    const v0 = cmEnd.clone().sub(rel.cm).multiplyScalar(1 / T).addScaledVector(g, -0.5 * T);
    const cm = rel.cm.clone().addScaledVector(v0, tau).addScaledVector(g, 0.5 * tau * tau);
    const eps = mix(REL_EPS, -55 - 360, Math.pow(tau / T, 1.35));
    const b = axeBasis(0, eps, 180);
    const Q = homeQuat().multiply(quatFromAxe(b.dir, b.edge));
    const O = cm.clone().sub(AXE_PTS.cm.clone().multiplyScalar(WS * S).applyQuaternion(Q));
    return { w: 1, O, Q };
  };
  a3.stuck = { head: stuckHead, O: stuckO };

  // ---------- attack 4: the cold burst. The axe stays planted, but the body is never a statue: the free fist gathers
  // the cold to the chest, he coils, rears up and drives the butt down, is thrown open by the burst, then holds the
  // field with a slow sweep of the head and a heaving chest (def.life keeps breath and weight drift on all the way).
  const FIST = KING.fist.toArray();
  const a4 = {
    name: '냉기 폭발', dur: 9.6,
    life: (t) => 0.5 + 1.5 * smooth(2.9, 4.0, t) * (1 - smooth(8.6, 9.5, t)),
    keys: [
      idle(0),
      { t: 0.7, sp: [-3, 2, 0], nk: [16, 8], hp: [0, -0.03, 0], lh: [0.6, 1.72, 0.42] },
      { t: 1.15, sp: [-8, 6, 0], nk: [-4, 13], hp: [0, 0.0, 0], lh: [0.6, 2.02, 0.46] },
      { t: 1.7, rh: KH, sp: [-10, 1, 0], nk: [-2, 7], lh: [0.56, 2.1, 0.44] },
      { t: 2.25, sp: [10, -5, 0], hp: [0, -0.08, -0.03], hr: [2, 0, 0], nk: [15, 6], lh: [0.36, 1.55, 0.52] },
      { t: 2.42, rh: [KH[0] + 0.02, KH[1] + 0.34, KH[2] - 0.03], sp: [-16, 4, 0], hp: [0, 0.05, -0.03], hr: [-3, 0, 0], nk: [-12, 13], lh: [0.95, 2.25, 0.1], mode: 'stop' },
      { t: 2.6, mode: 'hit', rh: KH, sp: [9, 7, 0], hp: [0, -0.16, 0.03], hr: [4, 0, 0], nk: [12, 13], lh: [1.02, 1.2, 0.34] },
      { t: 3.1, sp: [-15, 6, 0], hp: [0, -0.06, -0.01], hr: [-2, 0, 0], nk: [-16, 10], lh: [1.04, 1.98, 0.05] },
      { t: 4.0, sp: [-10, 14, 3], hp: [0.03, -0.07, 0], hr: [0, 4, 1], nk: [-6, 27], lh: [1.04, 1.72, 0.0] },
      { t: 5.4, sp: [-3, -8, -2], hp: [-0.03, -0.09, 0.01], hr: [1, -4, -1], nk: [7, -6], lh: [0.98, 1.42, 0.2] },
      { t: 6.8, sp: [-10, 10, 2], hp: [0.02, -0.06, 0], hr: [-1, 3, 0], nk: [1, 22], lh: [0.9, 1.55, 0.3] },
      { t: 8.2, sp: [-6.5, 6, 0], hp: [0, -0.01, 0], hr: [0, 0, 0], nk: [9, 13], lh: FIST },
      idle(9.0, { mode: 'stop' }), idle(9.6),
    ],
    warp: [[0, 0, 'lin'], [2.42, 2.42, 'lin'], [2.6, 2.5, 'out'], [2.65, 2.6, 'in'], [9.65, 9.6, 'lin']],
    hits: [{ t: 2.6, kind: 'burst', stop: 0.07 }, ...Array.from({ length: 12 }, (_, i) => ({ t: 3.1 + i * 0.5, kind: 'cold' }))],
    cam: [
      { t: 0, p: [-4.5, 3.4, 16], g: [0, 6.4, 0], f: 36 }, { t: 1.62, p: [-2.2, 6.3, 8.4], g: [0, 7.05, 0.5], f: 24 },
      { t: 1.66, cut: true, p: [-5.3, 1.45, 15.8], g: [0, 5.5, 0], f: 37 }, { t: 2.6, p: [-4.8, 1.5, 14.7], g: [0, 5.6, 0], f: 38 },
      { t: 3.35, p: [-5.1, 1.6, 15.4], g: [0, 5.3, 0], f: 41 },
      { t: 3.4, cut: true, p: [1.1, 2.15, 12.4], g: [-0.2, 5.5, 0], f: 50 }, { t: 9.6, p: [0.8, 2.05, 12.2], g: [-0.2, 5.3, 0], f: 50 },
    ],
  };
  model.position.copy(saved.p); model.quaternion.copy(saved.q);
  bones.forEach((b, i) => { b.quaternion.copy(saved.b[i][0]); b.position.copy(saved.b[i][1]); b.scale.copy(saved.b[i][2]); });
  for (const k in POLE_MEM) delete POLE_MEM[k];
  ACTIONS = { 1: a1, 2: a2, 3: a3, 4: a4, IDLE };
  for (const k of [1, 2, 3, 4]) ACTIONS[k].tr = buildTracks(ACTIONS[k].keys);
  ACTIONS.idleTr = buildTracks([idle(0), idle(1)]);
  return ACTIONS;
}
function freshParams() { const o = {}; for (const f in FIELDS) o[f] = new Array(FIELDS[f]).fill(0); return o; }
function homeQuat() { return qAxis(AX.y, HOME.yaw * R2D); }
function homeMatrixAt(P) {
  const m = new THREE.Matrix4().compose(v3(P.root).applyAxisAngle(AX.y, HOME.yaw).add(HOME.pos), qAxis(AX.y, HOME.yaw * R2D + P.ry[0]), V(1, 1, 1));
  return m.premultiply(giant.matrixWorld);
}

// ================================================================ controller
const ATK_UI = { busy: false };
let IDLE_MODE = false;                                 // after the first attack the boss stands via the solver
// Rhythm. The keys are authored on an even clock; def.warp maps real time onto it so the action breathes in bursts and
// floats: a strike crosses its whole arc in a few frames ('in' = accelerating into the hit), what follows drifts out of
// it ('out' = fast, then nearly still), holds creep. Rows: [real time, authored time, ease into this row].
const EASE = { lin: (u) => u, in: (u) => u * u, in3: (u) => u * u * u, out: (u) => 1 - (1 - u) * (1 - u), out3: (u) => 1 - Math.pow(1 - u, 3), io: (u) => u * u * (3 - 2 * u) };
function warpTime(def, r) {
  const w = def.warp; if (!w) return r;
  const n = w.length - 1; if (r >= w[n][0]) return w[n][1];
  let i = 1; while (w[i][0] < r) i++;
  const u = (r - w[i - 1][0]) / (w[i][0] - w[i - 1][0]);
  return w[i - 1][1] + (w[i][1] - w[i - 1][1]) * EASE[w[i][2]](u);
}
function realDur(def) { return def.warp ? def.warp[def.warp.length - 1][0] : def.dur; }
function actionTime(def, real) {
  let a = real;
  for (const h of def.hits) if (h.stop) { const tr = h._rt + (h._shift || 0); if (real > tr) a -= Math.min(real - tr, h.stop); }
  return warpTime(def, a);
}
function prepHitShifts(def) {
  let acc = 0;
  for (const h of [...def.hits].sort((x, y) => x.t - y.t)) {
    let lo = 0, hi = realDur(def); for (let i = 0; i < 30; i++) { const m = (lo + hi) / 2; if (warpTime(def, m) < h.t) lo = m; else hi = m; }
    h._rt = hi; h._shift = acc; if (h.stop) acc += h.stop;
  }
}
function startAttack(id) {
  if (!model || !finished || (ATK && !ATK.done)) return;
  const def = getActions()[id];
  prepHitShifts(def);
  def._rel = null;
  const snap = bones.map((b) => [b.quaternion.clone(), b.position.clone(), b.scale.clone()]);
  const mInv = homeMatrixAt({ root: [0, 0, 0], ry: [0] }).invert();
  ATK = {
    id, def, t: 0, real: 0, snap, modelSnap: [model.position.clone(), model.quaternion.clone()], fired: new Set(), done: false, trauma: 0, rate: 1, burst: 0, trailK: 0,
    camRel: { p: camera.position.clone().applyMatrix4(mInv), g: controls.target.clone().applyMatrix4(mInv), f: camera.fov },
    camFrom: { p: camera.position.clone(), g: controls.target.clone(), f: camera.fov },
  };
  controls.enabled = false;
  DUMMY.g.visible = true;
  { const d = (def.userDist || 9.5) / S; DUMMY.g.position.copy(H2W(V(0, 0, d))).setY(0); DUMMY.g.rotation.set(0, HOME.yaw + Math.PI, 0); DUMMY.base = DUMMY.g.position.clone(); }
  for (const k in POLE_MEM) delete POLE_MEM[k];
  resetTwistMemory();
  if (RUBBLE.t0 < 0) RUBBLE.t0 = FXT.value;
  $('hint').hidden = true;
  ATK_UI.busy = true; syncAttackButtons();
}
function finishAttack() {
  const def = ATK.def;
  if (def.endHome) {
    HOME.pos.add(V(0, 0, def.endHome.dz).applyAxisAngle(AX.y, HOME.yaw));
    HOME.yaw += def.endHome.yaw * D2R;
  }
  const m = homeMatrixAt({ root: [0, 0, 0], ry: [0] });
  camera.position.copy(ATK.camRel.p.clone().applyMatrix4(m)); controls.target.copy(ATK.camRel.g.clone().applyMatrix4(m));
  camera.fov = ATK.camRel.f; camera.updateProjectionMatrix();
  ATK.done = true; IDLE_MODE = true; lastPhase = -1; if (!TEST) $('hint').hidden = false;
  controls.enabled = true; controls.update();
  ATK_UI.busy = false; syncAttackButtons();
}
function camAt(def, t) {
  let start = 0;
  def.cam.forEach((k, i) => { if (k.cut && k.t <= t) start = i; });
  const keys = def.cam.slice(start).map((k) => ({ t: k.t, p: V(...k.p), g: V(...k.g), f: k.f }));
  if (keys.length === 1) return { p: keys[0].p, g: keys[0].g, f: keys[0].f };
  return { p: hermite(keys, t, 'p'), g: hermite(keys, t, 'g'), f: hermite(keys, t, 'f') };
}
function attackCamera(realT) {
  const def = ATK.def, t = ATK.t;
  const c = camAt(def, t);
  const toW = (v) => H2W(v.clone().multiplyScalar(1 / S));
  let p = toW(c.p), g = toW(c.g), f = c.f;
  // ease in from where the orbit camera was, ease back to it at the end
  const wIn = smooth(0, 0.55, ATK.real);
  p.lerp(ATK.camFrom.p, 1 - wIn); g.lerp(ATK.camFrom.g, 1 - wIn); f = mix(ATK.camFrom.f, f, wIn);
  const end = def.dur - 0.8;
  if (t > end) {
    const k = smooth(end, def.dur, t);
    const hm = def.endHome ? homeMatrixAt({ root: [0, 0, def.endHome.dz], ry: [def.endHome.yaw] }) : homeMatrixAt({ root: [0, 0, 0], ry: [0] });
    p.lerp(ATK.camRel.p.clone().applyMatrix4(hm), k); g.lerp(ATK.camRel.g.clone().applyMatrix4(hm), k); f = mix(f, ATK.camRel.f, k);
  }
  { const b = REDUCED ? 0 : ATK.burst; f *= 1 - 0.1 * b; p.lerp(g, 0.07 * b); }           // snap in on the burst, ease back out
  const tr = Math.min(1.2, ATK.trauma) * (REDUCED ? 0 : 1), k2 = tr * tr;
  p.x += sn(realT * 23, 1) * 0.12 * k2; p.y += sn(realT * 27, 2) * 0.1 * k2; p.z += sn(realT * 19, 3) * 0.08 * k2;
  camera.position.copy(p); camera.fov = fitFov(f); camera.updateProjectionMatrix();
  camera.lookAt(g); camera.rotateZ(sn(realT * 21, 4) * 0.025 * k2);
  controls.target.copy(g);
}
function attackStep(dt) {
  ATK.real += dt;
  const prev = ATK.t;
  ATK.t = Math.min(ATK.def.dur, actionTime(ATK.def, ATK.real));
  ATK.trauma = Math.max(0, ATK.trauma - dt * 1.6);
  // how fast the authored clock is running: bursts drive the smear, the snap of the camera and the life of the slash
  const rate = dt > 0 ? (ATK.t - prev) / dt : 1;
  ATK.rate += (rate - ATK.rate) * Math.min(1, dt * 14);
  ATK.burst = Math.max(ATK.burst * Math.exp(-dt * 7), smooth(1.8, 3.0, rate));
  ATK.trailK = Math.max(ATK.trailK * Math.exp(-dt * 3.0), smooth(1.3, 2.4, rate), Math.min(1, ATK.rate) * 0.9);
  for (const h of ATK.def.hits) if (!ATK.fired.has(h) && ATK.t >= h.t) { ATK.fired.add(h); fireHit(h); }
  if (ATK.def === ACTIONS[4]) coldTimeline(ATK.t, dt);
  if (ATK.real > realDur(ATK.def) + (ATK.def.hits.reduce((s, h) => s + (h.stop || 0), 0)) + 0.05) finishAttack();
}
const _ax = { cur: null };
const SPJ = [[0, 0, 0], [0, 0, 0], [0, 0, 0], [0, 0, 0]];
function attackPose() {
  const def = ATK.def, t = ATK.t;
  const P = evalParams(def.tr, t);
  const arc = def.rootArc && def.rootArc(t); if (arc) P.root = arc;
  P.spJ = SPJ; for (let j = 0; j < 4; j++) def.tr.sp.eval(Math.max(0, t - SP_LAG[j]), SPJ[j]);
  P.br = null;
  { const hold = Math.max(1 - smooth(0.15, 0.8, ATK.rate), def.life ? def.life(t) / 1.6 : 0); if (hold > 0.01) lifeLayer(P, ATK.real, hold * 1.6); }      // a hold is never a frozen frame
  for (const h of def.hits) if (h.stop && t > h.t) P.hp[1] -= h.stop * 0.75 * spring(t - h.t, 15, 5.5);   // knees take the blow
  // every wave of the cold field leaves through the body: the chest heaves and the knees give with each tick
  if (def.life) for (const h of def.hits) if (h.kind === 'cold' && t > h.t && t < h.t + 0.7) { const q = spring(t - h.t, 12, 5.5); P.hp[1] -= 0.03 * q; P.sp[0] += 3.4 * q; P.nk[0] -= 2.6 * q; }
  const ax = solveRig(P, t);
  P.spJ = null; P.br = null;
  _ax.cur = ax;
  // hit reactions: a short spring through the spine on impacts
  let jolt = 0; for (const h of def.hits) if (h.stop && t > h.t) jolt += spring(t - h.t, 22, 7) * 1.0;
  if (jolt) { rotBody(B.Spine1, AX.x, jolt * 3); rotBody(B.Neck, AX.x, jolt * 4); }
  // blend in from wherever the body was
  const w = 1 - smooth(0, 0.32, ATK.real);
  if (w > 0) {
    bones.forEach((b, i) => { if (b === B.Weapon) return; b.quaternion.slerp(ATK.snap[i][0], w); b.position.lerp(ATK.snap[i][1], w); });
    model.position.lerp(ATK.modelSnap[0], w); model.quaternion.slerp(ATK.modelSnap[1], w);
  }
}
function idlePose(t) {
  const A = getActions();
  const P = evalParams(A.idleTr, 0);
  lifeLayer(P, t, 1);
  solveRig(P, 0);
  P.br = null;
}
// the stance is never a frozen frame: breath, a slow drift of weight between the feet, the head keeping watch
const BR = [0];
function lifeLayer(P, t, k) {
  const b = breath(t), sway = sn(t * 0.21, 2.0), nod = sn(t * 0.43, 5.2), turn = sn(t * 0.29, 8.1);
  BR[0] = b * k; P.br = BR;
  P.hp[0] += 0.014 * sway * k; P.hp[1] += (0.008 * b - 0.004) * k; P.hr[2] += 0.7 * sway * k; P.hr[1] += 0.5 * turn * k;
  P.sp[2] += -0.9 * sway * k; P.sp[0] += (-0.5 * b + 0.4 * nod) * k; P.sp[1] += 0.8 * turn * k;
  P.nk[0] += (1.3 * nod - 0.8 * b) * k; P.nk[1] += 2.2 * sn(t * 0.17, 11.3) * k;
}

// ---------------------------------------------------------------- hits & effects
function axeNow(local) { return _ax.cur ? axePoint(_ax.cur, local) : V(0, 0, 0); }
function weaponWorld() {
  return { O: B.Weapon.getWorldPosition(new THREE.Vector3()), Q: B.Weapon.getWorldQuaternion(new THREE.Quaternion()) };
}
function bladeTipWorld() { const w = weaponWorld(); return AXE_PTS.tip.clone().multiplyScalar(WS * S).applyQuaternion(w.Q).add(w.O); }
function towardDummy(from) { return DUMMY.g.position.clone().sub(from).setY(0).normalize(); }
function impactBurst(p, power = 1, dirBias = null, puffK = 1) {
  spawnDecal(p, 5 + power * 3.5, 26 + power * 8);
  for (let i = 0; i < 26 * power; i++) {
    const a = Math.random() * 6.283, sp = 4 + Math.random() * 9 * power;
    const d = V(Math.cos(a), 0, Math.sin(a)); if (dirBias) d.lerp(dirBias, 0.35).normalize();
    DEBRIS.spawn(p.clone().add(V(d.x * 0.6, 0.3, d.z * 0.6)), V(d.x * sp, 3 + Math.random() * 8 * power, d.z * sp), 0.08 + Math.pow(Math.random(), 2) * 0.45 * power, 3.5 + Math.random() * 2);
  }
  for (let i = 0; i < 16; i++) {
    const a = (i / 16) * 6.283 + Math.random() * 0.3;
    PUFF.spawn(p.clone().add(V(Math.cos(a) * 0.8, 0.4, Math.sin(a) * 0.8)), V(Math.cos(a) * (5 + Math.random() * 5) * power, 1.2 + Math.random() * 1.5, Math.sin(a) * (5 + Math.random() * 5) * power), 2.2 + Math.random() * 1.5, 1.4, 5 + Math.random() * 2.5 * power, undefined, 0.5 * puffK);
  }
  for (let i = 0; i < 80 * power; i++) {
    const d = V(Math.random() - 0.5, Math.random() * 0.9, Math.random() - 0.5).normalize();
    SPARK.spawn(p.clone().add(V(0, 0.2, 0)), d.multiplyScalar(4 + Math.random() * 14), 0.6 + Math.random() * 1.2, 0.04 + Math.random() * 0.05, 1.8);
  }
  FLASH.t0 = FXT.value; FLASH.pos.copy(p).add(V(0, 1.5, 0)); FLASH.k = 0.6 * power;
  FLARE.spawn(p.clone().add(V(0, 0.7, 0)), 4.5 + 3.5 * power, 0.7 * power, 0.12);
  SHOCK.spawn(p, 38, 16 + 16 * power, 0.9 * power);
  CLOTH.impulse(p, 7 * power, 15, 0.45);
  ATK.trauma = Math.min(1.25, ATK.trauma + 0.75 * power);
  U_ATK.shockC.set(p.x, p.z); U_ATK.shockT0 = FXT.value; U_ATK.shockK = 0.9 * power;
}
const FLASH = { t0: -99, pos: V(0, 0, 0), k: 0 };
const U_ATK = { shockC: new THREE.Vector2(), shockT0: -99, shockK: 0 };
function fireHit(h) {
  const dmg = () => Math.round(h.dmg[0] + Math.random() * (h.dmg[1] - h.dmg[0]));
  if (h.kind === 'slam') {
    const p = bladeTipWorld().setY(0), fw = towardDummy(p);
    impactBurst(p, 1.2, fw);
    // the floor answers: a crown of lances around the bite and a fan of them thrown forward
    SPIKES.ring(p, 2.2, 10, 2.3, { lean: 0.5, life: 2.4 });
    SPIKES.line(p.clone().addScaledVector(fw, 1.5), p.clone().addScaledVector(fw, 7.5), 6, 1.7, 3.3, 46, { width: 2.4, life: 2.2 });
    if (h.r >= 9) PILLAR.spawn(p, 30, 2.8);                    // the finisher throws up a column of light
    if (p.distanceTo(DUMMY.g.position) < h.r) damage(dmg(), 'crit');
  } else if (h.kind === 'sweep') {
    damage(dmg(), 'hit');
    { const o = model.getWorldPosition(new THREE.Vector3()).setY(0); WAVE.spawn(o, towardDummy(o), 5.5, 11.5, 9.5, 0.6); }
    ATK.trauma = Math.min(1.2, ATK.trauma + 0.4);
    const tp = bladeTipWorld();
    if (tp.y < 1.2) for (let i = 0; i < 14; i++) DEBRIS.spawn(tp.clone().setY(0.2), V((Math.random() - 0.5) * 6, 3 + Math.random() * 5, (Math.random() - 0.5) * 6), 0.06 + Math.random() * 0.16, 2.5);
    const p = DUMMY.g.position.clone().add(V(0, 1.0, 0));
    for (let i = 0; i < 40; i++) SPARK.spawn(p, V((Math.random() - 0.5) * 10, Math.random() * 5, (Math.random() - 0.5) * 10), 0.6, 0.05, 2);
    FLARE.spawn(p, 3, 0.55, 0.1); SHOCK.spawn(p, 30, 12, 0.45, false, 1.4);
    for (let i = 0; i < 5; i++) PUFF.spawn(p, V((Math.random() - 0.5) * 5, 0.5 + Math.random() * 2, (Math.random() - 0.5) * 5), 0.9 + Math.random() * 0.5, 0.5, 2.2, [0.72, 0.86, 1.0], 0.5);
  } else if (h.kind === 'shatter') {
    const p = bladeTipWorld().setY(0);
    impactBurst(p, 0.9, towardDummy(p), 0.45);
    const dir = towardDummy(p);
    ATK.shardHits = 0;
    spawnCrackLine(p, p.clone().addScaledVector(dir, 22), 5.5, 38);
    // the crack does not stay a crack: lances burst up along it, racing to the player and breaking over them
    { const to = DUMMY.g.position.clone().addScaledVector(dir, 1.6); SPIKES.line(p.clone().addScaledVector(dir, 1.2), to, 15, 1.3, 3.7, 38, { width: 2.0, life: 2.0 });
      const tHit = to.distanceTo(p) / 38; SPIKES.ring(DUMMY.g.position, 1.3, 6, 2.9, { lean: 0.25, delay: tHit - 0.06, jit: 0.04, life: 1.9 }); }
    const side = V(dir.z, 0, -dir.x);
    for (let i = 0; i < 34; i++) {
      const spread = (Math.random() - 0.5) * 0.42, d = dir.clone().addScaledVector(side, spread).normalize();
      const sp = 24 + Math.random() * 14;
      const s = 0.16 + Math.pow(Math.random(), 1.8) * 0.4;
      const c = SHARDS.spawn(p.clone().addScaledVector(d, 0.4 + Math.random() * 1.0).add(V(0, 0.2, 0)), d.multiplyScalar(sp).add(V(0, 1.6 + Math.random() * 4.4, 0)), s, 4.5 + Math.random() * 1.5, 10);
      c.q.setFromUnitVectors(V(0, 1, 0), c.v.clone().normalize());
    }
  } else if (h.kind === 'plant') {
    const p = axeNow(AXE_PTS.butt).setY(0);
    for (let i = 0; i < 10; i++) { const a = Math.random() * 6.28; PUFF.spawn(p, V(Math.cos(a) * 3, 0.6, Math.sin(a) * 3), 1.6, 0.8, 2.6, undefined, 0.7); }
    ATK.trauma = Math.min(1.2, ATK.trauma + 0.25);
  } else if (h.kind === 'release') {
    const p = axeNow(AXE_PTS.head);
    for (let i = 0; i < 40; i++) SPARK.spawn(p, V((Math.random() - 0.5) * 5, (Math.random() - 0.3) * 4, 3 + Math.random() * 6), 0.7 + Math.random() * 0.5, 0.03 + Math.random() * 0.03, 1.8);
  } else if (h.kind === 'axepass') {
    damage(dmg(), 'crit');
    const p = DUMMY.g.position.clone().add(V(0, 1.0, 0));
    for (let i = 0; i < 60; i++) SPARK.spawn(p, V((Math.random() - 0.5) * 12, Math.random() * 6, Math.random() * 10), 0.7, 0.05, 2);
    FLARE.spawn(p, 3.2, 0.6, 0.1); SHOCK.spawn(p, 34, 14, 0.6, false, 1.6);
  } else if (h.kind === 'axeland') {
    const p = H2W(ACTIONS[3].stuck.head).setY(0), fwd = V(0, 0, 1).applyQuaternion(homeQuat());
    impactBurst(p, 1.05, fwd, 0.6);
    SPIKES.ring(p, 1.7, 9, 2.6, { lean: 0.6, life: 2.8 });
    for (const a of [0, 0.7, -0.7]) spawnCrackLine(p, p.clone().addScaledVector(fwd.clone().applyAxisAngle(AX.y, a), 9 + Math.random() * 4), 3.5, 40);
    for (let i = 0; i < 40; i++) { const a = Math.random() * 6.283, sp = 4 + Math.random() * 9; DEBRIS.spawn(p.clone().add(V(Math.cos(a) * 0.8, 0.3, Math.sin(a) * 0.8)), V(Math.cos(a) * sp, 5 + Math.random() * 10, Math.sin(a) * sp), 0.08 + Math.pow(Math.random(), 2) * 0.4, 3.5); }
    ATK.trauma = Math.min(1.25, ATK.trauma + 1.0);
  } else if (h.kind === 'takeoff') {
    const p = model.getWorldPosition(new THREE.Vector3()).setY(0);
    spawnDecal(p, 6, 30); SHOCK.spawn(p, 30, 18, 0.7); CLOTH.impulse(p, 6, 10, 0.2);
    for (let i = 0; i < 30; i++) { const a = Math.random() * 6.283; DEBRIS.spawn(p.clone().add(V(Math.cos(a) * 1.2, 0.3, Math.sin(a) * 1.2)), V(Math.cos(a) * 3, 6 + Math.random() * 8, Math.sin(a) * 3 - 3), 0.08 + Math.random() * 0.3, 3); }
    for (let i = 0; i < 11; i++) { const a = Math.random() * 6.28, r = 1 + Math.random() * 1.6, sp = 3 + Math.random() * 5; PUFF.spawn(p.clone().add(V(Math.cos(a) * r, 0.3, Math.sin(a) * r)), V(Math.cos(a) * sp, 0.6 + Math.random(), Math.sin(a) * sp), 1.6 + Math.random(), 1 + Math.random(), 3.5 + Math.random() * 2, undefined, 0.45, 0, 0.2, 1.6, 0.6); }
    ATK.trauma = Math.min(1.2, ATK.trauma + 0.35);
  } else if (h.kind === 'land') {
    // one knee and a fist into the ice: the floor caves around him
    const p = model.getWorldPosition(new THREE.Vector3()).setY(0), fist = B.RightHand.getWorldPosition(new THREE.Vector3()).setY(0);
    impactBurst(fist, 0.6, null, 0.45);
    spawnDecal(p, 10, 36); SHOCK.spawn(p, 40, 34, 1.2); PILLAR.spawn(p, 34, 3.4);
    SPIKES.ring(p, 3.8, 15, 2.8, { lean: 0.6, delay: 0.03, life: 2.6 });
    for (let i = 0; i < 26; i++) {
      const a = Math.random() * 6.283, sp = 6 + Math.random() * 8;
      DEBRIS.spawn(p.clone().add(V(Math.cos(a) * 2.2, 0.2, Math.sin(a) * 2.2)), V(Math.cos(a) * sp, 2.5 + Math.random() * 5, Math.sin(a) * sp), 0.08 + Math.pow(Math.random(), 2) * 0.3, 3 + Math.random() * 1.5);
    }
    ATK.trauma = 1.25;
  } else if (h.kind === 'rip') {
    const p = H2W(ACTIONS[3].stuck.head).setY(0.3);
    for (let i = 0; i < 40; i++) { const a = Math.random() * 6.28; DEBRIS.spawn(p.clone(), V(Math.cos(a) * 4, 6 + Math.random() * 9, Math.sin(a) * 4), 0.1 + Math.random() * 0.35, 3.5); }
    for (let i = 0; i < 12; i++) { const a = Math.random() * 6.28; PUFF.spawn(p, V(Math.cos(a) * 2, 2 + Math.random() * 2, Math.sin(a) * 2), 1.8, 1, 4); }
    for (let i = 0; i < 90; i++) SPARK.spawn(p, V((Math.random() - 0.5) * 8, 4 + Math.random() * 10, (Math.random() - 0.5) * 8), 1.0, 0.05, 1.5);
    FLARE.spawn(p.clone().setY(1.2), 5, 0.6, 0.14);
    ATK.trauma = Math.min(1.2, ATK.trauma + 0.6);
  } else if (h.kind === 'burst') {
    coldBurst();
  } else if (h.kind === 'cold') {
    damage(Math.round(26 + Math.random() * 14), 'cold');
    const p = DUMMY.g.position.clone().add(V(0, 0.9, 0));
    for (let i = 0; i < 3; i++) PUFF.spawn(p, V((Math.random() - 0.5) * 1.2, 0.5 + Math.random() * 0.6, (Math.random() - 0.5) * 1.2), 1.4, 0.5, 1.6, [0.75, 0.88, 1.0], 0.45);
    for (let i = 0; i < 10; i++) SPARK.spawn(p.clone().add(V((Math.random() - 0.5) * 0.8, (Math.random() - 0.3) * 1.2, (Math.random() - 0.5) * 0.8)), V((Math.random() - 0.5) * 0.6, 0.4 + Math.random() * 0.6, (Math.random() - 0.5) * 0.6), 0.9, 0.035, 2.5);
  }
}

// ---------------------------------------------------------------- attack 4: eyes, gathering distortion, the burst, frost on the player's view
const COLD = { eye: 0, haze: 0, dim: 0, blastT0: -99, frost: 0, tint: 0, steam: 0, crackle: 0, acc: 0, cacc: 0, gather: 0, base: V(0, 0, 0) };
function coldBlast(t) { return t > 2.6 ? spring(t - 2.6, 9, 2.2) * 0.6 : 0; }
function coldTimeline(t) {
  COLD.eye = smooth(0.15, 1.15, t) * (1 - smooth(2.6, 3.4, t) * 0.6) * (1 - smooth(8.4, 9.4, t));
  COLD.haze = (smooth(1.55, 2.3, t) * 0.7 + smooth(2.22, 2.55, t) * 0.55) * (1 - smooth(2.6, 2.72, t));
  COLD.dim = smooth(1.7, 2.5, t) * (1 - smooth(2.6, 2.66, t)) * 0.14;
  COLD.gather = smooth(1.0, 2.2, t) * (1 - smooth(2.52, 2.62, t));
  COLD.frost = smooth(3.15, 5.6, t) * (1 - smooth(8.5, 9.6, t));
  COLD.tint = smooth(2.6, 3.4, t) * (1 - smooth(8.6, 9.6, t));
  COLD.steam = t > 2.6 ? Math.exp(-(t - 2.6) * 0.3) * (1 - smooth(7.8, 9.0, t)) : 0;
  COLD.crackle = t > 2.75 ? Math.exp(-(t - 2.75) * 0.8) * (1 - smooth(6.0, 7.0, t)) : 0;
  DUMMY.frost = smooth(2.9, 5.0, t) * (1 - smooth(8.6, 9.6, t));
}
function coldBurst() {
  COLD.blastT0 = FXT.value;
  const c = B.Spine2.getWorldPosition(new THREE.Vector3());
  const base = model.getWorldPosition(new THREE.Vector3()).setY(0);
  COLD.base.copy(base);
  ATK.trauma = 1.25;
  PILLAR.spawn(base, 44, 4.2); DOME.spawn(base.clone().setY(0.2), 44, 30); SHOCK.spawn(c, 44, 46, 1.5, false, 3.4); FLARE.spawn(c, 9, 0.6, 0.11);
  CLOTH.impulse(base.clone().setY(1.5), 15, 16, 0.7);
  { const butt = axeNow(AXE_PTS.butt).setY(0); spawnDecal(butt, 7, 34); }
  // electric discharge: strikes into the ice and forks into the air, out of the armour and the axe
  const onStrike = (b) => {
    const p = b.dst.clone().setY(0.05);
    for (let i = 0; i < 26; i++) SPARK.spawn(p, V((Math.random() - 0.5) * 9, 2 + Math.random() * 7, (Math.random() - 0.5) * 9), 0.5 + Math.random() * 0.6, 0.035 + Math.random() * 0.03, 2.2);
    PUFF.spawn(p.clone().setY(0.4), V((Math.random() - 0.5) * 2, 0.5, (Math.random() - 0.5) * 2), 2.2, 0.8, 3.2, [0.78, 0.86, 0.95], 0.4, 0, -0.2, 1.6);
  };
  // strikes land around him but never in the lanes toward the camera or the player; released as a rolling discharge
  const camA = Math.atan2(camera.position.x - base.x, camera.position.z - base.z), plA = Math.atan2(DUMMY.g.position.x - base.x, DUMMY.g.position.z - base.z);
  const clear = (a) => [camA, plA].every((q) => Math.abs(Math.atan2(Math.sin(a - q), Math.cos(a - q))) > 0.5);
  SPIKES.ring(base, 4.4, 14, 3.4, { lean: 0.5, delay: 0.04, jit: 0.1, life: 5.5, skip: (a) => !clear(a) });
  SPIKES.ring(base, 7.6, 20, 2.3, { lean: 0.62, delay: 0.2, jit: 0.14, life: 4.6, skip: (a) => !clear(a) });
  for (let i = 0, n = 0; n < 10 && i < 60; i++) {
    const a = Math.random() * 6.283; if (!clear(a)) continue; n++;
    const r = 4.5 + Math.random() * 5.5;
    const src = Math.random() < 0.35 ? axeWorldPoint(Math.random() < 0.5 ? AXE_PTS.tip : AXE_PTS.back) : bodyPoint(true);
    BOLTS.spawn({ src, dst: base.clone().add(V(Math.sin(a) * r, 0.03, Math.cos(a) * r)), ground: true, onStrike, w: 0.22, life: 0.18 + Math.random() * 0.2, nb: 2, peak: 1.2, jit: 0.6, t0: FXT.value + (n === 1 ? 0 : Math.pow(Math.random(), 1.4) * 0.6) });
  }
  for (let i = 0; i < 4; i++) {
    const src = bodyPoint(true);
    const d = src.clone().sub(c).setY(0).normalize().add(V(0, 0.35 + Math.random() * 0.8, 0)).normalize();
    BOLTS.spawn({ src, dst: src.clone().addScaledVector(d, 3.5 + Math.random() * 4), w: 0.16, life: 0.14 + Math.random() * 0.2, nb: 2, peak: 0.9, jit: 0.6, t0: FXT.value + Math.random() * 0.5 });
  }
  // cold vapour: blown off the armour, then sinking and rolling out over the ice like liquid-nitrogen fog
  for (let i = 0; i < 34; i++) {
    const p = bodyPoint(false);
    const out = p.clone().sub(c).setY(0); if (out.lengthSq() < 1e-4) out.set(Math.random() - 0.5, 0, Math.random() - 0.5); out.normalize();
    PUFF.spawn(p, out.multiplyScalar(2 + Math.random() * 4).add(V(0, -1.5 - Math.random() * 1.5, 0)), 3.4 + Math.random() * 1.4, 0.8 + Math.random() * 0.6, 2.6 + Math.random() * 1.4, [0.62, 0.7, 0.8], 0.3, 0.18 + Math.random() * 0.35, -1.8, 1.4, 0.8);
  }
  for (let i = 0; i < 44; i++) {
    const a = Math.random() * 6.283, sp = 4 + Math.random() * 9, r0 = 1.2 + Math.random() * 2.4;
    PUFF.spawn(base.clone().add(V(Math.sin(a) * r0, 0.2 + Math.random() * 0.4, Math.cos(a) * r0)), V(Math.sin(a) * sp, 0, Math.cos(a) * sp), 4 + Math.random() * 1.6, 2.4 + Math.random() * 1.6, 7 + Math.random() * 3.5, [0.6, 0.68, 0.78], 0.2, 0.3 + Math.random() * 0.35, -0.5, 1.0, 0.45);
  }
  for (let i = 0; i < 80; i++) {                                      // diamond dust
    const d = V(Math.random() - 0.5, Math.random() * 0.6, Math.random() - 0.5).normalize();
    SPARK.spawn(c.clone().addScaledVector(d, 2.5 + Math.random() * 3), d.multiplyScalar(3 + Math.random() * 7), 1.6 + Math.random() * 1.6, 0.022 + Math.random() * 0.025, 1.1);
  }
}
const RUBBLE = { t0: -1 };
function updateAttackFX(dt, realT) {
  FXT.value += dt;
  if (RUBBLE.t0 >= 0) {
    const k = 1 - smooth(0, 0.7, FXT.value - RUBBLE.t0);
    shards.forEach((s) => { s.mesh.scale.multiplyScalar(k); s.mesh.visible = k > 0.002; });
    chips.visible = k > 0.002;
  }
  SPIKES.update(dt); DOME.update(); SHOCK.update(); PILLAR.update(); WAVE.update();
  { const ds = simT - SEQ.shatter, ib = finished ? 0 : smooth(0.07, 0.1, ds) * (1 - smooth(0.26, 0.4, ds)), ab = ATK && !ATK.done ? ATK.burst : 0, b = Math.max(ib, ab);
    updateSmear(b * 0.86); lensPass.uniforms.uZoom.value += 0.45 * ab; lensPass.uniforms.uCA.value += 0.006 * ab; }
  GATHER.uniforms.uK.value = COLD.gather; if (COLD.gather > 0.001) GATHER.uniforms.uC.value.copy(B.Spine2.getWorldPosition(_p2));
  DEBRIS.step(dt); SHARDS.step(dt); DEBRIS.sync(); SHARDS.sync();
  DECALS.forEach((d) => { const age = FXT.value - d.t0; d.mesh.material.uniforms.uAge.value = age; d.mesh.visible = age < 6.5; });
  updateDummy(dt); updateDamage();
  // flash light
  const fa = FXT.value - FLASH.t0;
  fxLight.position.copy(FLASH.pos); fxLight.intensity = FLASH.k * Math.exp(-fa * 9) * 520; fxLight.distance = 70;
  // ground + fog shock ring (reuses the plant ring uniforms of the ground and fog shaders)
  const sa = FXT.value - U_ATK.shockT0;
  if (sa < 6) {
    const R = (U_ATK.shockK > 2 ? 60 : 16) * (1 - Math.exp(-sa * (U_ATK.shockK > 2 ? 1.6 : 3)));
    U.plantC.value.copy(U_ATK.shockC); U.plantR.value = R; U.plantI.value = U_ATK.shockK * Math.exp(-sa * 1.3);
    U.plantF.value = U_ATK.shockK > 2 ? Math.max(COLD.tint, 1 - smooth(0, 0.6, sa) * 0.4) : 0.55 * Math.exp(-sa * 1.2);
    fogPass.material.uniforms.uPlantR.value = R * 1.1; fogPass.material.uniforms.uPlantI.value = U.plantI.value;
  }
  // trail along the blade (sampled from the authored motion, or from the throw)
  updateTrail();
  // attack 4: eyes, heat haze, lightning, cold vapour, frost
  const eyeL = eyeGroup[0] ? eyeGroup[0].getWorldPosition(new THREE.Vector3()) : V(0, 0, 0), eyeR = eyeGroup[1] ? eyeGroup[1].getWorldPosition(new THREE.Vector3()) : V(0, 0, 0);
  EYEFX.uniforms.uEyeL.value.copy(eyeL); EYEFX.uniforms.uEyeR.value.copy(eyeR);
  EYEFX.uniforms.uBack.value.set(0, 0, -1).applyQuaternion(model.getWorldQuaternion(new THREE.Quaternion()));
  EYEFX.uniforms.uSide.value.copy(eyeR).sub(eyeL).normalize();
  EYEFX.uniforms.uK.value = COLD.eye;
  if (eyeGroup.length) {
    const k = 1 + COLD.eye * 0.9, flick = 1 + COLD.eye * 0.08 * Math.sin(realT * 37) * Math.sin(realT * 23);
    for (const i of [0, 1]) { eyeGroup[i].scale.multiplyScalar(k * flick); eyeGroup[i].material.color.setRGB(mix(1.6, 0.6, COLD.eye), mix(1.6, 1.15, COLD.eye), mix(1.6, 2.6, COLD.eye)); }
    eyeGroup[2].scale.x *= 1 + COLD.eye * 0.6; eyeGroup[2].material.color.setRGB(mix(0.9, 0.3, COLD.eye), mix(0.9, 0.7, COLD.eye), mix(0.9, 1.6, COLD.eye));
  }
  if (COLD.steam > 0.01 && dt > 0) {                                  // vapour keeps pouring off the frozen armour
    COLD.acc += dt * 22 * COLD.steam;
    while (COLD.acc >= 1) {
      COLD.acc -= 1;
      PUFF.spawn(bodyPoint(false), V((Math.random() - 0.5) * 1.0, -0.4 - Math.random() * 0.8, (Math.random() - 0.5) * 1.0), 2.4 + Math.random(), 0.4, 1.5 + Math.random() * 0.9, [0.66, 0.74, 0.84], 0.22, 0, -0.8, 1.5, 0.85);
    }
  }
  if (COLD.crackle > 0.01 && dt > 0) {                                // residual charge crawling over the armour and the axe
    COLD.cacc += dt * 8 * COLD.crackle;
    while (COLD.cacc >= 1) {
      COLD.cacc -= 1;
      const a = Math.random() < 0.3 ? axeWorldPoint(AXE_PTS.head) : bodyPoint(false);
      const toGround = Math.random() < 0.25;
      const b = toGround ? a.clone().add(V((Math.random() - 0.5) * 6, 0, (Math.random() - 0.5) * 6)).setY(0.03) : bodyPoint(false);
      BOLTS.spawn({ src: a, dst: b, w: 0.1, life: 0.08 + Math.random() * 0.12, nb: 1, peak: 0.7, rough: 0.28, jit: 0.3, ground: toGround });
    }
  }
  const bl = BOLTS.update();
  if (bl > 0.01) { fxLight.position.copy(BOLTS.centre).setY(Math.max(3, BOLTS.centre.y)); fxLight.color.setRGB(0.72, 0.84, 1.0); fxLight.intensity = Math.min(220, bl * 22); fxLight.distance = 40; }
  else fxLight.color.setRGB(0.75, 0.91, 1.0);
  const ca = FXT.value - COLD.blastT0;                                // the floor frosts over outward from his feet
  if (ca >= 0 && ca < 14 && COLD.tint > 0.001) {
    U.plantC.value.set(COLD.base.x, COLD.base.z); U.plantR.value = 44 * (1 - Math.exp(-ca * 0.9)); U.plantI.value = 0; U.plantF.value = COLD.tint;
    fogPass.material.uniforms.uPlantR.value = U.plantR.value; fogPass.material.uniforms.uPlantI.value = 0;
  }
  const lu = lensPass.uniforms;
  lu.uHzK.value = 0;
  if (COLD.haze > 0.001) {
    const pa = model.getWorldPosition(new THREE.Vector3()).setY(0.3).project(camera), pb = B.Head.getWorldPosition(new THREE.Vector3()).add(V(0, 1.4, 0)).project(camera);
    if (pa.z < 1 && pb.z < 1) {
      lu.uHzA.value.set(pa.x * 0.5 + 0.5, pa.y * 0.5 + 0.5); lu.uHzB.value.set(pb.x * 0.5 + 0.5, pb.y * 0.5 + 0.5);
      lu.uHzW.value = Math.max(0.06, Math.abs(pb.y - pa.y) * 0.5 * 0.42); lu.uHzK.value = COLD.haze;
    }
  }
  lu.uFrost.value = COLD.frost; lu.uCold.value = COLD.tint;
  renderer.toneMappingExposure *= 1 - COLD.dim;
  bloom.strength += COLD.eye * 0.12 + Math.min(0.2, BOLTS.level * 0.02);
}
const _p2 = new THREE.Vector3(), _shA = new THREE.Vector3(), _shB = new THREE.Vector3(), _shV = new THREE.Vector3(), _shC = new THREE.Vector3();
const SHED = { t: -9, n: 0 };
function updateTrail() {
  const tm = trail;
  if (!ATK || ATK.done) { tm.m.uniforms.uK.value = 0; return; }
  const def = ATK.def, t = ATK.t, P = freshParams();
  let prevTip = null;
  for (let i = 0; i < TRAIL_N; i++) {
    const ts = Math.max(0, t - i * 0.009);
    let ax;
    const free = def.freeAxe && def.freeAxe(ts);
    if (free) ax = { O: free.O, Q: free.Q };
    else {
      evalParams(def.tr, ts, P);
      const arc = def.rootArc && def.rootArc(ts); if (arc) P.root = arc;
      const mq = homeQuat().multiply(qAxis(AX.y, P.ry[0]));
      ax = axeFromParams(P, homeMatrixAt(P), mq);
    }
    const tip = axePoint(ax, AXE_PTS.tip), inner = axePoint(ax, AXE_PTS.inner);
    tm.pos.set([inner.x, inner.y, inner.z], i * 6); tm.pos.set([tip.x, tip.y, tip.z], i * 6 + 3);
    const spd = prevTip ? prevTip.distanceTo(tip) / 0.009 : 0;
    tm.spd[i * 2] = tm.spd[i * 2 + 1] = smooth(15, 38, spd);
    prevTip = tip;
  }
  tm.spd[0] = tm.spd[1] = tm.spd[2];
  // a fast edge sheds frost: glitter thrown off along the blade, a thread of cold mist left hanging in the arc
  if (tm.spd[2] > 0.3 && FXT.value - SHED.t > 0.011) {
    SHED.t = FXT.value; SHED.n++;
    _shA.fromArray(tm.pos, 3); _shB.fromArray(tm.pos, 0); _shV.fromArray(tm.pos, 9).sub(_shA).multiplyScalar(-1 / 0.009 * 0.1);
    for (let i = 0; i < 2; i++) { _p2.lerpVectors(_shB, _shA, 0.3 + Math.random() * 0.7);
      SPARK.spawn(_p2, _shC.set(Math.random() - 0.5, Math.random() - 0.2, Math.random() - 0.5).multiplyScalar(2.5).add(_shV), 0.35 + Math.random() * 0.5, 0.03 + Math.random() * 0.035, 2.6); }
    if (SHED.n % 3 === 0) { _p2.lerpVectors(_shB, _shA, 0.5 + Math.random() * 0.5); PUFF.spawn(_p2, _shC.copy(_shV).multiplyScalar(0.35), 0.7 + Math.random() * 0.4, 0.35, 1.3 + Math.random() * 0.6, [0.66, 0.84, 1.0], 0.3, 0, 0.1, 2.4); }
  }
  tm.mesh.geometry.attributes.position.needsUpdate = true; tm.mesh.geometry.attributes.aSpd.needsUpdate = true;
  tm.m.uniforms.uK.value = ATK.trailK;
}

// ---------------------------------------------------------------- UI
function syncAttackButtons() {
  if (TEST) return;
  document.querySelectorAll('[data-attack]').forEach((b) => { b.disabled = !finished || ATK_UI.busy; b.setAttribute('aria-pressed', String(!!(ATK && !ATK.done && String(ATK.id) === b.dataset.attack))); });
  const ph = $('hudPhase'); if (ph && ATK && !ATK.done) ph.textContent = `공격 ${ATK.id} · ${ATK.def.name}`;
}
if (!TEST) document.querySelectorAll('[data-attack]').forEach((b) => b.addEventListener('click', () => startAttack(+b.dataset.attack)));

