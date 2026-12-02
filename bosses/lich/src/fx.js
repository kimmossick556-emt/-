// FX library. Everything is pooled and allocation-free per frame.
//   Particles : instanced billboards whose motion is solved in the vertex shader from spawn data (drag + gravity),
//               so the CPU only writes new spawns into a ring buffer. Kinds: spark, fire(->smoke), ember, glow, dist.
//   Decals    : pooled ground quads (scorch, crack star, shock ring, rune flare, fissure, heat pool).
//   Trail     : tapered camera-facing ribbon with scrolling noise.
//   Debris    : instanced rocks with CPU bounce physics and cooling glow.
// FX draw without a depth buffer in their own pass and fade / hide against the opaque pass's depth (soft particles).
import * as THREE from 'three';
import { NOISE, DEPTH } from './glsl.js';
import { FX_LAYER, DIST_LAYER } from './stage.js';

const R = Math.random, rnd = (a, b) => a + R() * (b - a);
const PREMULT = { blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.OneFactor, blendDstAlpha: THREE.OneMinusSrcAlphaFactor };
const ADD = { blending: THREE.AdditiveBlending };

const P_VERT = /* glsl */`
attribute vec2 corner; attribute vec4 iA, iB, iC, iD, iE;
uniform float uTime, uTurb;
varying vec2 vUv; varying float vK, vSeed, vHeat, vVZ, vAux; varying vec3 vTint;
void main(){
  float age = uTime - iA.w, life = iB.w, k = age / max(life, 1e-4);
  if (age < 0.0 || k >= 1.0 || life <= 0.0) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; }
  float drag = iC.z; vec3 g = vec3(0.0, -iC.w, 0.0), v0 = iB.xyz, p, v;
  if (drag > 1e-3) { float e = exp(-drag * age); vec3 vt = g / drag; p = iA.xyz + (v0 - vt) * (1.0 - e) / drag + vt * age; v = (v0 - vt) * e + vt; }
  else { p = iA.xyz + v0 * age + 0.5 * g * age * age; v = v0 + g * age; }
  float sd = iD.x;
  p += uTurb * vec3(sin(age * 3.1 + sd * 41.0), sin(age * 2.3 + sd * 17.0) * 0.6, cos(age * 2.7 + sd * 23.0)) * min(age, 1.5);
  if (iC.w > 0.0 && p.y < 0.025) { p.y = 0.025; v.y = 0.0; v.xz *= 0.2; }
  float size = mix(iC.x, iC.y, 1.0 - (1.0 - k) * (1.0 - k));
  vec4 mv = viewMatrix * vec4(p, 1.0);
  if (iD.z > 0.0) { vec3 vv = (viewMatrix * vec4(v, 0.0)).xyz; float sp = length(vv.xy); vec2 dir = sp > 1e-4 ? vv.xy / sp : vec2(0.0, 1.0);
    mv.xy += dir * corner.y * size * (1.0 + iD.z * sp) + vec2(-dir.y, dir.x) * corner.x * size; }
  else { float a = sd * 6.283 + iD.w * age, c = cos(a), s = sin(a); mv.xy += mat2(c, -s, s, c) * corner * size; }
  gl_Position = projectionMatrix * mv;
  vUv = corner + 0.5; vK = k; vSeed = sd; vHeat = iD.y; vVZ = -mv.z; vTint = iE.rgb; vAux = iE.a;
}`;
const P_HEAD = /* glsl */`uniform float uTime; varying vec2 vUv; varying float vK, vSeed, vHeat, vVZ, vAux; varying vec3 vTint;\n` + NOISE;
const P_FRAG = {
  spark: DEPTH + /* glsl */`void main(){ vec2 c = (vUv - 0.5) * 2.0; float core = max(0.0, 1.0 - abs(c.x)) * max(0.0, 1.0 - c.y * c.y); core *= core;
    float h = vHeat * (0.22 + 0.78 * pow(1.0 - vK, 1.5)) * (0.8 + 0.2 * sin(uTime * 43.0 + vSeed * 90.0));
    float a = core * smoothstep(0.0, 0.05, vK) * (1.0 - smoothstep(0.8, 1.0, vK)) * softFade(vVZ, 0.12);
    gl_FragColor = vec4(fireRamp(h) * vTint * a, 1.0); }`,
  ember: DEPTH + /* glsl */`void main(){ float d = length(vUv - 0.5) * 2.0; float core = exp(-d * d * 5.0) - 0.007;
    float tw = 0.55 + 0.45 * sin(uTime * (9.0 + vSeed * 14.0) + vSeed * 70.0);
    float a = max(core, 0.0) * tw * smoothstep(0.0, 0.12, vK) * (1.0 - smoothstep(0.55, 1.0, vK)) * softFade(vVZ, 0.1);
    gl_FragColor = vec4(fireRamp(vHeat * (1.0 - 0.5 * vK)) * vTint * a, 1.0); }`,
  glow: DEPTH + /* glsl */`void main(){ float d = length(vUv - 0.5) * 2.0; float g = exp(-d * d * 3.2) - 0.04; if (g <= 0.0) discard;
    float a = g * pow(1.0 - vK, 1.0 + vAux) * smoothstep(0.0, 0.02, vK) * (0.35 + 0.65 * softFade(vVZ, 0.8));
    gl_FragColor = vec4(fireRamp(vHeat * (1.0 - 0.55 * vK)) * vTint * a, 1.0); }`,
  fire: DEPTH + /* glsl */`void main(){ vec2 c = (vUv - 0.5) * 2.0; float r = length(c); float t = uTime * 0.5 + vSeed * 13.0;
    float n = fbm(c * 2.3 + vSeed * 17.0 + vec2(0.0, -t * 1.4 - vK * 2.0)), n2 = fbm(c * 5.2 - vSeed * 9.0 + vec2(t * 0.6, -t * 2.2));
    float body = 1.0 - smoothstep(0.12, 1.0, r + (n - 0.5) * 1.15); if (body < 0.004) discard;                 // ragged silhouette
    float erode = smoothstep(vK * 1.25 - 0.25, vK * 1.25 + 0.15, body * (0.45 + 0.9 * n2));                  // burns away through the noise, never a flat fade
    float temp = vHeat * pow(1.0 - vK, 2.3) * (0.2 + 1.05 * body) * (0.3 + 2.6 * n2 * n);                      // hot core, dark veins between the flames
    vec3 emis = fireRamp(temp);
    float soot = vAux * erode * smoothstep(0.02, 0.25, vK) * (1.0 - smoothstep(0.6, 1.0, vK)) * smoothstep(0.0, 0.5, body);
    vec3 N = normalize(vec3(c, sqrt(max(0.05, 1.0 - min(r * r, 0.95))))); float lam = clamp(N.y * 0.5 + 0.5 + (n2 - 0.5) * 0.7, 0.0, 1.0);
    vec3 smoke = mix(vec3(0.010, 0.005, 0.005), vec3(0.10, 0.04, 0.028), lam * lam) + fireRamp(temp * 0.5) * 0.2;
    float fade = softFade(vVZ, 0.45) * smoothstep(0.0, 0.035, vK), alpha = soot * 0.9 * fade;
    gl_FragColor = vec4((emis * erode * fade + smoke * alpha) * vTint, alpha); }`,
  dist: DEPTH.replace(/uRes/g, 'uDistRes') + /* glsl */`void main(){ vec2 c = (vUv - 0.5) * 2.0; float r = length(c); if (r > 1.0) discard; vec2 dir = c / max(r, 1e-3); float a;
    if (vAux > 0.5) { float w = 0.16; float q = (r - (0.12 + 0.82 * vK)) / w; a = exp(-q * q) * (1.0 - vK) * (1.0 - vK); }             // shock front
    else { float n = fbm(c * 2.2 + vSeed * 9.0 + vec2(0.0, -uTime * 1.3)); dir = vec2(n - 0.5, fbm(c * 2.2 - vSeed * 5.0 + vec2(uTime, 0.0)) - 0.5) * 2.0;
      a = (1.0 - smoothstep(0.3, 1.0, r)) * sin(3.1416 * clamp(vK, 0.0, 1.0)); }                                                         // heat shimmer
    a *= hardVis(vVZ, 0.3);
    gl_FragColor = vec4(dir * a * vHeat * 0.035, 0.0, 1.0); }`,
};

