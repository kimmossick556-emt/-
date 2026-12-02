// Doom Sun — the ultimate's charge, built to own the frame.
//   body      shaded star: warped convection cells, sunspots, bright limb, colour temperature rising with the charge
//   corona    radial streaks + turning flares out to ~5.6 units, flame-tongue prominences arcing off the surface
//   inflow    800 stretched streaks spiralling in from 8-10 units and off the floor, accelerating; 4 thick spiral ribbons
//   rings     three gyroscopic glyph rings that tilt, and spin faster with every pulse
//   ground    large magic circle + glowing cracks spreading under the lich, dust and rocks lifting toward the sun
//   light     the sun becomes the key light; ambient dims, vignette tightens, light shafts and heat haze follow it
import * as THREE from 'three';
import { NOISE, DEPTH } from './glsl.js';
import { FX_LAYER } from './stage.js';

const R = Math.random, rnd = (a, b) => a + R() * (b - a);
const sstep = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
export const SUN_R = 1.8, CORONA_R = 5.6;

export function createDoomSun(stage, lich, fx, hooks) {
  const { scene, FXU, FU, lights } = stage, { B } = lich;
  const add = (m, order) => { m.layers.set(FX_LAYER); m.frustumCulled = false; m.renderOrder = order; m.visible = false; scene.add(m); return m; };
  const mat = (o) => new THREE.ShaderMaterial({ transparent: true, depthTest: false, depthWrite: false, blending: THREE.AdditiveBlending, ...o });
  const U = { uTemp: { value: 0 }, uPulse: { value: 0 }, uGain: { value: 0 }, uC: { value: new THREE.Vector3() }, uSunR: { value: 1 }, uReveal: { value: 0 }, uI: { value: 0 }, uSpread: { value: 0 }, uSpin: { value: 0 } };

  // ---- (a) the star itself
  const body = add(new THREE.Mesh(new THREE.IcosahedronGeometry(1, 6), mat({ blending: THREE.NormalBlending, uniforms: { ...FXU, uTemp: U.uTemp, uPulse: U.uPulse },
    vertexShader: 'varying vec3 vO, vN, vV; varying float vVZ; void main(){ vO = position; vec4 mv = modelViewMatrix * vec4(position, 1.0); vV = normalize(-mv.xyz); vN = normalize(normalMatrix * normal); vVZ = -mv.z; gl_Position = projectionMatrix * mv; }',
    fragmentShader: `uniform float uTime, uTemp, uPulse; varying vec3 vO, vN, vV; varying float vVZ;\n${NOISE}\n${DEPTH}
      void main(){ vec3 p = normalize(vO); float t = uTime * 0.13;
        vec3 q = p * 2.6 + vec3(0.0, t * 1.3, 0.0); vec3 warp = vec3(fbm3(q + t), fbm3(q + vec3(3.1, -t, 1.7)), fbm3(q + vec3(7.7, 2.2, t)));
        float flow = fbm3(q + 1.8 * warp);                                        // slow rolling plasma
        float cell = vnoise3(p * 9.0 + warp * 2.2 + vec3(0.0, t * 2.5, 0.0)), gran = 1.0 - abs(2.0 * cell - 1.0);   // convection cells: bright centres, dark lanes
        float fine = vnoise3(p * 26.0 + warp * 4.0 - t * 3.0);
        float spots = smoothstep(0.6, 0.78, fbm3(p * 1.5 - vec3(t * 0.4, 0.0, t * 0.3)));    // sunspots
        float f = clamp(dot(normalize(vN), normalize(vV)), 0.0, 1.0), limb = pow(1.0 - f, 2.0);
        float heat = 0.34 + 0.46 * flow + 0.30 * smoothstep(0.25, 0.95, gran) + 0.10 * fine - 0.5 * spots;
        heat = mix(heat, 1.08, limb * 0.8);                                         // the limb burns brightest
        heat = heat * mix(0.5, 0.9, uTemp) + uPulse * 0.25;
        gl_FragColor = vec4(fireRamp(heat) * (0.7 + 0.25 * uTemp), 1.0) * hardVis(vVZ, 0.05); }` })), 10);

  // ---- (b) corona billboard + prominences
  const corona = add(new THREE.Mesh(new THREE.PlaneGeometry(1, 1), mat({ uniforms: { ...FXU, uTemp: U.uTemp, uPulse: U.uPulse },
    vertexShader: 'varying vec2 vUv; varying float vVZ; void main(){ vUv = uv; vec4 mv = modelViewMatrix * vec4(0.0, 0.0, 0.0, 1.0); mv.xy += position.xy * vec2(length(modelMatrix[0].xyz), length(modelMatrix[1].xyz)); vVZ = -mv.z; gl_Position = projectionMatrix * mv; }',
    fragmentShader: `uniform float uTime, uTemp, uPulse; varying vec2 vUv; varying float vVZ;\n${NOISE}\n${DEPTH}
      void main(){ vec2 c = (vUv - 0.5) * 2.0; float r = length(c), a = atan(c.y, c.x), r0 = ${(SUN_R / CORONA_R).toFixed(4)}; if (r > 1.0) discard;
        float d = max(r - r0, 0.0) / (1.0 - r0);                                    // 0 at the limb .. 1 at the rim
        float streak = pow(fbm(vec2(a * 9.0, d * 1.3 - uTime * 0.35)), 1.6) * 0.75 + pow(fbm(vec2(a * 31.0 + 5.0, d * 2.4 - uTime * 0.8)), 2.2) * 0.6;
        float flare = 0.0; for (int i = 0; i < 5; i++) { float fi = float(i); float aa = a - fi * 1.2566 - uTime * (0.05 + 0.02 * fi) * (mod(fi, 2.0) < 0.5 ? 1.0 : -1.0);
          flare += pow(max(cos(aa * 1.0), 0.0), 60.0 + 30.0 * fi) * (1.0 - d * (0.9 - 0.12 * fi)); }
        float inner = exp(-d * 7.0), glow = exp(-d * 2.6) * 0.5;
        float tongues = smoothstep(0.55, 0.95, fbm(vec2(a * 5.0 + uTime * 0.2, uTime * 0.5))) * exp(-d * 9.0) * 1.2;      // flames licking off the limb
        float h = (inner * 1.05 + glow * (0.45 + 0.9 * streak) + streak * (1.0 - d) * (1.0 - d) * 0.5 + flare * 0.55 + tongues) * (0.3 + 0.26 * uTemp) + uPulse * 0.16 * exp(-d * 3.0);
        h *= 1.0 - smoothstep(0.82, 1.0, r); h *= smoothstep(r0 * 0.93, r0 * 1.0, r) * 0.9 + 0.1;
        if (h < 0.012) discard; gl_FragColor = vec4(fireRamp(h) * smoothstep(0.012, 0.2, h) * (0.25 + 0.75 * softFade(vVZ, 2.0)), 1.0); }` })), 8);
  const promMat = mat({ side: THREE.DoubleSide, uniforms: { ...FXU, uTemp: U.uTemp },
    vertexShader: 'varying vec2 vUv; varying float vVZ; void main(){ vUv = uv; vec4 mv = modelViewMatrix * vec4(position, 1.0); vVZ = -mv.z; gl_Position = projectionMatrix * mv; }',
    fragmentShader: `uniform float uTime, uTemp; varying vec2 vUv; varying float vVZ;\n${NOISE}\n${DEPTH}
      void main(){ float u = vUv.x, n = fbm(vec2(u * 7.0 - uTime * 1.6, vUv.y * 5.0 + uTime * 0.5)), n2 = fbm(vec2(u * 19.0 - uTime * 3.0, vUv.y * 9.0));
        float ends = sin(3.1416 * u); float h = pow(ends, 0.7) * (0.35 + 1.1 * n * n2 * 1.8) * (0.7 + 0.5 * uTemp);
        if (h < 0.04) discard; gl_FragColor = vec4(fireRamp(h) * smoothstep(0.04, 0.3, h) * softFade(vVZ, 0.4), 1.0); }` });
  const proms = add(new THREE.Group(), 11); proms.visible = false;
  for (let i = 0; i < 6; i++) { const ar = rnd(0.28, 0.6), m = new THREE.Mesh(new THREE.TorusGeometry(ar, rnd(0.035, 0.07), 6, 28, Math.PI * rnd(1.0, 1.25)), promMat);
    const dir = new THREE.Vector3(rnd(-1, 1), rnd(-0.7, 1), rnd(-0.3, 1)).normalize(); m.position.copy(dir).multiplyScalar(0.97); m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir); m.rotateY(R() * 6.283); m.rotateZ(-Math.PI * 0.08);
    m.layers.set(FX_LAYER); m.frustumCulled = false; m.renderOrder = 11; proms.add(m); }

  // ---- (c) matter streaming in: stateless looping streaks, solved in the vertex shader
  const NI = 800, seed = new Float32Array(NI * 4), seed2 = new Float32Array(NI * 4);
  for (let i = 0; i < NI; i++) { const ground = i % 4 === 0, a = R() * 6.283, e = Math.acos(rnd(-0.75, 0.9)), r0 = rnd(8, 10);
    if (ground) { const rr = rnd(2.2, 8.5); seed.set([Math.cos(a) * rr, -1, Math.sin(a) * rr, 1], i * 4); }                 // born on the floor (y is set from the sun height)
    else seed.set([Math.sin(e) * Math.cos(a) * r0, Math.cos(e) * r0, Math.sin(e) * Math.sin(a) * r0, 0], i * 4);
    seed2.set([R(), rnd(0.75, 1.35), rnd(0.6, 1.5), R()], i * 4); }
  const ig = new THREE.InstancedBufferGeometry(); ig.setAttribute('position', new THREE.BufferAttribute(new Float32Array(12), 3));
  ig.setAttribute('corner', new THREE.BufferAttribute(new Float32Array([-0.5, -0.5, 0.5, -0.5, 0.5, 0.5, -0.5, 0.5]), 2)); ig.setIndex([0, 1, 2, 0, 2, 3]);
  ig.setAttribute('aA', new THREE.InstancedBufferAttribute(seed, 4)); ig.setAttribute('aB', new THREE.InstancedBufferAttribute(seed2, 4)); ig.instanceCount = NI;
  const inflow = add(new THREE.Mesh(ig, mat({ uniforms: { ...FXU, uC: U.uC, uSunR: U.uSunR, uGain: U.uGain },
    vertexShader: /* glsl */`attribute vec2 corner; attribute vec4 aA, aB; uniform float uTime, uSunR, uGain; uniform vec3 uC; varying vec2 vUv; varying float vK, vVZ, vG, vSeed;
      vec3 rot(vec3 v, vec3 k, float a){ float c = cos(a), s = sin(a); return v * c + cross(k, v) * s + k * dot(k, v) * (1.0 - c); }
      vec3 path(float k){ vec3 A = aA.w > 0.5 ? vec3(aA.x, -uC.y + 0.05, aA.z) : aA.xyz;                 // start, relative to the sun
        vec3 ax = aA.w > 0.5 ? vec3(0.0, 1.0, 0.0) : normalize(cross(A, vec3(0.3, 1.0, 0.2)));
        float fall = 1.0 - k * k * (0.55 + 0.45 * k);                                                    // accelerating fall
        vec3 d = rot(A, ax, 4.2 * aB.z * pow(k, 1.6));
        return uC + d * (fall * (1.0 - uSunR * 0.75 / length(A)) + uSunR * 0.75 / length(A)); }
      void main(){ float k = fract(uTime * 0.62 * aB.y + aB.x); vSeed = aB.w;
        float on = step(aB.w, uGain * 1.05) * smoothstep(0.0, 0.1, k) * (1.0 - smoothstep(0.86, 1.0, k));
        if (on < 0.004) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; }
        vec3 p = path(k), p2 = path(max(k - 0.035, 0.0)); vec4 mv = viewMatrix * vec4(p, 1.0); vec3 vv = (viewMatrix * vec4(p - p2, 0.0)).xyz;
        float sp = length(vv.xy); vec2 dir = sp > 1e-5 ? vv.xy / sp : vec2(0.0, 1.0); float w = (aA.w > 0.5 ? 0.075 : 0.045) * (0.6 + 0.8 * aB.w);
        mv.xy += dir * corner.y * (w + sp * 1.5) + vec2(-dir.y, dir.x) * corner.x * w;
        gl_Position = projectionMatrix * mv; vUv = corner + 0.5; vK = k; vVZ = -mv.z; vG = on * (aA.w > 0.5 ? 0.8 : 1.0); }`,
    fragmentShader: `uniform float uTime; varying vec2 vUv; varying float vK, vVZ, vG, vSeed;\n${NOISE}\n${DEPTH}
      void main(){ vec2 c = (vUv - 0.5) * 2.0; float core = max(0.0, 1.0 - abs(c.x)) * max(0.0, 1.0 - c.y * c.y); core *= core;
        float h = (0.42 + 0.6 * vK * vK) * (0.8 + 0.2 * sin(uTime * 37.0 + vSeed * 80.0));              // heats up as it falls in
        gl_FragColor = vec4(fireRamp(h) * core * vG * softFade(vVZ, 0.2), 1.0); }` })), 13);

  // ---- (c2) thick spiral ribbons feeding the star
  const ribbons = add(new THREE.Group(), 9);
  const ribMat = mat({ side: THREE.DoubleSide, uniforms: { ...FXU, uReveal: U.uReveal, uTemp: U.uTemp },
    vertexShader: 'varying vec2 vUv; varying float vVZ; void main(){ vUv = uv; vec4 mv = modelViewMatrix * vec4(position, 1.0); vVZ = -mv.z; gl_Position = projectionMatrix * mv; }',
    fragmentShader: `uniform float uTime, uReveal, uTemp; varying vec2 vUv; varying float vVZ;\n${NOISE}\n${DEPTH}
      void main(){ float s = vUv.x, v = vUv.y * 2.0 - 1.0;                                             // s: 0 far end .. 1 at the star
        float n = fbm(vec2(s * 10.0 + uTime * 2.6, v * 1.6)), n2 = fbm(vec2(s * 34.0 + uTime * 5.5, v * 4.0 + 3.0));
        float core = exp(-v * v * 9.0) * 1.2 + exp(-v * v * 2.2) * 0.45 * n;
        float gate = smoothstep(1.0 - uReveal * 1.25, 1.0 - uReveal * 1.25 + 0.25, s);                  // grows outward from the star as the charge builds
        float h = core * (0.3 + 1.15 * n * n2 * 1.7) * gate * smoothstep(0.0, 0.12, s) * (0.5 + 0.7 * s) * (0.7 + 0.5 * uTemp);
        if (h < 0.03) discard; gl_FragColor = vec4(fireRamp(h) * smoothstep(0.03, 0.28, h) * softFade(vVZ, 0.5), 1.0); }` });
  for (let i = 0; i < 4; i++) { const N = 90, pos = [], uv = [], idx = [], th0 = i * 1.5708;
    for (let j = 0; j <= N; j++) { const s = j / N, r = 9.6 - 8.0 * Math.pow(s, 0.8), th = th0 + 5.4 * s, w = 0.55 * Math.pow(1 - s, 0.6) + 0.1, cx = Math.cos(th), sz = Math.sin(th), lift = 1.6 * Math.pow(1 - s, 1.5) * Math.sin(th * 0.7 + i);
      pos.push(cx * (r - w), lift, sz * (r - w), cx * (r + w), lift, sz * (r + w)); uv.push(s, 0, s, 1); if (j < N) idx.push(2 * j, 2 * j + 1, 2 * j + 3, 2 * j, 2 * j + 3, 2 * j + 2); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(idx);
    const m = new THREE.Mesh(g, ribMat); m.rotation.set(0.5 * Math.sin(i * 2.1) + 0.25, 0, 0.45 * Math.cos(i * 1.7)); m.layers.set(FX_LAYER); m.frustumCulled = false; m.renderOrder = 9; ribbons.add(m); }

  // ---- (d) gyroscopic rune rings
  const ringMat = () => mat({ side: THREE.DoubleSide, uniforms: { ...FXU, uI: { value: 0 }, uSeed: { value: R() * 10 } },
    vertexShader: 'varying vec2 vP; varying float vVZ; void main(){ vP = position.xy; vec4 mv = modelViewMatrix * vec4(position, 1.0); vVZ = -mv.z; gl_Position = projectionMatrix * mv; }',
    fragmentShader: `uniform float uTime, uI, uSeed; varying vec2 vP; varying float vVZ;\n${NOISE}\n${DEPTH}
      void main(){ float r = length(vP), a = atan(vP.y, vP.x); float q = (r - 0.86) / 0.14;                       // 0 inner edge .. 1 outer edge
        float rail = exp(-pow((q - 0.06) / 0.035, 2.0)) + exp(-pow((q - 0.94) / 0.035, 2.0));
        float cellA = floor(a * 28.6479 + 0.5); float g = h21(vec2(cellA, uSeed)); vec2 lp = vec2(fract(a * 28.6479 + 0.5) - 0.5, q - 0.5);    // 180 glyph cells round the ring
        float glyph = step(0.3, g) * (step(abs(lp.x), 0.3) * step(abs(lp.y), 0.26)) * step(0.35, h21(floor(vec2(lp.x * 5.0 + 9.0, lp.y * 6.0 + 9.0)) + cellA * 1.7 + uSeed));
        float tick = step(0.47, abs(fract(a * 3.8197) - 0.5)) * step(0.3, q) * step(q, 0.7);
        float h = (rail * 0.9 + glyph * 0.85 + tick * 0.7) * uI; if (h < 0.03) discard;
        gl_FragColor = vec4(fireRamp(min(h, 1.2)) * softFade(vVZ, 0.3), 1.0); }` });
  const ringGeo = new THREE.RingGeometry(0.86, 1.0, 128, 1);
  const rings = [0, 1, 2].map((i) => { const m = add(new THREE.Mesh(ringGeo, ringMat()), 12); return { m, ang: R() * 6, tilt: new THREE.Vector3(rnd(-1, 1), rnd(-0.3, 0.3), rnd(-1, 1)).normalize(), rad: [1.42, 1.72, 2.05][i], rate: [1.1, -0.8, 0.6][i] }; });

  // ---- (e) ground: magic circle + spreading cracks under the lich
  const ground = add(new THREE.Mesh(new THREE.PlaneGeometry(26, 26), mat({ uniforms: { ...FXU, uI: U.uI, uSpread: U.uSpread, uSpin: U.uSpin },
    vertexShader: 'varying vec2 vP; varying float vVZ; void main(){ vP = position.xy; vec4 mv = modelViewMatrix * vec4(position, 1.0); vVZ = -mv.z; gl_Position = projectionMatrix * mv; }',
    fragmentShader: `uniform float uTime, uI, uSpread, uSpin; varying vec2 vP; varying float vVZ;\n${NOISE}\n${DEPTH}
      float poly(vec2 p, float n, float rot){ float a = atan(p.y, p.x) + rot, seg = 6.2832 / n; return cos(floor(0.5 + a / seg) * seg - a) * length(p); }
      void main(){ float r = length(vP), a = atan(vP.y, vP.x); float h = 0.0; const float RC = 6.6;
        if (r < RC + 0.3) { float rr = r / RC;
          h += exp(-pow((rr - 0.985) / 0.008, 2.0)) + exp(-pow((rr - 0.93) / 0.006, 2.0)) + exp(-pow((rr - 0.62) / 0.006, 2.0)) * 0.8 + exp(-pow((rr - 0.3) / 0.008, 2.0)) * 0.7;
          float a1 = a + uSpin; float cellA = floor(a1 * 15.2789); float gq = (rr - 0.94) / 0.045;                                 // glyph band between the two outer rings
          vec2 lp = vec2(fract(a1 * 15.2789) - 0.5, gq - 0.5);
          h += step(0.0, gq) * step(gq, 1.0) * step(abs(lp.x), 0.32) * step(0.42, h21(floor(vec2(lp.x * 6.0 + 9.0, lp.y * 7.0 + 9.0)) + cellA * 2.3)) * step(0.25, h21(vec2(cellA, 3.0))) * 0.9;
          float t1 = abs(poly(vP / RC, 3.0, uSpin * 0.6) - 0.31), t2 = abs(poly(vP / RC, 3.0, -uSpin * 0.6 + 3.1416) - 0.31), hx = abs(poly(vP / RC, 6.0, uSpin * 0.25) - 0.80);
          h += (exp(-t1 * t1 * 26000.0) + exp(-t2 * t2 * 26000.0)) * step(rr, 0.63) * 0.9 + exp(-hx * hx * 26000.0) * step(rr, 0.93) * 0.7;
          h += pow(abs(cos((a - uSpin * 0.4) * 12.0)), 90.0) * step(0.3, rr) * step(rr, 0.62) * 0.6;                                // spokes
          h += exp(-rr * rr * 3.0) * 0.16; h *= uI; }
        // cracks racing outward from the circle's centre, glowing hotter near it
        float reach = uSpread * 11.5; float cr = crack(vP * 0.75 + 4.2), cr2 = crack(vP * 2.1 - 1.7);
        float line = (1.0 - smoothstep(0.0, 0.05, cr)) + (1.0 - smoothstep(0.0, 0.04, cr2)) * 0.45;
        float mask = (1.0 - smoothstep(reach - 1.6, reach, r)) * smoothstep(0.4, 1.4, r) * (0.55 + 0.45 * sin(uTime * 6.0 + r * 1.3 + fbm(vP) * 6.0));
        float hc = line * mask * (0.45 + 0.9 * exp(-r * 0.22)) * step(0.001, uSpread);
        float tot = h + hc; if (tot < 0.02) discard; gl_FragColor = vec4((fireRamp(min(h, 1.15)) + fireRamp(min(hc, 1.1)) * 1.1) * hardVis(vVZ, 0.15), 1.0); }` })), 3);
  ground.rotation.x = -Math.PI / 2; ground.position.y = 0.022;

  const st = { on: false, pulses: 0, spin: 0, mood: 0, pulse: 0, pos: new THREE.Vector3(), S: 0, cracks: 0 };
  const _v = new THREE.Vector3(), _q = new THREE.Quaternion(), all = [body, corona, proms, inflow, ribbons, ground, ...rings.map((r) => r.m)];
  const acc = {}; const every = (key, rate, dt, f) => { acc[key] = (acc[key] || 0) + rate * dt; let n = 0; while (acc[key] >= 1 && n++ < 30) { acc[key] -= 1; f(); } };
  const api = {
    get pos() { return st.pos; }, get S() { return st.S; },
    hide() { all.forEach((m) => { m.visible = false; }); st.on = false; st.pulses = 0; st.mood = 0; st.cracks = 0; stage.mood(0); FU.uRay.value.z = 0; },
    /** a charge beat: the star has just stepped up (authored with overshoot); answer with shock, refraction, flash, a jump in ring speed and a camera kick */
    pulse(i) { st.pulses = i + 1; st.pulse = 1; const p = st.pos;
      fx.shock(p, 16 + 6 * i, 0.7, 1.8 + 0.4 * i); fx.shock(p, 9 + 3 * i, 0.4, 1.2); fx.flash(p, 6 + 2 * i, 1.05, 0.1); fx.flash(p, 14 + 4 * i, 0.5, 0.4, 2);
      fx.decal(2, 0, 0, 13 + 4 * i, 0.7, 1.0); fx.decal(2, 0, 0, 8 + 3 * i, 0.5, 0.9); stage.flash(0.05 + 0.02 * i); hooks.burst(0.3 + 0.1 * i); stage.addTrauma(0.2 + 0.06 * i);
      for (let k = 0; k < 14 + 6 * i; k++) { const a = R() * 6.283, r = rnd(1.5, 6.5); fx.rock(Math.cos(a) * r, 0.1, Math.sin(a) * r, -Math.cos(a) * rnd(0.3, 1.2), rnd(2.5, 5.5) + i, -Math.sin(a) * rnd(0.3, 1.2), rnd(0.05, 0.14), 0.7, rnd(1.2, 2.2)); } },
    /** called every frame of Attack5; t = clip time, ev = its events */
    update(dt, t, ev, live) {
      const e = B.fx_sun.matrixWorld.elements, S = Math.hypot(e[0], e[1], e[2]), p = st.pos.setFromMatrixPosition(B.fx_sun.matrixWorld);
      const alive = S > 0.03 && t < ev.impact + 0.03, charging = t >= ev.pulses[0] && t < ev.throw, flying = t >= ev.throw && t < ev.impact;
      st.S = alive ? S : 0; st.on = alive;
      const charge = sstep(ev.pulses[0], ev.peak, t), temp = Math.min(1, 0.12 + 0.3 * st.pulses + 0.2 * sstep(ev.peak, ev.throw, t));
      st.pulse *= Math.exp(-dt * 5); U.uPulse.value = st.pulse + 0.6 * sstep(ev.peak + 0.15, ev.peak + 0.3, t) * (1 - sstep(ev.peak + 0.3, ev.peak + 0.55, t));     // anticipation flash before the throw
      U.uTemp.value += (temp - U.uTemp.value) * Math.min(1, dt * 4);
      body.visible = corona.visible = proms.visible = alive; rings.forEach((r) => { r.m.visible = alive && t > ev.pulses[0] + 0.25; });
      if (alive) { const rs = SUN_R * S; body.position.copy(p); body.scale.setScalar(rs); body.rotation.y = FXU.uTime.value * 0.07;
        corona.position.copy(p); corona.scale.setScalar(2 * CORONA_R * S * (1 + 0.025 * Math.sin(FXU.uTime.value * 19) + 0.12 * st.pulse));
        proms.position.copy(p); proms.scale.setScalar(rs); proms.rotation.set(FXU.uTime.value * 0.11, FXU.uTime.value * 0.17, 0);
        rings.forEach((r, i) => { r.ang += dt * r.rate * (1 + 1.5 * st.pulses + 4 * st.pulse + 2.5 * sstep(ev.peak, ev.throw, t)); r.m.position.copy(p); r.m.scale.setScalar(rs * r.rad);
          _v.copy(r.tilt); r.m.quaternion.setFromAxisAngle(_v, r.ang * 0.6 + i * 2.1).multiply(_q.setFromAxisAngle(_v.set(0, 0, 1), r.ang)); r.m.material.uniforms.uI.value = 0.55 + 0.5 * U.uTemp.value + st.pulse; }); }
      // inflow: on with the first pulse, off just before the throw (the stream is cut, the star holds its breath)
      const flow = charging ? sstep(ev.pulses[0], ev.pulses[0] + 0.5, t) * (0.35 + 0.65 * charge) * (1 - sstep(ev.peak + 0.12, ev.peak + 0.4, t)) : 0;
      U.uGain.value = flow; U.uC.value.copy(p); U.uSunR.value = SUN_R * Math.max(S, 0.2); inflow.visible = flow > 0.01;
      U.uReveal.value = charging ? charge * (1 - sstep(ev.peak + 0.15, ev.peak + 0.45, t)) : 0; ribbons.visible = U.uReveal.value > 0.01; ribbons.position.copy(p); ribbons.rotation.y = -FXU.uTime.value * 0.35;
      // ground
      st.spin += dt * (0.25 + 0.5 * st.pulses + 2 * st.pulse);
      const gI = sstep(0.15, ev.pulses[0] + 0.3, t) * (0.5 + 0.5 * charge + 0.6 * st.pulse) * (1 - sstep(ev.throw, ev.throw + 0.35, t));
      st.cracks = Math.max(st.cracks * (t > ev.impact ? Math.exp(-dt * 1.2) : 1), charging ? 0.12 + 0.88 * charge : 0);
      U.uI.value = gI; U.uSpread.value = st.cracks; U.uSpin.value = st.spin; ground.visible = gI > 0.01 || st.cracks > 0.02;
      // the star is the key light: floor, lich and stand-in are lit by it; the room goes dark around it
      const moodT = alive ? Math.min(1, S * 1.05) : 0; st.mood += (moodT - st.mood) * Math.min(1, dt * (alive ? 3 : 1.5)); stage.mood(st.mood);
      if (alive) { lights.hold(1, p, 0xffb070, 210 * S * S * (0.6 + 0.6 * U.uTemp.value), 46); lights.hold(2, _v.set(p.x, 1.0, p.z + 1.5), 0xff6a30, 30 * S, 14);
        _v.copy(p).project(stage.camera); FU.uRay.value.set(_v.x * 0.5 + 0.5, _v.y * 0.5 + 0.5, 1.5 * S * (0.6 + 0.5 * U.uTemp.value)); } else FU.uRay.value.z *= Math.exp(-dt * 8);
      if (live && charging) {
        every('haze', 9, dt, () => fx.haze(_v.copy(p).add(new THREE.Vector3(rnd(-1, 1), rnd(-1, 1), rnd(-1, 1)).multiplyScalar(SUN_R * S * 1.6)), rnd(3, 6) * (0.4 + S), 1.0, 1.1 * S, 0.5));
        // dust and grit lifting off the circle toward the star
        every('dust', 16 * charge, dt, () => { const a = R() * 6.283, r = rnd(1.5, 7.5); fx.fire.emit(Math.cos(a) * r, 0.1, Math.sin(a) * r, -Math.cos(a) * rnd(0.3, 1.1), rnd(1.2, 2.6), -Math.sin(a) * rnd(0.3, 1.1), rnd(1.2, 2.2), 0.35, 1.1, 0.4, -0.7, 0.2, 0, rnd(-0.4, 0.4), 1, 0.8, 0.7, 0.55); });
        every('grit', 26 * charge, dt, () => { const a = R() * 6.283, r = rnd(1, 7); fx.rock(Math.cos(a) * r, 0.05, Math.sin(a) * r, -Math.cos(a) * rnd(0.2, 0.9), rnd(2, 5.5) * (0.5 + charge), -Math.sin(a) * rnd(0.2, 0.9), rnd(0.03, 0.09), 0.55, rnd(0.9, 1.6)); });
        every('rim', 60 * charge, dt, () => { const a = R() * 6.283; fx.embers.emit(Math.cos(a) * 6.5, 0.08, Math.sin(a) * 6.5, 0, rnd(1.5, 4), 0, rnd(0.8, 1.8), 0.05, 0.015, 0.2, 0, 1.05); });
        stage.addTrauma(dt * 0.25 * charge);
      }
      return alive;
    },
  };
  return api;
}
