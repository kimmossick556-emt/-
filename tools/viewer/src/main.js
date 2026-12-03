// Single-file interactive viewer. Everything (three.js, this script, the GLB as base64)
// is inlined into one HTML by build.mjs; no network access is needed or attempted.
//
// The model is shown with the standard glTF PBR materials exactly as loaded.
// Debug overlays (wireframe, skeleton, glow) are separate passes on top.

import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { createRenderer, createStudio } from '../../lib/web/studio.js';
import { ContactShadow } from '../../lib/web/contact_shadow.js';
import {
  resolveView, findLods, showLod, collectMorphTargets, setMorph, posedWorldPositions, boxOfPoints,
  countGeometry, collectMaterials, describeModel, meshTriangles,
} from '../../lib/web/scene_utils.js';
import { EmissiveBloom, isEmissive } from './bloom.js';
import { UI, koName } from './i18n.js';

const $ = (id) => document.getElementById(id);
const FADE = 0.28; // seconds of cross-fade between clips
const VIEWS = [['hero34', UI.viewHero], ['front', UI.viewFront], ['left', UI.viewSide], ['back', UI.viewBack]];
const SPEEDS = [0.25, 0.5, 1];
const fmt = (n) => Number(n).toLocaleString('ko-KR');

const meta = JSON.parse($('model-meta').textContent || '{}');
const hash = new URLSearchParams(location.hash.replace(/^#/, ''));
const flag = (key, fallback) => (hash.has(key) ? !/^(0|false|off|no)$/i.test(hash.get(key)) : fallback);

const state = {
  frontAxis: meta.frontAxis || '+z',
  view: 'hero34',
  clip: null,
  paused: false,
  speed: 1,
  lod: null,
  autoRotate: flag('rotate', false),
  wireframe: flag('wire', false),
  skeleton: flag('skeleton', false),
  shadow: flag('shadow', true),
  bloom: flag('bloom', Boolean(meta.bloom)),
  userMoved: false,
};

let renderer, scene, camera, controls, studio, shadow, bloom, skeletonHelper, wireMaterial;
let root, mixer, clips = [], actions = new Map(), currentAction = null;
let morphs = new Map(), morphDefaults = new Map(), lods = { levels: [], nodes: new Map() };
const morphTarget = new Map(); // name -> wanted value (manual override)
const morphValue = new Map(); // name -> current (eased) value
const center = new THREE.Vector3();
let radius = 1;
let needsRender = true;
let poseDirty = true;
let fadeUntil = 0;
let tween = null;
let lastTime = 0;
let hasEmissive = false;

// ---------------------------------------------------------------------------
// loading
// ---------------------------------------------------------------------------

/** Decode base64 text into an ArrayBuffer in chunks (keeps peak memory low). */
function decodeBase64(text) {
  const src = text.trim();
  const len = src.length;
  const pad = src.endsWith('==') ? 2 : src.endsWith('=') ? 1 : 0;
  const out = new Uint8Array((len / 4) * 3 - pad);
  const CHUNK = 1 << 20; // multiple of 4
  let o = 0;
  for (let i = 0; i < len; i += CHUNK) {
    const bin = atob(src.slice(i, i + CHUNK));
    for (let k = 0; k < bin.length; k++) out[o++] = bin.charCodeAt(k);
  }
  return out.buffer;
}

function fail(message, detail) {
  const box = $('loading');
  box.classList.add('error');
  box.classList.remove('done');
  $('loading-text').textContent = detail ? `${message} (${detail})` : message;
  window.__error = `${message}${detail ? `: ${detail}` : ''}`;
}

async function boot() {
  $('hint').textContent = UI.hint;
  $('loading-text').textContent = UI.loading;
  const canvas = $('view');
  try {
    renderer = createRenderer(canvas, { antialias: true });
  } catch (err) {
    fail(UI.noWebgl);
    return;
  }
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  scene = new THREE.Scene();
  camera = new THREE.PerspectiveCamera(30, 1, 0.01, 100);
  studio = createStudio(renderer, scene);
  controls = new OrbitControls(camera, canvas);
  controls.enableDamping = true;
  controls.dampingFactor = 0.09;
  controls.rotateSpeed = 0.85;
  controls.zoomSpeed = 0.9;
  controls.autoRotateSpeed = 1.6;
  controls.addEventListener('start', () => {
    state.userMoved = true;
    tween = null;
    $('hint').classList.add('gone');
  });
  controls.addEventListener('change', () => { needsRender = true; });

  // let the loading indicator paint before the heavy decode starts
  await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
  let gltf;
  try {
    const buffer = decodeBase64($('model-data').textContent);
    $('model-data').textContent = '';
    gltf = await new GLTFLoader().parseAsync(buffer, '');
  } catch (err) {
    fail(UI.failed, err && err.message ? err.message : String(err));
    return;
  }
  setupModel(gltf);
  buildUi();
  applyHash();
  resize();
  new ResizeObserver(resize).observe($('stage'));
  window.addEventListener('orientationchange', () => setTimeout(resize, 250));
  canvas.addEventListener('webglcontextlost', (e) => { e.preventDefault(); fail(UI.noWebgl); });
  document.addEventListener('gesturestart', (e) => e.preventDefault());
  renderer.compile(scene, camera);
  lastTime = performance.now();
  requestAnimationFrame(frame);
  // two frames later the model is on screen
  requestAnimationFrame(() => requestAnimationFrame(() => {
    $('loading').classList.add('done');
    window.__ready = true;
    setTimeout(() => $('hint').classList.add('gone'), 6000);
  }));
}

function setupModel(gltf) {
  root = gltf.scene;
  clips = gltf.animations || [];
  scene.add(root);
  root.traverse((o) => {
    if (o.isSkinnedMesh) o.frustumCulled = false;
    if (o.isLight || o.isCamera) o.visible = false;
  });
  lods = findLods(root);
  if (lods.levels.length) { state.lod = lods.levels[0]; showLod(lods, state.lod); }
  morphs = collectMorphTargets(root);
  // morph targets named fx_* animate effects (driven by the clips); they are not expressions to pick by hand
  for (const name of [...morphs.keys()]) if (/^fx[_.-]/i.test(name)) morphs.delete(name);
  root.traverse((o) => { if (o.isMesh && o.morphTargetInfluences) morphDefaults.set(o, o.morphTargetInfluences.slice()); });
  mixer = new THREE.AnimationMixer(root);
  for (const clip of clips) actions.set(clip.name, mixer.clipAction(clip));

  // framing data from the rest pose (visible LOD only)
  const points = posedWorldPositions(root);
  const box = boxOfPoints(points);
  box.getCenter(center);
  radius = 1e-6;
  for (let i = 0; i < points.length; i += 3) {
    const d = Math.hypot(points[i] - center.x, points[i + 1] - center.y, points[i + 2] - center.z);
    if (d > radius) radius = d;
  }
  const size = box.getSize(new THREE.Vector3());
  camera.near = radius * 0.02;
  camera.far = radius * 60;
  controls.target.copy(center);
  controls.minDistance = radius * 0.5;
  controls.maxDistance = radius * 9;

  shadow = new ContactShadow(renderer, scene, { opacity: 0.5, darkness: 1.5, blur: 2.6 });
  shadow.setCasters(root);
  shadow.fit(new THREE.Vector3(center.x, Math.min(box.min.y, 0), center.z), Math.max(size.x, size.z) * 2.6, Math.max(size.y * 0.5, 1e-3));
  shadow.visible = state.shadow;

  skeletonHelper = new THREE.SkeletonHelper(root);
  skeletonHelper.visible = state.skeleton;
  scene.add(skeletonHelper);
  wireMaterial = new THREE.MeshBasicMaterial({ color: 0x0c1220, wireframe: true, transparent: true, opacity: 0.45, toneMapped: false, depthWrite: false });

  hasEmissive = collectMaterials(root).some(isEmissive);
  if (!meta.noBloom && hasEmissive && EmissiveBloom.supported(renderer)) bloom = new EmissiveBloom(renderer);
  else state.bloom = false;

  for (const m of collectMaterials(root)) for (const v of Object.values(m)) if (v && v.isTexture) renderer.initTexture(v);
  window.__viewer.info = describeModel(root, clips);
}

// ---------------------------------------------------------------------------
// camera
// ---------------------------------------------------------------------------

/** Distance at which the bounding sphere fits the current viewport. */
function fitDistance() {
  const v = THREE.MathUtils.degToRad(camera.fov) / 2;
  const h = Math.atan(Math.tan(v) * camera.aspect);
  return (radius / Math.sin(Math.min(v, h))) * 1.04;
}

function setView(name, animate = true) {
  const view = resolveView(name, state.frontAxis);
  if (!view) return;
  state.view = name;
  const to = new THREE.Spherical().setFromVector3(view.dir.clone().multiplyScalar(fitDistance()));
  if (!animate) {
    camera.position.copy(center).add(new THREE.Vector3().setFromSpherical(to));
    controls.target.copy(center);
    camera.lookAt(center);
    controls.update();
    tween = null;
  } else {
    const from = new THREE.Spherical().setFromVector3(camera.position.clone().sub(controls.target));
    let dTheta = to.theta - from.theta;
    dTheta = Math.atan2(Math.sin(dTheta), Math.cos(dTheta)); // shortest way round
    tween = { t0: performance.now(), ms: 520, from, to, dTheta, target0: controls.target.clone() };
  }
  for (const b of document.querySelectorAll('#view-chips .chip')) b.setAttribute('aria-pressed', String(b.dataset.key === name));
  needsRender = true;
}

function stepTween(now) {
  const k = Math.min(1, (now - tween.t0) / tween.ms);
  const e = k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2;
  const s = new THREE.Spherical(
    THREE.MathUtils.lerp(tween.from.radius, tween.to.radius, e),
    THREE.MathUtils.lerp(tween.from.phi, tween.to.phi, e),
    tween.from.theta + tween.dTheta * e,
  );
  controls.target.lerpVectors(tween.target0, center, e);
  camera.position.copy(controls.target).add(new THREE.Vector3().setFromSpherical(s));
  camera.lookAt(controls.target);
  if (k >= 1) tween = null;
}

function resize() {
  const stage = $('stage');
  const w = Math.max(1, stage.clientWidth);
  const h = Math.max(1, stage.clientHeight);
  renderer.setSize(w, h, false);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
  if (bloom) {
    const size = renderer.getDrawingBufferSize(new THREE.Vector2());
    bloom.setSize(size.x, size.y);
  }
  if (!state.userMoved && root) setView(state.view, false);
  needsRender = true;
}

// ---------------------------------------------------------------------------
// animation, expressions, LOD
// ---------------------------------------------------------------------------

function playClip(name, { fade = FADE } = {}) {
  const next = name ? actions.get(name) : null;
  if (name && !next) return false;
  if (state.paused) fade = 0; // a paused mixer cannot progress a cross-fade
  const prev = currentAction;
  if (prev !== next) {
    if (next) {
      next.reset();
      next.enabled = true;
      next.setEffectiveTimeScale(1);
      next.setEffectiveWeight(1);
      if (fade > 0) next.fadeIn(fade);
      next.play();
    }
    if (prev) {
      if (fade > 0) {
        prev.fadeOut(fade);
        setTimeout(() => { if (currentAction !== prev) prev.stop(); }, fade * 1000 + 60);
      } else prev.stop();
    }
    currentAction = next;
    state.clip = name || null;
    fadeUntil = performance.now() + fade * 1000 + 120;
  }
  for (const b of document.querySelectorAll('#anim-chips .chip')) b.setAttribute('aria-pressed', String((b.dataset.key || null) === state.clip));
  needsRender = true;
  poseDirty = true;
  return true;
}

function setPaused(paused) {
  state.paused = paused;
  const b = $('anim-pause');
  b.setAttribute('aria-pressed', String(paused));
  b.textContent = paused ? UI.play : UI.pause;
  needsRender = true;
}

function setSpeed(speed) {
  state.speed = speed;
  for (const b of document.querySelectorAll('#speed-chips .chip')) b.setAttribute('aria-pressed', String(Number(b.dataset.key) === speed));
}

/** Manual morph override (null clears it and hands the target back to the animation). */
function setMorphTarget(name, value) {
  if (!morphs.has(name)) return false;
  if (value === null) morphTarget.delete(name);
  else morphTarget.set(name, Math.min(1, Math.max(0, value)));
  syncMorphUi();
  needsRender = true;
  return true;
}

/** Expression preset: one target to 1, all others to 0 (null = back to default). */
function setExpression(name) {
  if (name === null) {
    for (const key of [...morphTarget.keys()]) morphTarget.set(key, 0);
    state.expressionClearing = true;
  } else {
    if (!morphs.has(name)) return false;
    state.expressionClearing = false;
    for (const key of morphs.keys()) morphTarget.set(key, key === name ? 1 : 0);
  }
  syncMorphUi();
  needsRender = true;
  return true;
}

function syncMorphUi() {
  let active = null;
  let count = 0;
  for (const [name, v] of morphTarget) if (v > 0.001) { count++; active = name; }
  for (const b of document.querySelectorAll('#expr-chips .chip')) {
    const key = b.dataset.key || null;
    b.setAttribute('aria-pressed', String(key === null ? count === 0 : (count === 1 && key === active && morphTarget.get(key) > 0.999)));
  }
  for (const row of document.querySelectorAll('#expr-sliders .slider')) {
    const v = morphTarget.get(row.dataset.key) ?? 0;
    row.querySelector('input').value = String(v);
    row.querySelector('output').textContent = v.toFixed(2);
  }
}

/** Ease manual morph values towards their targets; returns true while something moves. */
function stepMorphs(dt) {
  if (!morphTarget.size) { state.expressionClearing = false; return false; }
  let moving = false;
  const k = 1 - Math.exp(-dt * 14);
  for (const [name, want] of morphTarget) {
    let cur = morphValue.get(name) ?? 0;
    if (Math.abs(want - cur) > 0.002) { cur += (want - cur) * k; moving = true; } else cur = want;
    morphValue.set(name, cur);
    setMorph(morphs, name, cur);
  }
  if (!moving && state.expressionClearing) {
    // everything is back at zero: release the overrides so clips can drive morphs again
    morphTarget.clear();
    morphValue.clear();
    state.expressionClearing = false;
    for (const [mesh, values] of morphDefaults) for (let i = 0; i < values.length; i++) mesh.morphTargetInfluences[i] = values[i];
    moving = true;
  }
  return moving;
}

function setLod(level) {
  if (!lods.levels.includes(level)) return false;
  state.lod = level;
  showLod(lods, level);
  for (const b of document.querySelectorAll('#lod-chips .chip')) b.setAttribute('aria-pressed', String(Number(b.dataset.key) === level));
  updateStats();
  needsRender = true;
  poseDirty = true;
  return true;
}

function setOption(key, value) {
  if (!(key in state)) return false;
  if (key === 'bloom' && !bloom) value = false;
  state[key] = !!value;
  if (key === 'autoRotate') controls.autoRotate = state.autoRotate;
  if (key === 'skeleton') skeletonHelper.visible = state.skeleton;
  if (key === 'shadow') { shadow.visible = state.shadow; poseDirty = true; }
  const b = document.querySelector(`#toggles .switch[data-key="${key}"]`);
  if (b) b.setAttribute('aria-pressed', String(state[key]));
  needsRender = true;
  return true;
}

// ---------------------------------------------------------------------------
// UI
// ---------------------------------------------------------------------------

function chip(parent, key, text, sub, onClick) {
  const b = document.createElement('button');
  b.type = 'button';
  b.className = 'chip';
  if (key !== null) b.dataset.key = key;
  b.setAttribute('aria-pressed', 'false');
  b.append(text);
  if (sub) { const s = document.createElement('small'); s.textContent = sub; b.append(s); }
  b.addEventListener('click', onClick);
  parent.append(b);
  return b;
}

/** Korean label plus the original name as secondary text. */
function named(name) {
  const ko = koName(name);
  return ko ? [ko, name] : [name, ''];
}

function updateStats() {
  const g = countGeometry(root, { visibleOnly: true });
  const bones = window.__viewer.info ? window.__viewer.info.bones : 0;
  const parts = [`${UI.triangles} ${fmt(g.triangles)}`, `${UI.meshes} ${g.meshes}`];
  if (bones) parts.push(`${UI.bones} ${bones}`);
  if (clips.length) parts.push(`${UI.clips} ${clips.length}`);
  if (morphs.size) parts.push(`${UI.morphs} ${morphs.size}`);
  $('stats').textContent = parts.join(' · ');
}

function buildUi() {
  $('title').textContent = meta.title || document.title;
  for (const [key, text] of VIEWS) chip($('view-chips'), key, text, '', () => { state.userMoved = false; setView(key); });

  if (clips.length) {
    $('sec-anim').hidden = false;
    chip($('anim-chips'), null, UI.restPose, '', () => playClip(null));
    for (const clip of clips) { const [a, b] = named(clip.name); chip($('anim-chips'), clip.name, a, b, () => playClip(clip.name)); }
    for (const s of SPEEDS) { const b = chip($('speed-chips'), String(s), `${s}×`, '', () => setSpeed(s)); b.classList.add('small'); }
    $('anim-pause').addEventListener('click', () => setPaused(!state.paused));
    setSpeed(1);
  }

  if (morphs.size) {
    $('sec-expr').hidden = false;
    chip($('expr-chips'), null, UI.exprDefault, '', () => setExpression(null));
    for (const name of morphs.keys()) {
      const [a, b] = named(name);
      chip($('expr-chips'), name, a, b, () => setExpression(name));
      const row = document.createElement('label');
      row.className = 'slider';
      row.dataset.key = name;
      const span = document.createElement('span');
      span.append(a);
      if (b) { const s = document.createElement('small'); s.textContent = b; span.append(s); }
      const input = document.createElement('input');
      input.type = 'range'; input.min = '0'; input.max = '1'; input.step = '0.01'; input.value = '0';
      const out = document.createElement('output');
      out.textContent = '0.00';
      input.addEventListener('input', () => { state.expressionClearing = false; setMorphTarget(name, Number(input.value)); });
      row.append(span, input, out);
      $('expr-sliders').append(row);
    }
    $('expr-details').querySelector('summary').textContent = UI.fineTune;
    syncMorphUi();
  }

  if (lods.levels.length) {
    $('sec-lod').hidden = false;
    for (const level of lods.levels) {
      let tris = 0;
      for (const node of lods.nodes.get(level)) node.traverse((o) => { if (o.isMesh) tris += meshTriangles(o); });
      chip($('lod-chips'), String(level), `LOD${level}`, `${fmt(tris)}`, () => setLod(level));
    }
    setLod(state.lod);
  }

  const toggles = [['autoRotate', UI.autoRotate], ['wireframe', UI.wireframe], ['skeleton', UI.skeleton], ['shadow', UI.shadow], ['bloom', UI.bloom]];
  for (const [key, text] of toggles) {
    if (key === 'bloom' && meta.noBloom) continue; // built without the glow option
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'switch';
    b.dataset.key = key;
    b.setAttribute('aria-pressed', String(!!state[key]));
    const label = document.createElement('span');
    label.textContent = text;
    if (key === 'bloom' && !bloom) {
      b.disabled = true;
      const s = document.createElement('small');
      s.textContent = UI.bloomNone;
      label.append(s);
    }
    if (key === 'skeleton' && !(window.__viewer.info && window.__viewer.info.bones)) b.disabled = true;
    const knob = document.createElement('span');
    knob.className = 'knob';
    b.append(label, knob);
    b.addEventListener('click', () => setOption(key, !state[key]));
    $('toggles').append(b);
  }
  controls.autoRotate = state.autoRotate;

  const toggle = $('panel-toggle');
  toggle.addEventListener('click', () => setPanel($('panel').classList.contains('collapsed')));
  if (meta.source) $('footer').textContent = `${meta.source}${meta.bytes ? ` · ${(meta.bytes / 1048576).toFixed(2)} MB` : ''}`;
  updateStats();
}

function setPanel(open) {
  $('panel').classList.toggle('collapsed', !open);
  $('panel-toggle').setAttribute('aria-expanded', String(open));
  $('panel-toggle-label').textContent = open ? UI.panelClose : UI.panelOpen;
}

/** Apply `#key=value&...` options (used for automated screenshots and deep links). */
function applyHash() {
  setView(hash.get('view') && resolveView(hash.get('view')) ? hash.get('view') : 'hero34', false);
  if (hash.has('lod')) setLod(Number(hash.get('lod')));
  const wanted = hash.get('anim');
  const idle = clips.find((c) => /^idle$/i.test(c.name)) || clips[0];
  if (wanted && wanted !== 'none' && actions.has(wanted)) playClip(wanted, { fade: 0 });
  else if (wanted !== 'none' && idle) playClip(idle.name, { fade: 0 });
  if (hash.has('time') && currentAction) {
    currentAction.time = Math.max(0, Number(hash.get('time')) || 0);
    setPaused(true);
  } else if (flag('pause', false)) setPaused(true);
  if (hash.has('speed')) setSpeed(Number(hash.get('speed')) || 1);
  for (const pair of (hash.get('morph') || '').split(',').filter(Boolean)) {
    const [name, value] = pair.split(':');
    setMorphTarget(name, value === undefined ? 1 : Number(value));
    morphValue.set(name, morphTarget.get(name) ?? 0);
  }
  if (hash.has('panel')) setPanel(flag('panel', true));
  mixer.update(0);
}

// ---------------------------------------------------------------------------
// frame loop (renders only when something changed)
// ---------------------------------------------------------------------------

function frame(now) {
  requestAnimationFrame(frame);
  const dt = Math.min((now - lastTime) / 1000, 0.1);
  lastTime = now;
  let dirty = needsRender;
  if (tween) { stepTween(now); dirty = true; }
  if (controls.update(dt)) dirty = true;
  const playing = (currentAction && !state.paused) || now < fadeUntil;
  if (playing || dirty) {
    mixer.update(playing ? dt * (state.paused ? 0 : state.speed) : 0);
    if (playing) { dirty = true; poseDirty = true; }
  }
  if (stepMorphs(dt)) { dirty = true; poseDirty = true; }
  if (!dirty) return;
  needsRender = false;

  studio.aim(camera, controls.target, radius);
  if (state.shadow && poseDirty) shadow.update();
  poseDirty = false;
  if (state.bloom && bloom) bloom.update(scene, camera, root, [shadow.group, skeletonHelper]);

  renderer.setRenderTarget(null);
  renderer.autoClear = true;
  renderer.render(scene, camera);
  if (state.wireframe) {
    const helper = skeletonHelper.visible;
    const shadowVisible = shadow.visible;
    skeletonHelper.visible = false;
    shadow.visible = false;
    scene.overrideMaterial = wireMaterial;
    renderer.autoClear = false;
    renderer.render(scene, camera);
    renderer.autoClear = true;
    scene.overrideMaterial = null;
    skeletonHelper.visible = helper;
    shadow.visible = shadowVisible;
  }
  if (state.bloom && bloom) bloom.composite();
}

// Small automation surface for tests and deep links.
window.__viewer = {
  info: null,
  state,
  setView: (name, animate = false) => { state.userMoved = false; setView(name, animate); },
  play: (name, fade = 0) => playClip(name, { fade }),
  pause: (paused = true) => setPaused(paused),
  seek: (seconds) => { if (currentAction) { currentAction.time = seconds; mixer.update(0); needsRender = true; poseDirty = true; } },
  setMorph: (name, value) => { const ok = setMorphTarget(name, value); if (ok && value !== null) morphValue.set(name, morphTarget.get(name)); return ok; },
  setExpression,
  setLod,
  set: setOption,
  setPanel,
};

boot();