export function createFx(stage) {
  const { scene, FXU } = stage;
  const quad = new Float32Array([-0.5, -0.5, 0.5, -0.5, 0.5, 0.5, -0.5, 0.5]);
  const systems = [];

  class Particles {
    constructor(kind, max, { blend = ADD, order = 10, turb = 0, layer = FX_LAYER } = {}) {
      this.max = max; this.head = 0; this.lo = max; this.hi = -1; this.alive = 0;
      this.data = new Float32Array(max * 20);
      const ib = this.ib = new THREE.InstancedInterleavedBuffer(this.data, 20); ib.setUsage(THREE.DynamicDrawUsage);
      const g = new THREE.InstancedBufferGeometry(); g.setAttribute('corner', new THREE.BufferAttribute(quad, 2)); g.setIndex([0, 1, 2, 0, 2, 3]);
      g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(12), 3));
      ['iA', 'iB', 'iC', 'iD', 'iE'].forEach((n, i) => g.setAttribute(n, new THREE.InterleavedBufferAttribute(ib, 4, i * 4)));
      g.instanceCount = max;
      this.mesh = new THREE.Mesh(g, new THREE.ShaderMaterial({ uniforms: { ...FXU, uTurb: { value: turb } }, vertexShader: P_VERT, fragmentShader: P_HEAD + P_FRAG[kind],
        transparent: true, depthTest: false, depthWrite: false, ...blend }));
      this.mesh.frustumCulled = false; this.mesh.renderOrder = order; this.mesh.layers.set(layer); scene.add(this.mesh); systems.push(this);
    }
    // x y z, vx vy vz, life, size0 size1, drag, gravity, heat, stretch, spin, tint r g b, aux
    emit(x, y, z, vx, vy, vz, life, s0, s1, drag, grav, heat, stretch = 0, spin = 0, r = 1, g = 1, b = 1, aux = 0) {
      const i = this.head, o = i * 20, d = this.data; this.head = (i + 1) % this.max;
      d[o] = x; d[o + 1] = y; d[o + 2] = z; d[o + 3] = FXU.uTime.value; d[o + 4] = vx; d[o + 5] = vy; d[o + 6] = vz; d[o + 7] = life;
      d[o + 8] = s0; d[o + 9] = s1; d[o + 10] = drag; d[o + 11] = grav; d[o + 12] = R(); d[o + 13] = heat; d[o + 14] = stretch; d[o + 15] = spin;
      d[o + 16] = r; d[o + 17] = g; d[o + 18] = b; d[o + 19] = aux;
      if (i < this.lo) this.lo = i; if (i > this.hi) this.hi = i;
    }
    flush() { if (this.hi < 0) return; this.ib.clearUpdateRanges(); this.ib.addUpdateRange(this.lo * 20, (this.hi - this.lo + 1) * 20); this.ib.needsUpdate = true; this.lo = this.max; this.hi = -1; }
    clear() { this.data.fill(0); this.lo = 0; this.hi = this.max - 1; }
  }
  const sparks = new Particles('spark', 5000, { order: 14 });
  const embers = new Particles('ember', 2600, { order: 13, turb: 0.16 });
  const fire = new Particles('fire', 1500, { blend: PREMULT, order: 11 });
  const glow = new Particles('glow', 220, { order: 15 });
  const dist = new Particles('dist', 160, { order: 1, layer: DIST_LAYER });

  // ---------------------------------------------------------------- decals on the floor
  const DMAX = 96, dd = new Float32Array(DMAX * 12); let dHead = 0;
  const dib = new THREE.InstancedInterleavedBuffer(dd, 12); dib.setUsage(THREE.DynamicDrawUsage);
  const dg = new THREE.InstancedBufferGeometry(); dg.setAttribute('corner', new THREE.BufferAttribute(quad, 2)); dg.setIndex([0, 1, 2, 0, 2, 3]);
  dg.setAttribute('position', new THREE.BufferAttribute(new Float32Array(12), 3));
  ['iA', 'iB', 'iC'].forEach((n, i) => dg.setAttribute(n, new THREE.InterleavedBufferAttribute(dib, 4, i * 4))); dg.instanceCount = DMAX;
  const decalMesh = new THREE.Mesh(dg, new THREE.ShaderMaterial({ uniforms: { ...FXU }, transparent: true, depthTest: false, depthWrite: false, ...PREMULT,
    vertexShader: /* glsl */`attribute vec2 corner; attribute vec4 iA, iB, iC; uniform float uTime; varying vec2 vUv; varying float vK, vKind, vSeed, vVZ, vAge; varying vec4 vP;
      void main(){ float age = uTime - iB.x, k = age / max(iB.y, 1e-4); if (age < 0.0 || k >= 1.0 || iB.y <= 0.0) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; }
        float c = cos(iA.w), s = sin(iA.w); vec2 sz = iB.z > 3.5 && iB.z < 4.5 ? vec2(iC.y, iA.z) : vec2(iA.z);
        vec2 q = corner * sz; if (iB.z > 3.5 && iB.z < 4.5) q.y += iA.z * 0.5; q = mat2(c, -s, s, c) * q;
        vec4 mv = viewMatrix * vec4(iA.x + q.x, 0.012 + iB.z * 0.002, iA.y + q.y, 1.0); gl_Position = projectionMatrix * mv;
        vUv = corner + 0.5; vK = k; vKind = iB.z; vSeed = iB.w; vVZ = -mv.z; vAge = age; vP = iC; }`,
    fragmentShader: /* glsl */`uniform float uTime; varying vec2 vUv; varying float vK, vKind, vSeed, vVZ, vAge; varying vec4 vP;
      ${NOISE}
      ${DEPTH}
      void main(){ vec2 c = (vUv - 0.5) * 2.0; float r = length(c), ang = atan(c.y, c.x); vec3 emis = vec3(0.0); float alpha = 0.0; float I = vP.x;
        if (vKind < 0.5) {                                   // scorch: soot that stays, embers that cool
          float n = fbm(c * 3.0 + vSeed * 31.0), edge = 1.0 - smoothstep(0.45, 1.0, r + (n - 0.5) * 0.7);
          float rays = pow(vnoise(vec2(ang * 5.0 + vSeed * 9.0, r * 2.0)), 2.0);
          alpha = edge * (0.62 + 0.3 * rays) * smoothstep(0.0, 0.03, vK) * (1.0 - smoothstep(0.7, 1.0, vK));
          float hot = edge * pow(max(1.0 - vAge / 1.8, 0.0), 2.0) * (0.3 + 1.2 * smoothstep(0.5, 0.8, fbm(c * 7.0 + vSeed * 3.0)));
          emis = fireRamp(hot * I) * hot;
        } else if (vKind < 1.5) {                            // crack star: fractures racing out, cooling from the tips inward
          float reach = smoothstep(0.0, 0.12, vK) ; float cr = crack(c * 3.2 + vSeed * 13.0) , radial = abs(sin(ang * 4.0 + fbm(c * 2.0 + vSeed) * 5.0));
          float line = (1.0 - smoothstep(0.0, 0.07 + 0.05 * (1.0 - r), cr)) * (1.0 - smoothstep(reach * 0.9, reach, r)) * (1.0 - smoothstep(0.75, 1.0, r));
          float cool = pow(max(1.0 - vK * (0.6 + 0.9 * r), 0.0), 1.6);
          emis = fireRamp((0.35 + 0.75 * cool) * I) * line * cool * (0.6 + 0.4 * radial);
          alpha = line * 0.7 * (1.0 - vK);
          emis += fireRamp(0.5 * I) * exp(-r * r * 5.0) * cool * 0.5;
        } else if (vKind < 2.5) {                            // shock ring skimming the floor
          float front = 0.08 + 0.9 * (1.0 - pow(1.0 - vK, 2.6)); float w = 0.02 + 0.07 * vK; float q = (r - front) / w;
          float n = fbm(vec2(ang * 6.0 + vSeed * 7.0, r * 3.0 - uTime * 0.5));
          float ring = exp(-q * q) * (0.45 + 0.9 * n) + exp(-pow((r - front * 0.86) / (w * 2.2), 2.0)) * 0.25 * n;
          emis = fireRamp((1.15 - vK * 0.9) * I) * ring * pow(1.0 - vK, 1.3);
        } else if (vKind < 3.5) {                            // rune flare: turning glyph rings
          float a2 = ang + uTime * 0.5 * (vSeed - 0.5) * 4.0; float bands = 0.0;
          for (int i = 0; i < 3; i++) { float fi = float(i); float rr = 0.42 + fi * 0.22; float seg = step(0.35, vnoise(vec2(floor((a2 * (fi + 1.0) + fi) * (5.0 + fi * 4.0)), fi + vSeed * 9.0)));
            bands += exp(-pow((r - rr) / 0.018, 2.0)) + seg * exp(-pow((r - rr - 0.06) / 0.035, 2.0)) * 0.7; }
          float spokes = pow(abs(cos(a2 * 6.0)), 40.0) * smoothstep(0.2, 0.4, r) * (1.0 - smoothstep(0.8, 0.95, r));
          float env = smoothstep(0.0, 0.12, vK) * (1.0 - smoothstep(0.55, 1.0, vK));
          emis = fireRamp(0.72 * I) * (bands + spokes * 0.6) * env;
        } else if (vKind < 4.5) {                            // fissure: a jagged glowing seam that opens along its length
          float y = vUv.y, x = (vUv.x - 0.5) * 2.0; float open = smoothstep(0.0, 1.0, (vAge / max(vP.z, 1e-3) - y) * 6.0);
          float wob = (fbm(vec2(y * 9.0 + vSeed * 20.0, vSeed)) - 0.5) * 1.2 + (vnoise(vec2(y * 40.0, vSeed * 7.0)) - 0.5) * 0.35;
          float d = abs(x - wob); float core = exp(-d * d * 60.0), halo = exp(-d * d * 5.0);
          float cool = pow(max(1.0 - vK, 0.0), 1.2) * (0.75 + 0.25 * sin(uTime * 9.0 + y * 30.0));
          emis = (fireRamp(1.05 * I * cool) * core + fireRamp(0.5 * I * cool) * halo * 0.55) * open * smoothstep(0.0, 0.04, y) * (1.0 - smoothstep(0.9, 1.0, y));
          alpha = core * open * 0.8 * (1.0 - vK);
        } else {                                              // heat pool: molten light on the floor
          float n = fbm(c * 2.5 + vSeed * 11.0 + uTime * 0.2); float g = exp(-r * r * (2.5 + 2.0 * n));
          emis = fireRamp((0.45 + 0.4 * n) * I) * g * smoothstep(0.0, 0.1, vK) * pow(1.0 - vK, 1.5);
        }
        float vis = hardVis(vVZ, 0.12); gl_FragColor = vec4((emis) * vis, alpha * vis); }` }));
  decalMesh.frustumCulled = false; decalMesh.renderOrder = 2; decalMesh.layers.set(FX_LAYER); scene.add(decalMesh);
  // kind: 0 scorch 1 cracks 2 ring 3 rune 4 fissure 5 pool
  function decal(kind, x, z, size, life, intensity = 1, rot = R() * 6.283, p1 = 0, p2 = 0) {
    const o = dHead * 12; dHead = (dHead + 1) % DMAX;
    dd[o] = x; dd[o + 1] = z; dd[o + 2] = size; dd[o + 3] = rot; dd[o + 4] = FXU.uTime.value; dd[o + 5] = life; dd[o + 6] = kind; dd[o + 7] = R();
    dd[o + 8] = intensity; dd[o + 9] = p1; dd[o + 10] = p2; dd[o + 11] = 0; dib.needsUpdate = true;
  }

  // ---------------------------------------------------------------- ribbons
  const trails = [];
  class Trail {
    constructor(n = 40, width = 0.16, heat = 1, life = 0.45) {
      this.n = n; this.width = width; this.life = life; this.pts = new Float32Array(n * 4); this.count = 0; this.head = 0;
      const g = new THREE.BufferGeometry(); this.pos = new Float32Array(n * 6); const uv = new Float32Array(n * 6), idx = [];
      for (let i = 0; i < n - 1; i++) idx.push(2 * i, 2 * i + 1, 2 * i + 3, 2 * i, 2 * i + 3, 2 * i + 2);
      g.setAttribute('position', new THREE.BufferAttribute(this.pos, 3)); g.setAttribute('uvk', new THREE.BufferAttribute(uv, 3)); g.setIndex(idx); this.uv = uv;
      this.mat = new THREE.ShaderMaterial({ uniforms: { ...FXU, uHeat: { value: heat } }, transparent: true, depthTest: false, depthWrite: false, side: THREE.DoubleSide, ...ADD,
        vertexShader: 'attribute vec3 uvk; varying vec3 vU; varying float vVZ; void main(){ vU = uvk; vec4 mv = modelViewMatrix * vec4(position, 1.0); vVZ = -mv.z; gl_Position = projectionMatrix * mv; }',
        fragmentShader: `uniform float uTime, uHeat; varying vec3 vU; varying float vVZ;\n${NOISE}\n${DEPTH}
          void main(){ float t = vU.x, across = 1.0 - abs(vU.y * 2.0 - 1.0);
            float n = fbm(vec2(vU.z * 3.0 - uTime * 5.0, vU.y * 2.5 + uTime * 0.7)), n2 = fbm(vec2(vU.z * 8.0 - uTime * 8.0, vU.y * 6.0));
            float body = pow(max(across, 0.0), 0.8 + 2.6 * t) * (1.0 - t);
            float heat = body * (0.35 + 1.3 * n * n2 * 1.5) * uHeat - t * 0.25 * (1.0 - n);
            if (heat < 0.02) discard; gl_FragColor = vec4(fireRamp(heat) * smoothstep(0.02, 0.25, heat) * softFade(vVZ, 0.2), 1.0); }` });
      this.mesh = new THREE.Mesh(g, this.mat); this.mesh.frustumCulled = false; this.mesh.renderOrder = 12; this.mesh.layers.set(FX_LAYER); this.mesh.visible = false; scene.add(this.mesh); trails.push(this);
      this.dist = 0;
    }
    push(v) { const t = FXU.uTime.value; const i = this.head * 4; this.pts[i] = v.x; this.pts[i + 1] = v.y; this.pts[i + 2] = v.z; this.pts[i + 3] = t; this.head = (this.head + 1) % this.n; this.count = Math.min(this.n, this.count + 1); }
    reset() { this.count = 0; this.mesh.visible = false; }
    build(cam) {
      const t = FXU.uTime.value, n = this.n; let live = 0;
      for (let j = 0; j < this.count; j++) { const i = ((this.head - 1 - j + n * 2) % n) * 4; if (t - this.pts[i + 3] > this.life) break; live++; }
      this.mesh.visible = live > 2; if (live < 3) { if (live === 0) this.count = 0; return; }
      const cx = cam.position.x, cy = cam.position.y, cz = cam.position.z, P = this.pts; let len = 0;
      for (let j = 0; j < n; j++) {
        const jj = Math.min(j, live - 1), i = ((this.head - 1 - jj + n * 2) % n) * 4, ia = ((this.head - 1 - Math.max(jj - 1, 0) + n * 2) % n) * 4, ib = ((this.head - 1 - Math.min(jj + 1, live - 1) + n * 2) % n) * 4;
        let tx = P[ia] - P[ib], ty = P[ia + 1] - P[ib + 1], tz = P[ia + 2] - P[ib + 2]; const vx = cx - P[i], vy = cy - P[i + 1], vz = cz - P[i + 2];
        let sx = ty * vz - tz * vy, sy = tz * vx - tx * vz, sz = tx * vy - ty * vx; const sl = Math.hypot(sx, sy, sz) || 1;
        const age = Math.min(1, (t - P[i + 3]) / this.life), w = j >= live ? 0 : this.width * (0.35 + 0.65 * Math.sin(Math.PI * Math.min(1, age * 1.4 + 0.25))) / sl;
        if (j > 0 && j < live) len += Math.hypot(P[i] - P[ia], P[i + 1] - P[ia + 1], P[i + 2] - P[ia + 2]);
        const o = j * 6; this.pos[o] = P[i] - sx * w; this.pos[o + 1] = P[i + 1] - sy * w; this.pos[o + 2] = P[i + 2] - sz * w; this.pos[o + 3] = P[i] + sx * w; this.pos[o + 4] = P[i + 1] + sy * w; this.pos[o + 5] = P[i + 2] + sz * w;
        this.uv[o] = age; this.uv[o + 1] = 0; this.uv[o + 2] = len; this.uv[o + 3] = age; this.uv[o + 4] = 1; this.uv[o + 5] = len;
      }
      this.mesh.geometry.attributes.position.needsUpdate = true; this.mesh.geometry.attributes.uvk.needsUpdate = true;
    }
  }

  // ---------------------------------------------------------------- debris: rocks that bounce, skid and cool
  const RMAX = 240, rockGeo = new THREE.IcosahedronGeometry(1, 0);
  { const p = rockGeo.attributes.position; for (let i = 0; i < p.count; i++) { const k = 0.7 + 0.6 * Math.abs((Math.sin(i * 12.9898) * 43758.5453) % 1); p.setXYZ(i, p.getX(i) * k, p.getY(i) * k * 0.75, p.getZ(i) * k); } rockGeo.computeVertexNormals(); }
  const heatAttr = new THREE.InstancedBufferAttribute(new Float32Array(RMAX), 1); heatAttr.setUsage(THREE.DynamicDrawUsage); rockGeo.setAttribute('iHeat', heatAttr);
  const rockMat = new THREE.MeshStandardMaterial({ color: 0x1a0d0c, roughness: 0.6, metalness: 0.1, flatShading: true, envMapIntensity: 0.6 });
  rockMat.onBeforeCompile = (sh) => { sh.vertexShader = 'attribute float iHeat; varying float vHt;\n' + sh.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n vHt = iHeat;');
    sh.fragmentShader = 'varying float vHt;\n' + NOISE + sh.fragmentShader.replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n totalEmissiveRadiance += fireRamp(vHt * 0.62) * (0.5 + 0.5 * fbm3(vViewPosition * 9.0)) * vHt;'); };
  const rocks = new THREE.InstancedMesh(rockGeo, rockMat, RMAX); rocks.frustumCulled = false; rocks.castShadow = true; rocks.instanceMatrix.setUsage(THREE.DynamicDrawUsage); scene.add(rocks);
  const rk = { p: new Float32Array(RMAX * 3), v: new Float32Array(RMAX * 3), ax: new Float32Array(RMAX * 3), ang: new Float32Array(RMAX), spin: new Float32Array(RMAX), life: new Float32Array(RMAX), size: new Float32Array(RMAX), heat: new Float32Array(RMAX), head: 0 };
  const _m = new THREE.Matrix4(), _q = new THREE.Quaternion(), _s = new THREE.Vector3(), _p = new THREE.Vector3(), _ax = new THREE.Vector3();
  _m.makeScale(0, 0, 0); for (let i = 0; i < RMAX; i++) rocks.setMatrixAt(i, _m);
  function rock(x, y, z, vx, vy, vz, size, heat = 0.8, life = rnd(1.8, 3.2)) { const i = rk.head; rk.head = (i + 1) % RMAX;
    rk.p[i * 3] = x; rk.p[i * 3 + 1] = y; rk.p[i * 3 + 2] = z; rk.v[i * 3] = vx; rk.v[i * 3 + 1] = vy; rk.v[i * 3 + 2] = vz; _ax.set(R() - 0.5, R() - 0.5, R() - 0.5).normalize();
    rk.ax[i * 3] = _ax.x; rk.ax[i * 3 + 1] = _ax.y; rk.ax[i * 3 + 2] = _ax.z; rk.ang[i] = R() * 6; rk.spin[i] = rnd(-12, 12); rk.life[i] = life; rk.size[i] = size; rk.heat[i] = heat; }
  function stepRocks(dt) { let any = false;
    for (let i = 0; i < RMAX; i++) { if (rk.life[i] <= 0) continue; any = true; rk.life[i] -= dt; const o = i * 3;
      rk.v[o + 1] -= 11 * dt; rk.p[o] += rk.v[o] * dt; rk.p[o + 1] += rk.v[o + 1] * dt; rk.p[o + 2] += rk.v[o + 2] * dt;
      const fl = rk.size[i] * 0.55; if (rk.p[o + 1] < fl) { rk.p[o + 1] = fl; if (rk.v[o + 1] < -1.2) { rk.v[o + 1] *= -0.32; rk.spin[i] *= 0.6; } else rk.v[o + 1] = 0; rk.v[o] *= 0.62; rk.v[o + 2] *= 0.62; }
      rk.ang[i] += rk.spin[i] * dt; rk.heat[i] *= Math.exp(-dt * 1.6); heatAttr.array[i] = rk.heat[i];
      const s = rk.size[i] * Math.min(1, Math.max(rk.life[i], 0) * 2.5);
      _ax.set(rk.ax[o], rk.ax[o + 1], rk.ax[o + 2]); _q.setFromAxisAngle(_ax, rk.ang[i]); _p.set(rk.p[o], rk.p[o + 1], rk.p[o + 2]); _s.setScalar(s); _m.compose(_p, _q, _s); rocks.setMatrixAt(i, _m); }
    if (any) { rocks.instanceMatrix.needsUpdate = true; heatAttr.needsUpdate = true; } }

  // ---------------------------------------------------------------- composite effects (the layered recipes)
  const _v = new THREE.Vector3();
  const fx = {
    sparks, embers, fire, glow, dist, decal, rock, Trail,
    /** radial burst of streak sparks */
    sparkBurst(p, n, speed, { up = 0.6, heat = 1.1, size = 0.035, life = [0.35, 0.9], grav = 9, drag = 1.6, dir = null, cone = 1, stretch = 0.09 } = {}) {
      for (let i = 0; i < n; i++) { let x = R() * 2 - 1, y = R() * 2 - 1, z = R() * 2 - 1; const l = Math.hypot(x, y, z) || 1; x /= l; y = y / l * (1 - up) + up * R(); z /= l;
        if (dir) { x = dir.x + x * cone; y = dir.y + y * cone; z = dir.z + z * cone; }
        const s = speed * rnd(0.3, 1); sparks.emit(p.x, p.y, p.z, x * s, y * s, z * s, rnd(life[0], life[1]), size * rnd(0.6, 1.4), size * 0.3, drag, grav, heat * rnd(0.75, 1.15), stretch); } },
    /** rolling fire that turns to smoke */
    fireBall(p, n, radius, speed, { heat = 1.2, life = [0.5, 1.1], smoke = 0.8, lift = 1.4, size = 1, tint = 1 } = {}) {
      for (let i = 0; i < n; i++) { const a = R() * 6.283, e = Math.acos(rnd(-0.3, 1)), s = speed * rnd(0.2, 1), sx = Math.sin(e) * Math.cos(a), sy = Math.cos(e), sz = Math.sin(e) * Math.sin(a);
        fire.emit(p.x + sx * radius * R(), p.y + sy * radius * R() * 0.7, p.z + sz * radius * R(), sx * s, sy * s * 0.8 + 0.4, sz * s, rnd(life[0], life[1]), radius * size * rnd(0.7, 1.1), radius * size * rnd(2.0, 3.0), 2.6, -lift, heat * rnd(0.8, 1.15), 0, rnd(-0.7, 0.7), tint, tint, tint, smoke); } },
    smokePuff(p, n, radius, { life = [1.4, 2.6], rise = 0.8, spread = 0.5, dark = 0.9, heat = 0.12 } = {}) {
      for (let i = 0; i < n; i++) fire.emit(p.x + rnd(-1, 1) * radius * 0.5, p.y + rnd(0, 1) * radius * 0.5, p.z + rnd(-1, 1) * radius * 0.5, rnd(-1, 1) * spread, rnd(0.3, 1) * rise, rnd(-1, 1) * spread, rnd(life[0], life[1]), radius * rnd(0.8, 1.2), radius * rnd(2.4, 3.6), 0.9, -0.35, heat, 0, rnd(-0.4, 0.4), 1, 1, 1, dark); },
    flash(p, size, heat = 1.5, life = 0.12, soft = 1) { glow.emit(p.x, p.y, p.z, 0, 0, 0, life, size * 0.4, size * 0.7, 0, 0, heat * 0.7, 0, 0, 1, 1, 1, soft); },
    shock(p, size, life = 0.5, power = 1) { dist.emit(p.x, p.y, p.z, 0, 0, 0, life, size * 0.3, size, 0, 0, power, 0, 0, 1, 1, 1, 1); },
    haze(p, size, life = 1.2, power = 0.6, rise = 0.5) { dist.emit(p.x, p.y, p.z, 0, rise, 0, life, size * 0.7, size, 0, 0, power, 0, 0, 1, 1, 1, 0); },
    emberPuff(p, n, speed, { rise = 1.2, life = [1.2, 3.2], size = 0.035, heat = 0.95, spread = 0.3 } = {}) {
      for (let i = 0; i < n; i++) embers.emit(p.x + rnd(-1, 1) * spread, p.y + rnd(-1, 1) * spread * 0.6, p.z + rnd(-1, 1) * spread, rnd(-1, 1) * speed, rnd(0.2, 1) * speed + 0.2, rnd(-1, 1) * speed, rnd(life[0], life[1]), size * rnd(0.6, 1.5), size * 0.4, 0.9, -rise, heat * rnd(0.7, 1.1)); },
    debris(p, n, speed, { up = 1, size = 0.1, heat = 0.9, spread = 0.2 } = {}) {
      for (let i = 0; i < n; i++) { const a = R() * 6.283, s = speed * rnd(0.3, 1); rock(p.x + rnd(-1, 1) * spread, Math.max(0.05, p.y), p.z + rnd(-1, 1) * spread, Math.cos(a) * s, rnd(0.5, 1.3) * s * up, Math.sin(a) * s, size * rnd(0.45, 1.4), heat * rnd(0.5, 1)); } },
    /** the full layered explosion: flash -> fire -> sparks + rocks -> smoke + scorch -> light + shock */
    explosion(p, k = 1, { ground = true, rocks: nr = 10 } = {}) {
      fx.flash(p, 2.6 * k, 1.6, 0.09); fx.flash(p, 5 * k, 0.75, 0.3, 2);
      fx.fireBall(p, Math.round(20 * k), 0.3 * k, 3.6 * k, { heat: 1.5, smoke: 0.9 });
      fx.sparkBurst(p, Math.round(70 * k), 9 * k, { up: 0.35, heat: 1.2 });
      fx.emberPuff(p, Math.round(26 * k), 1.6 * k, { spread: 0.3 * k });
      fx.shock(p, 4.6 * k, 0.42, 1.1 * k); stage.lights.flash(_v.copy(p).setY(Math.max(p.y, 0.6)), 46 * k, 0.5, 0xff8a40, 8 + 4 * k);
      if (ground) { decal(2, p.x, p.z, 3.6 * k, 0.5, 1); decal(0, p.x, p.z, 1.5 * k, 9, 1); decal(1, p.x, p.z, 1.9 * k, 3.2, 1); fx.debris(p, Math.round(nr * k), 4.2 * k, { size: 0.085 * k }); }
      const sx = p.x, sy = p.y, sz = p.z; setTimeoutSim(0.12, () => fx.smokePuff(_v.set(sx, sy, sz), Math.round(7 * k), 0.5 * k));
      stage.addTrauma(0.3 * k); },
    count: () => systems.length,
    update(dt) { for (let i = timers.length - 1; i >= 0; i--) { timers[i].t -= dt; if (timers[i].t <= 0) { const f = timers[i].f; timers.splice(i, 1); f(); } } stepRocks(dt); },
    prepare(cam) { for (const s of systems) s.flush(); for (const t of trails) t.build(cam); },
    clear() { systems.forEach((s) => s.clear()); trails.forEach((t) => t.reset()); timers.length = 0; dd.fill(0); dib.needsUpdate = true; rk.life.fill(0); _m.makeScale(0, 0, 0); for (let i = 0; i < RMAX; i++) rocks.setMatrixAt(i, _m); rocks.instanceMatrix.needsUpdate = true; },
    after: (t, f) => setTimeoutSim(t, f),
  };
  const timers = [];
  function setTimeoutSim(t, f) { timers.push({ t, f }); }
  return fx;
}

