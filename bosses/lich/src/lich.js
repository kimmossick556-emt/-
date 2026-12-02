// The lich: GLB decode, material treatment per part, skeleton overlay, clip playback.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { NOISE, DEPTH } from './glsl.js';
import { FX_LAYER } from './stage.js';

function b64ToBuffer(text) {
  const bin = atob(text.replace(/\s+/g, '')); const out = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
  return out.buffer;
}

export async function loadLich(stage, glbText) {
  const { scene, U, FXU } = stage;
  const LU = { power: { value: 0 }, slash: { value: 0 }, glow: { value: 1 } };   // charge level, slash reveal head, glow gain
  const loader = new GLTFLoader(); loader.setMeshoptDecoder(MeshoptDecoder);
  const gltf = await new Promise((res, rej) => loader.parse(b64ToBuffer(glbText), '', res, rej));
  const root = gltf.scene;

  // lava-crack flicker + charge boost on any standard material's emissive
  const ember = (mat, gain, key, extra = '') => {
    mat.onBeforeCompile = (sh) => {
      sh.uniforms.uTime = U.time; sh.uniforms.uGain = { value: gain }; sh.uniforms.uPower = LU.power;
      sh.vertexShader = 'varying vec3 vGP;\n' + sh.vertexShader.replace('#include <skinning_vertex>', '#include <skinning_vertex>\n vGP = position;');
      sh.fragmentShader = 'uniform float uTime, uGain, uPower; varying vec3 vGP;\n' + sh.fragmentShader.replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
        float fl = 0.78 + 0.22 * sin(uTime * 5.3 + vGP.y * 8.0 + vGP.x * 5.0) * sin(uTime * 2.1 - vGP.z * 6.0 + vGP.y * 3.0);
        totalEmissiveRadiance *= uGain * fl * (1.0 + 0.9 * uPower);
        ${extra}`);
    };
    mat.customProgramCacheKey = () => 'ember-' + key;
    return mat;
  };

  // glow cards that ride the fx_* joints: v < 0.25 = streak ribbons, v > 0.745 = slash sheets (u runs along the sweep)
  const glowMat = new THREE.ShaderMaterial({
    uniforms: { ...FXU, uSlash: LU.slash, uGlow: LU.glow },
    vertexShader: /* glsl */`#include <common>
      #include <skinning_pars_vertex>
      varying vec2 vUv; varying float vVZ;
      void main(){ vUv = uv;
        #include <skinbase_vertex>
        #include <begin_vertex>
        #include <skinning_vertex>
        vec4 mv = modelViewMatrix * vec4(transformed, 1.0); vVZ = -mv.z; gl_Position = projectionMatrix * mv; }`,
    fragmentShader: /* glsl */`uniform float uTime, uSlash, uGlow; varying vec2 vUv; varying float vVZ;
      ${NOISE}
      ${DEPTH}
      void main(){ float vg = vUv.y, t = vUv.x, heat;
        if (vg < 0.25) {
          float q = vg / 0.25; float n = fbm(vec2(t * 9.0 - uTime * 3.4, q * 3.0 + uTime));
          float line = exp(-pow((q - 0.5) / (0.10 + 0.10 * n), 2.0));
          heat = pow(1.0 - t, 0.9) * line * (0.55 + 0.9 * n) * 1.15;
        } else if (vg < 0.745) { discard; }
        else {
          float q = clamp((1.0 - vg - 0.005) / 0.24, 0.0, 1.0);
          float seg = smoothstep(uSlash - 0.95, uSlash - 0.12, t) * (1.0 - smoothstep(uSlash - 0.03, uSlash + 0.03, t));
          float n = fbm(vec2(t * 11.0 - uTime * 2.5, q * 3.0 + uTime * 1.5)), n2 = fbm(vec2(t * 26.0 + uTime * 4.0, q * 7.0));
          float edge = exp(-pow((q - 0.08) / (0.05 + 0.09 * n), 2.0));
          heat = (edge * 1.5 + (1.0 - q) * n * 0.85) * seg * (0.7 + 0.6 * n2) - q * 0.22;
        }
        heat *= uGlow; if (heat < 0.03) discard;
        float a = smoothstep(0.03, 0.28, heat) * softFade(vVZ, 0.35);
        gl_FragColor = vec4(fireRamp(min(heat * 1.05, 1.3)) * a, 1.0); }`,
    transparent: true, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
  });

  const meshes = {}, bones = [], B = {};
  let verts = 0, tris = 0, parts = 0;
  root.traverse((o) => {
    if (o.isBone) { bones.push(o); B[o.name] = o; }
    if (!o.isMesh) return;
    meshes[o.name] = o; o.frustumCulled = false; parts++;
    verts += o.geometry.attributes.position.count; tris += (o.geometry.index ? o.geometry.index.count : o.geometry.attributes.position.count) / 3;
    let m = o.material;
    if (/FX_Glow/.test(o.name)) { o.material = glowMat; o.layers.set(FX_LAYER); o.renderOrder = 5; return; }
    o.castShadow = !/FX_|Core/.test(o.name);
    if (/Core/.test(o.name)) { m.emissiveIntensity = 5; }
    else if (/FX_Metal/.test(o.name)) { m = o.material = m.clone(); m.side = THREE.DoubleSide; m.envMapIntensity = 0.9; m.emissiveIntensity = 0.5; ember(m, 1.0, 'metal'); o.castShadow = true; }
    else if (/Kit/.test(o.name)) { m.side = THREE.DoubleSide; m.envMapIntensity = 0.65; ember(m, 1.25, 'kit'); }
    else if (/cloak|FX_Cloth/.test(o.name)) { m.side = THREE.DoubleSide; m.envMapIntensity = 0.2; ember(m, 1.35, 'cloak',
        'totalEmissiveRadiance += vec3(1.0, 0.16, 0.04) * pow(1.0 - abs(dot(normal, normalize(vViewPosition))), 2.5) * (0.25 + 0.9 * uPower);'); }
    else if (/FX_Spikes/.test(o.name)) { m = o.material = new THREE.MeshStandardMaterial({ color: 0x0c0507, roughness: 0.18, metalness: 0.35, envMapIntensity: 1.6, side: THREE.DoubleSide });
        m.onBeforeCompile = (sh) => { sh.uniforms.uTime = U.time;
          sh.vertexShader = 'varying vec3 vGP;\n' + sh.vertexShader.replace('#include <skinning_vertex>', '#include <skinning_vertex>\n vGP = transformed;');
          sh.fragmentShader = 'uniform float uTime; varying vec3 vGP;\n' + NOISE + sh.fragmentShader.replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
            float fr = 1.0 - abs(dot(normal, normalize(vViewPosition)));
            float base = exp(-max(vGP.y, 0.0) * 1.6); float vein = smoothstep(0.55, 0.9, fbm(vGP.xy * 5.0 + vGP.z * 3.0 + uTime * 0.25));
            totalEmissiveRadiance += fireRamp(0.2 + 0.62 * base) * (0.12 + 0.55 * base) + vec3(1.0, 0.12, 0.03) * (pow(fr, 2.5) * 0.9 + vein * 0.7 * (0.3 + base));`); };
        m.customProgramCacheKey = () => 'spike'; o.castShadow = true; }
    else if (/FX_Rock/.test(o.name)) { m.envMapIntensity = 0.6; m.color.setScalar(0.4);
        m.onBeforeCompile = (sh) => { sh.uniforms.uTime = U.time;
          sh.fragmentShader = 'uniform float uTime;\n' + sh.fragmentShader.replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
            totalEmissiveRadiance *= 1.6 + 0.5 * sin(uTime * 9.0);
            totalEmissiveRadiance += vec3(1.0, 0.14, 0.03) * pow(1.0 - abs(dot(normal, normalize(vViewPosition))), 2.0) * 2.6;`); };
        m.customProgramCacheKey = () => 'rock'; }
    else { m.envMapIntensity = 0.9; ember(m, 1.2, 'armor'); }
  });
  scene.add(root); root.updateMatrixWorld(true);

  // skeleton overlay
  const pairs = bones.filter((b) => b.parent && b.parent.isBone && b.parent.name !== 'root').map((b) => [b.parent, b]);
  const lg = new THREE.BufferGeometry(); lg.setAttribute('position', new THREE.BufferAttribute(new Float32Array(pairs.length * 6), 3));
  const lines = new THREE.LineSegments(lg, new THREE.LineBasicMaterial({ color: new THREE.Color(1.3, 1.0, 0.55), depthTest: false, transparent: true, opacity: 0.85 }));
  const pg = new THREE.BufferGeometry(); pg.setAttribute('position', new THREE.BufferAttribute(new Float32Array(bones.length * 3), 3));
  const points = new THREE.Points(pg, new THREE.PointsMaterial({ color: new THREE.Color(1.6, 1.25, 0.7), size: 0.045, depthTest: false, transparent: true }));
  for (const o of [lines, points]) { o.renderOrder = 998; o.visible = false; o.frustumCulled = false; scene.add(o); }
  const _v = new THREE.Vector3();
  function updateSkeleton() {
    if (!lines.visible) return;
    const lp = lg.attributes.position, pp = pg.attributes.position;
    pairs.forEach(([a, b], i) => { _v.setFromMatrixPosition(a.matrixWorld); lp.setXYZ(i * 2, _v.x, _v.y, _v.z); _v.setFromMatrixPosition(b.matrixWorld); lp.setXYZ(i * 2 + 1, _v.x, _v.y, _v.z); });
    bones.forEach((b, i) => { _v.setFromMatrixPosition(b.matrixWorld); pp.setXYZ(i, _v.x, _v.y, _v.z); });
    lp.needsUpdate = true; pp.needsUpdate = true;
  }

  // clips
  const mixer = new THREE.AnimationMixer(root);
  const actions = {}; gltf.animations.forEach((c) => { actions[c.name] = mixer.clipAction(c); });
  let current = 'Idle';
  if (actions.Idle) actions.Idle.setLoop(THREE.LoopRepeat, Infinity).play();
  function play(name, fade = 0.28) {
    const next = actions[name]; if (!next) return false;
    const prev = actions[current];
    next.reset();
    if (name === 'Idle') next.setLoop(THREE.LoopRepeat, Infinity); else { next.setLoop(THREE.LoopOnce, 1); next.clampWhenFinished = true; }
    next.enabled = true; next.setEffectiveWeight(1); next.play();
    if (prev && prev !== next) next.crossFadeFrom(prev, fade, false);
    current = name; return true;
  }
  return {
    root, bones, B, meshes, mixer, actions, LU, play, updateSkeleton,
    get current() { return current; }, get action() { return actions[current]; },
    stats: { verts, tris: Math.round(tris), parts, bones: bones.length },
    showSkeleton(v) { lines.visible = points.visible = !!v; },
    pos(name, out) { return out.setFromMatrixPosition(B[name].matrixWorld); },
  };
}
