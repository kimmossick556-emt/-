// Stage: renderer, forge-chamber set, lights, and the frame pipeline
//   opaque pass (MSAA, depth texture) -> FX pass (no depth buffer; FX test/fade against scene depth themselves)
//   -> distortion vectors (half res) -> HDR bloom -> final (refraction, god rays, ACES, grade, vignette, grain)
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { FullScreenQuad } from 'three/addons/postprocessing/Pass.js';
import { NOISE } from './glsl.js';

export const FX_LAYER = 1, DIST_LAYER = 2;
export const TARGET = new THREE.Vector3(0, 0, 7);           // where the player stand-in waits

export const VIEWS = {
  front: [[0, 2.1, 8.4], [0, 1.85, 0]], side: [[8.4, 2.1, 0.01], [0, 1.85, 0]], back: [[0, 2.1, -8.4], [0, 1.85, 0]],
  quarter: [[5.6, 2.8, 6], [0, 1.85, 0]], battle: [[-13.6, 4.8, 10.4], [0, 1.8, 3.5]],
  melee: [[-8.6, 3.2, 7.4], [0, 1.7, 1.6]], ultimate: [[-20.5, 4.6, 20.5], [0, 5.6, 2.6]], slam: [[-12.2, 3.4, 11.6], [0, 1.4, 3.8]],
};

const sn = (t, s) => Math.sin(t * 1.0 + s * 12.9898) * 0.5 + Math.sin(t * 2.31 + s * 78.233) * 0.3 + Math.sin(t * 4.07 + s * 37.719) * 0.2;