// Mesh shaders shared by the choreography ------------------------------------------------------------------
/** flame shell for a sphere: view-dependent turbulent corona (orbs, sun) */
export function shellMaterial(FXU, { heat = 1, speed = 1, scale = 3 } = {}) {
  return new THREE.ShaderMaterial({ uniforms: { ...FXU, uHeat: { value: heat }, uSpeed: { value: speed }, uScale: { value: scale } }, transparent: true, depthTest: false, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.FrontSide,
    vertexShader: 'varying vec3 vN, vV, vO; varying float vVZ; void main(){ vO = position; vec4 mv = modelViewMatrix * vec4(position, 1.0); vV = normalize(-mv.xyz); vN = normalize(normalMatrix * normal); vVZ = -mv.z; gl_Position = projectionMatrix * mv; }',
    fragmentShader: `uniform float uTime, uHeat, uSpeed, uScale; varying vec3 vN, vV, vO; varying float vVZ;\n${NOISE}\n${DEPTH}
      void main(){ float f = clamp(dot(normalize(vN), normalize(vV)), 0.0, 1.0);
        float n = fbm3(vO * uScale + vec3(0.0, -uTime * 1.4 * uSpeed, uTime * 0.3)), n2 = fbm3(vO * uScale * 2.3 - vec3(uTime * 0.5, uTime * 2.2 * uSpeed, 0.0));
        float lick = smoothstep(0.0, 0.75, f + (n - 0.5) * 0.9);            // ragged limb
        float h = (0.25 + 0.95 * pow(f, 1.6) + (n2 - 0.5) * 0.7) * lick * uHeat;
        if (h < 0.03) discard; gl_FragColor = vec4(fireRamp(h) * smoothstep(0.03, 0.3, h) * softFade(vVZ, 0.3), 1.0); }` });
}
/** radial corona billboard: fbm rays breathing out of a hot disc */
export function coronaMaterial(FXU, { heat = 1 } = {}) {
  return new THREE.ShaderMaterial({ uniforms: { ...FXU, uHeat: { value: heat } }, transparent: true, depthTest: false, depthWrite: false, blending: THREE.AdditiveBlending,
    vertexShader: 'varying vec2 vUv; varying float vVZ; void main(){ vUv = uv; vec4 mv = modelViewMatrix * vec4(0.0, 0.0, 0.0, 1.0); vec2 sc = vec2(length(modelMatrix[0].xyz), length(modelMatrix[1].xyz)); mv.xy += position.xy * sc; vVZ = -mv.z; gl_Position = projectionMatrix * mv; }',
    fragmentShader: `uniform float uTime, uHeat; varying vec2 vUv; varying float vVZ;\n${NOISE}\n${DEPTH}
      void main(){ vec2 c = (vUv - 0.5) * 2.0; float r = length(c), a = atan(c.y, c.x);
        float rays = fbm(vec2(a * 3.2, r * 1.6 - uTime * 0.9)) * 0.7 + fbm(vec2(a * 9.0 + 4.0, r * 3.0 - uTime * 1.7)) * 0.3;
        float fall = exp(-r * r * 3.4), reach = smoothstep(1.0, 0.15, r + (1.0 - rays) * 0.55);
        float h = (fall * 1.1 + reach * rays * 0.75) * uHeat; h *= 1.0 - smoothstep(0.85, 1.0, r);
        if (h < 0.02) discard; gl_FragColor = vec4(fireRamp(h) * smoothstep(0.02, 0.3, h) * (0.3 + 0.7 * softFade(vVZ, 1.2)), 1.0); }` });
}
/** vertical light pillar (open cylinder, uv.y up) */
export function pillarMaterial(FXU) {
  return new THREE.ShaderMaterial({ uniforms: { ...FXU, uHeat: { value: 0 } }, transparent: true, depthTest: false, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
    vertexShader: 'varying vec2 vUv; varying vec3 vN, vV; varying float vVZ; void main(){ vUv = uv; vec4 mv = modelViewMatrix * vec4(position, 1.0); vV = normalize(-mv.xyz); vN = normalize(normalMatrix * normal); vVZ = -mv.z; gl_Position = projectionMatrix * mv; }',
    fragmentShader: `uniform float uTime, uHeat; varying vec2 vUv; varying vec3 vN, vV; varying float vVZ;\n${NOISE}\n${DEPTH}
      void main(){ float f = abs(dot(normalize(vN), normalize(vV))); float n = fbm(vec2(vUv.x * 14.0, vUv.y * 5.0 - uTime * 3.0));
        float h = pow(f, 1.5) * (0.35 + 0.9 * n) * (1.0 - smoothstep(0.35, 1.0, vUv.y)) * smoothstep(0.0, 0.04, vUv.y) * uHeat;
        if (h < 0.02) discard; gl_FragColor = vec4(fireRamp(h) * smoothstep(0.02, 0.25, h) * softFade(vVZ, 0.4), 1.0); }` });
}
/** slash crescent: u along the sweep (0 tail .. 1 head), v across (0 inner .. 1 cutting edge); uProg reveals and burns it away */
export function slashMaterial(FXU) {
  return new THREE.ShaderMaterial({ uniforms: { ...FXU, uProg: { value: 0 }, uHeat: { value: 1 } }, transparent: true, depthTest: false, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
    vertexShader: 'varying vec2 vUv; varying float vVZ; void main(){ vUv = uv; vec4 mv = modelViewMatrix * vec4(position, 1.0); vVZ = -mv.z; gl_Position = projectionMatrix * mv; }',
    fragmentShader: `uniform float uTime, uProg, uHeat; varying vec2 vUv; varying float vVZ;\n${NOISE}\n${DEPTH}
      void main(){ float u = vUv.x, v = vUv.y; float head = uProg * 1.35;                      // sweeps past the end, tail burns up behind it
        float lead = 1.0 - smoothstep(head - 0.02, head + 0.015, u), tail = smoothstep(head - 0.95, head - 0.2, u);
        float n = fbm(vec2(u * 14.0 - uTime * 2.0, v * 3.0)), n2 = fbm(vec2(u * 34.0, v * 9.0 + uTime * 3.0));
        float edge = exp(-pow((v - 0.9) / 0.05, 2.0)) * 1.5 + exp(-pow((v - 0.9) / 0.2, 2.0)) * 0.5;      // white-hot cutting edge
        float body = smoothstep(0.0, 0.9, v) * (0.25 + 0.95 * n) * (1.0 - smoothstep(0.93, 1.0, v));
        float burn = smoothstep(0.0, 0.5, tail - (1.0 - n2) * 0.5 * (1.0 - tail));
        float h = (edge + body * 0.85) * lead * burn * uHeat * (0.7 + 0.5 * n2) * smoothstep(0.0, 0.05, u);
        if (h < 0.03) discard; gl_FragColor = vec4(fireRamp(min(h, 1.45)) * smoothstep(0.03, 0.3, h) * softFade(vVZ, 0.25), 1.0); }` });
}