export function createStage(canvas, stageEl) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance', alpha: false, stencil: false, depth: false });
  renderer.toneMapping = THREE.NoToneMapping;                 // tone mapping happens in the final pass
  renderer.outputColorSpace = THREE.LinearSRGBColorSpace;
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap; renderer.shadowMap.autoUpdate = false;
  const BG = new THREE.Color(0x0d0607);
  const scene = new THREE.Scene();
  scene.background = BG; scene.fog = new THREE.Fog(BG, 20, 46);
  scene.environment = new THREE.PMREMGenerator(renderer).fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environmentIntensity = 0.22;

  const camera = new THREE.PerspectiveCamera(34, 1, 0.1, 90);
  camera.position.fromArray(VIEWS.battle[0]);
  const controls = new OrbitControls(camera, canvas);
  controls.target.fromArray(VIEWS.battle[1]);
  controls.enableDamping = true; controls.minDistance = 2.2; controls.maxDistance = 30; controls.maxPolarAngle = Math.PI * 0.93; controls.autoRotateSpeed = 0.9;

  // ---- lights: dim warm bounce, one shadowed key, ember rims, plus a fixed pool of point lights for FX
  const hemi = new THREE.HemisphereLight(0xffd0b0, 0x2a0d0a, 0.85); scene.add(hemi);
  const key = new THREE.DirectionalLight(0xffe2c8, 1.25);
  key.position.set(-6, 11, 9); key.target.position.set(0, 0.5, 3); scene.add(key, key.target);
  key.castShadow = true; key.shadow.mapSize.set(2048, 2048); key.shadow.bias = -0.0006; key.shadow.normalBias = 0.03; key.shadow.radius = 5;
  Object.assign(key.shadow.camera, { left: -7.5, right: 7.5, top: 8.5, bottom: -6.5, near: 1, far: 34 });
  const rim = new THREE.DirectionalLight(0xff5a2a, 1.7); rim.position.set(2.5, 3, -5); scene.add(rim);
  const rim2 = new THREE.DirectionalLight(0xff9a60, 0.8); rim2.position.set(-4, 1.5, -3); scene.add(rim2);
  const under = new THREE.PointLight(0xff3a12, 4.2, 5.5, 1.6); under.position.set(0, 0.3, 0); scene.add(under);
  // pool: slots 0..3 are "held" (core / props), 4..7 are one-shot flashes
  const pool = Array.from({ length: 8 }, () => { const l = new THREE.PointLight(0xff7a3a, 0, 9, 1.7); scene.add(l); return { l, life: 0, max: 1, peak: 0, held: false }; });
  let flashHead = 4;
  const lights = {
    under,
    hold(slot, pos, color, intensity, dist = 8) { const e = pool[slot]; e.l.position.copy(pos); e.l.color.setHex ? (typeof color === 'number' ? e.l.color.setHex(color) : e.l.color.copy(color)) : 0; e.l.intensity = intensity; e.l.distance = dist; e.held = true; },
    flash(pos, intensity = 30, life = 0.45, color = 0xff7a3a, dist = 9) { const e = pool[flashHead]; flashHead = 4 + ((flashHead - 3) % 4); e.l.position.copy(pos); e.l.color.setHex(color); e.l.distance = dist; e.life = e.max = life; e.peak = intensity; },
    update(dt) { for (let i = 0; i < pool.length; i++) { const e = pool[i]; if (i < 4) { if (!e.held) e.l.intensity = 0; e.held = false; continue; }
      if (e.life > 0) { e.life -= dt; const k = Math.max(e.life, 0) / e.max; e.l.intensity = e.peak * k * k; } else e.l.intensity = 0; } },
    clear() { pool.forEach((e) => { e.life = 0; e.l.intensity = 0; }); },
  };

  // ---- floor: scorched basalt slab with breathing lava veins, fading into the dark
  const U = { time: { value: 0 }, heat: { value: 0 } };
  const floorMat = new THREE.MeshStandardMaterial({ color: 0x1a0f0e, roughness: 0.72, metalness: 0.0, envMapIntensity: 0.5 });
  floorMat.onBeforeCompile = (sh) => {
    sh.uniforms.uTime = U.time; sh.uniforms.uHeat = U.heat;
    sh.vertexShader = 'varying vec3 vWP;\n' + sh.vertexShader.replace('#include <project_vertex>', '#include <project_vertex>\n vWP = (modelMatrix * vec4(transformed, 1.0)).xyz;');
    sh.fragmentShader = 'uniform float uTime, uHeat; varying vec3 vWP;\n' + NOISE + sh.fragmentShader
      .replace('#include <color_fragment>', `#include <color_fragment>
        vec2 fp = vWP.xz; float slab = crack(fp * 0.62 + 3.1); float fine = crack(fp * 1.7 - 7.3);
        float grime = fbm(fp * 0.9) * 0.7 + fbm(fp * 4.3) * 0.3;
        float seam = 1.0 - smoothstep(0.0, 0.05, slab); float hair = 1.0 - smoothstep(0.0, 0.035, fine);
        diffuseColor.rgb *= (0.55 + 0.75 * grime) * (1.0 - 0.75 * seam) * (1.0 - 0.3 * hair);
        float fr = length(fp); float ringGlow = exp(-pow((fr - 3.1) / 2.4, 2.0));`)
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\n roughnessFactor = clamp(0.5 + 0.45 * grime - 0.2 * seam, 0.25, 1.0);')
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
        float breathe = 0.55 + 0.45 * sin(uTime * 0.9 + fbm(fp * 0.35) * 9.0);
        float vein = seam * smoothstep(0.5, 0.8, fbm(fp * 0.23 + 11.0));
        float near = exp(-fr * fr / 30.0);
        totalEmissiveRadiance += vec3(0.55, 0.07, 0.012) * vein * (0.12 + 0.6 * near) * breathe * (1.0 + 4.0 * uHeat);
        totalEmissiveRadiance += vec3(0.5, 0.05, 0.015) * near * (0.10 + 0.25 * uHeat) * (0.6 + 0.4 * grime);`);
  };
  const floor = new THREE.Mesh(new THREE.CircleGeometry(46, 72), floorMat);
  floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; scene.add(floor);

  // ---- render targets
  const size = new THREE.Vector2(2, 2);
  const depthTex = new THREE.DepthTexture(2, 2); depthTex.type = THREE.UnsignedIntType;
  const rtScene = new THREE.WebGLRenderTarget(2, 2, { type: THREE.HalfFloatType, samples: 4, depthTexture: depthTex });
  const rtFx = new THREE.WebGLRenderTarget(2, 2, { type: THREE.HalfFloatType, depthBuffer: false });
  const rtDist = new THREE.WebGLRenderTarget(2, 2, { type: THREE.HalfFloatType, depthBuffer: false });
  const bloom = new UnrealBloomPass(new THREE.Vector2(2, 2), 0.4, 0.45, 1.0);
  // uniforms every FX material shares
  const FXU = { uTime: U.time, uDepth: { value: depthTex }, uRes: { value: size }, uNearFar: { value: new THREE.Vector2(camera.near, camera.far) }, uDistRes: { value: new THREE.Vector2(1, 1) } };

  // afterimage: on a burst bright pixels persist for a few frames (max of this frame and the faded previous one)
  const rtAcc = [0, 1].map(() => new THREE.WebGLRenderTarget(2, 2, { type: THREE.HalfFloatType, depthBuffer: false }));
  const accQ = new FullScreenQuad(new THREE.ShaderMaterial({ uniforms: { tCur: { value: null }, tPrev: { value: null }, uK: { value: 0 } }, depthTest: false, depthWrite: false,
    vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }',
    fragmentShader: 'uniform sampler2D tCur, tPrev; uniform float uK; varying vec2 vUv; void main(){ vec3 c = texture2D(tCur, vUv).rgb, p = texture2D(tPrev, vUv).rgb * uK; p *= smoothstep(0.12, 0.6, max(p.r, max(p.g, p.b))); gl_FragColor = vec4(max(c, p), 1.0); }' }));
  let accI = 0, accLive = false;
  const act = { smear: 0, zoom: 0, blur: 0, whip: 0, whipV: 0, on: true, fov: 34 };
  const blit = new FullScreenQuad(new THREE.ShaderMaterial({ uniforms: { tMap: { value: null } }, depthTest: false, depthWrite: false,
    vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }',
    fragmentShader: 'uniform sampler2D tMap; varying vec2 vUv; void main(){ gl_FragColor = texture2D(tMap, vUv); }' }));
  const FU = { tColor: { value: null }, tDist: { value: null }, uTime: U.time, uCA: { value: 0.012 }, uExposure: { value: 1.0 }, uFlash: { value: 0 },
    uRay: { value: new THREE.Vector3(0.5, 0.5, 0) }, uAspect: { value: 1 }, uSat: { value: 1.06 }, uBlur: { value: 0 }, uVig: { value: 0 } };
  const final = new FullScreenQuad(new THREE.ShaderMaterial({ uniforms: FU, depthTest: false, depthWrite: false,
    vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }',
    fragmentShader: /* glsl */`
      uniform sampler2D tColor, tDist; uniform float uTime, uCA, uExposure, uFlash, uAspect, uSat, uBlur, uVig; uniform vec3 uRay; varying vec2 vUv;
      float hash(vec2 p){ vec3 p3 = fract(vec3(p.xyx) * 0.1031); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.x + p3.y) * p3.z); }
      vec3 aces(vec3 x){ return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0); }
      void main(){
        vec2 d = texture2D(tDist, vUv).rg;                         // refraction from heat and shock fronts
        vec2 uv = vUv + d;
        vec2 c = uv - 0.5; float r2 = dot(c, c);
        float ca = uCA * (1.0 + 14.0 * length(d)) ;
        vec3 col = vec3(texture2D(tColor, uv + c * r2 * ca).r, texture2D(tColor, uv).g, texture2D(tColor, uv - c * r2 * ca).b);
        if (uBlur > 0.002) { vec3 acc = col; for (int i = 1; i < 7; i++) acc += texture2D(tColor, mix(uv, vec2(0.5), uBlur * 0.03 * float(i))).rgb; col = acc / 7.0; }   // snap-zoom streaks on a burst
        if (uRay.z > 0.002) {                                       // light shafts from the sun
          vec2 dir = uRay.xy - uv; vec3 acc = vec3(0.0); float w = 1.0, j = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))));
          for (int i = 0; i < 16; i++) { vec2 p = uv + dir * ((float(i) + j) / 16.0) * 0.9; acc += min(max(texture2D(tColor, p).rgb - 1.6, 0.0), 6.0) * w; w *= 0.92; }
          col += acc * (0.007 * uRay.z);
        }
        col *= uExposure * (1.0 + 7.0 * uFlash); col += vec3(1.0, 0.72, 0.48) * uFlash * uFlash * 0.22;      // a flash over-exposes, it does not fog
        col = aces(col * 0.92);
        float l = dot(col, vec3(0.2126, 0.7152, 0.0722)); col = mix(vec3(l), col, uSat);
        col = mix(col, col * vec3(1.04, 0.98, 0.94), 0.5);        // warm print
        vec2 v = (vUv - 0.5) * vec2(mix(1.0, uAspect, 0.35), 1.0); col *= 1.0 - smoothstep(0.32 - 0.14 * uVig, 1.05 - 0.2 * uVig, dot(v, v) * 1.9) * (0.62 + 0.26 * uVig);
        col = pow(col, vec3(1.0 / 2.2));
        col += (hash(gl_FragCoord.xy + fract(uTime) * 91.7) - 0.5) * 0.018;
        gl_FragColor = vec4(col, 1.0);
      }` }));

  let quality = Math.min(window.devicePixelRatio || 1, 2);
  function resize() {
    const w = Math.max(2, stageEl.clientWidth), h = Math.max(2, stageEl.clientHeight);
    renderer.setPixelRatio(quality); renderer.setSize(w, h, false);
    renderer.getDrawingBufferSize(size);
    rtScene.setSize(size.x, size.y); rtFx.setSize(size.x, size.y); rtAcc[0].setSize(size.x, size.y); rtAcc[1].setSize(size.x, size.y);
    const dw = Math.max(2, size.x >> 1), dh = Math.max(2, size.y >> 1); rtDist.setSize(dw, dh); FXU.uDistRes.value.set(dw, dh);
    bloom.setSize(size.x, size.y);
    camera.aspect = w / h; act.fov = w / h < 0.9 ? 46 : 34; camera.fov = act.fov; camera.updateProjectionMatrix(); FU.uAspect.value = w / h;
  }
  new ResizeObserver(resize).observe(stageEl); window.addEventListener('resize', resize); resize();

  // ---- camera: trauma shake, and eased moves between framings
  const shake = { trauma: 0 };
  let tween = null;
  const _p = new THREE.Vector3(), _q = new THREE.Quaternion(), _v = new THREE.Vector3();
  const stage = {
    renderer, scene, camera, controls, lights, U, FXU, FU, bloom, floor, shake, size,
    addTrauma(x) { shake.trauma = Math.min(1, shake.trauma + x); },
    /** a burst frame: afterimage, snap-zoom and a camera whip that settles (the action camera of the battle view) */
    burst(k = 1) { act.smear = Math.max(act.smear, 0.9 * Math.min(1, k)); if (act.on) { act.zoom = Math.min(1.4, act.zoom + k); act.blur = Math.max(act.blur, k); act.whipV += 11 * k * (act.whipV >= 0 ? 1 : -1); } },
    setAction(v) { act.on = !!v; },
    /** 0..1: a single huge light source takes over — ambient and key dim, the vignette closes in */
    mood(k) { hemi.intensity = 0.85 * (1 - 0.62 * k); key.intensity = 1.25 * (1 - 0.6 * k); rim.intensity = 1.7 * (1 - 0.5 * k); FU.uVig.value = k; },
    flash(x) { FU.uFlash.value = Math.max(FU.uFlash.value, x); },
    setView(name, dur = 0) {
      const v = VIEWS[name]; if (!v) return;
      if (dur <= 0) { camera.position.fromArray(v[0]); controls.target.fromArray(v[1]); tween = null; }
      else tween = { p0: camera.position.clone(), t0: controls.target.clone(), p1: new THREE.Vector3().fromArray(v[0]), t1: new THREE.Vector3().fromArray(v[1]), t: 0, dur };
    },
    cancelTween() { tween = null; },
    setQuality(q) { quality = q; resize(); }, getQuality: () => quality,
    update(dt, rdt) {
      U.time.value += dt;
      if (tween) { tween.t += rdt; const k = Math.min(1, tween.t / tween.dur), e = k * k * k * (k * (k * 6 - 15) + 10);
        camera.position.lerpVectors(tween.p0, tween.p1, e); controls.target.lerpVectors(tween.t0, tween.t1, e); if (k >= 1) tween = null; }
      shake.trauma = Math.max(0, shake.trauma - rdt * 1.5);
      act.smear *= Math.exp(-rdt * 9); act.blur *= Math.exp(-rdt * 12); act.zoom *= Math.exp(-rdt * 4.2);
      act.whipV += (-150 * act.whip - 13 * act.whipV) * rdt; act.whip += act.whipV * rdt;                     // under-damped spring: whip, overshoot, settle
      FU.uBlur.value = act.blur; const fov = act.fov * (1 - 0.13 * act.zoom); if (Math.abs(fov - camera.fov) > 0.01) { camera.fov = fov; camera.updateProjectionMatrix(); }
      FU.uFlash.value *= Math.exp(-rdt * 14); if (FU.uFlash.value < 0.002) FU.uFlash.value = 0;
      lights.update(dt);
    },
    render(dt) {
      controls.update();
      _p.copy(camera.position); _q.copy(camera.quaternion);
      const k = shake.trauma * shake.trauma, t = U.time.value * 34;
      if (k > 1e-4) { camera.position.add(_v.set(sn(t, 1), sn(t, 2), sn(t, 3)).multiplyScalar(0.34 * k)); camera.rotateZ(sn(t, 4) * 0.035 * k); camera.rotateX(sn(t, 5) * 0.02 * k); }
      if (Math.abs(act.whip) > 1e-4) { camera.rotateY(act.whip * 0.05); camera.rotateZ(act.whip * 0.012); }
      camera.updateMatrixWorld();
      renderer.shadowMap.needsUpdate = true;
      camera.layers.set(0); renderer.setRenderTarget(rtScene); renderer.render(scene, camera);
      blit.material.uniforms.tMap.value = rtScene.texture; renderer.setRenderTarget(rtFx); blit.render(renderer);
      const bg = scene.background, fog = scene.fog; scene.background = null; scene.fog = null; renderer.autoClear = false;
      camera.layers.set(FX_LAYER); renderer.render(scene, camera);
      renderer.setRenderTarget(rtDist); renderer.setClearColor(0x000000, 0); renderer.clear(true, false, false);
      camera.layers.set(DIST_LAYER); renderer.render(scene, camera);
      scene.background = bg; scene.fog = fog; renderer.autoClear = true; camera.layers.set(0);
      bloom.render(renderer, null, rtFx, dt, false);
      if (act.smear > 0.02) { accQ.material.uniforms.tCur.value = rtFx.texture; accQ.material.uniforms.tPrev.value = rtAcc[1 - accI].texture; accQ.material.uniforms.uK.value = accLive ? act.smear : 0;
        renderer.setRenderTarget(rtAcc[accI]); accQ.render(renderer); FU.tColor.value = rtAcc[accI].texture; accI = 1 - accI; accLive = true; }
      else { FU.tColor.value = rtFx.texture; accLive = false; }
      FU.tDist.value = rtDist.texture;
      renderer.setRenderTarget(null); final.render(renderer);
      camera.position.copy(_p); camera.quaternion.copy(_q);
    },
  };
  return stage;
}
