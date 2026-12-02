// Flame Lich viewer — boot, UI, frame loop and the window.__lich capture hooks.
import * as THREE from 'three';
import { createStage, VIEWS } from './stage.js';
import { loadLich } from './lich.js';
import { createFx } from './fx.js';
import { createDummy } from './dummy.js';
import { createChoreo } from './attacks.js';
import META from './meta.json';

const $ = (id) => document.getElementById(id);
const stageEl = $('stage'), statusEl = $('status');
const stage = createStage($('view'), stageEl);
const ATTACKS = ['Attack1_EmberOrbs', 'Attack2_CloakSlash', 'Attack3_ThornRing', 'Attack4_HellSpikes', 'Attack5_DoomSun'];
const HEADLESS = !!navigator.webdriver;

let lich = null, fx = null, dummy = null, choreo = null;
let running = true, speed = 1, cycle = false, autoCam = true, stop = { t: 0, scale: 1 };
const hooks = { hitStop(dur, scale = 0.06) { if (dur > stop.t) { stop.t = dur; stop.scale = scale; } }, burst(k) { stage.burst(k); } };

function play(name) {
  if (!lich || !lich.play(name)) return;
  choreo.onPlay(name);
  document.querySelectorAll('[data-clip]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.clip === name)));
  $('clipname').textContent = name; $('badge-clip').textContent = name.replace(/^Attack\d_/, '');
  stage.setAction(autoCam);
  if (autoCam) stage.setView(choreo.view(name), name === 'Idle' ? 1.6 : 0.7);
}

// one simulation step: clips, choreography, particles, stand-in, lights (dt = scene seconds, rdt = wall seconds)
function advance(rdt) {
  let dt = rdt;
  if (stop.t > 0) { stop.t -= rdt; dt = rdt * stop.scale; }
  lich.mixer.update(dt);
  lich.root.updateMatrixWorld(true);
  const a = lich.action;
  choreo.update(dt, lich.current, a ? a.time : 0);
  dummy.update(dt);
  fx.update(dt);
  stage.update(dt, rdt);
}

function ui() {
  const a = lich.action; if (!a) return;
  const d = a.getClip().duration, t = Math.min(a.time, d);
  $('bar').style.width = ((t / d) * 100).toFixed(2) + '%';
  $('time').textContent = t.toFixed(2) + ' / ' + d.toFixed(2) + 's';
}

let last = 0, acc = 0, frames = 0;
function tick(now) {
  const rdt = Math.min((now - last) / 1000 || 0, 1 / 20); last = now;
  if (lich) {
    if (running && !document.hidden) advance(rdt * speed);
    lich.updateSkeleton();
    fx.prepare(stage.camera);
    stage.render(rdt);
    ui();
    if (!HEADLESS && running) {                         // adaptive resolution: hold 60 fps on mid GPUs
      acc += rdt; frames++;
      if (frames >= 45) { const ms = (acc / frames) * 1000, q = stage.getQuality(), top = Math.min(window.devicePixelRatio || 1, 2);
        if (ms > 21 && q > 0.6) stage.setQuality(Math.max(0.6, q * 0.85)); else if (ms < 12.5 && q < top) stage.setQuality(Math.min(top, q * 1.1));
        acc = 0; frames = 0; }
    }
  }
  requestAnimationFrame(tick);
}

async function boot() {
  const text = ($('lich-glb')?.textContent || '').trim();
  if (!text) throw new Error('모델 데이터가 없다');
  lich = await loadLich(stage, text);
  fx = createFx(stage);
  dummy = createDummy(stage);
  choreo = createChoreo(stage, lich, fx, dummy, META, hooks);
  $('st-verts').textContent = lich.stats.verts.toLocaleString('ko-KR');
  $('st-tris').textContent = lich.stats.tris.toLocaleString('ko-KR');
  $('st-mats').textContent = String(lich.stats.parts);
  $('badge-bones').textContent = lich.stats.bones + ' bones';
  document.querySelectorAll('[data-clip]').forEach((b) => {
    const c = lich.actions[b.dataset.clip]; const s = b.querySelector('small');
    if (c && s) s.textContent = b.dataset.clip === 'Idle' ? `Idle · ${c.getClip().duration.toFixed(1)}s 루프` : c.getClip().duration.toFixed(1) + 's';
    b.addEventListener('click', () => { cycle = false; $('btn-cycle').setAttribute('aria-pressed', 'false'); play(b.dataset.clip); });
  });
  document.querySelectorAll('[data-dur]').forEach((el) => { const c = lich.actions[el.dataset.dur]; if (c) el.textContent = c.getClip().duration.toFixed(1) + 's'; });
  lich.mixer.addEventListener('finished', (e) => {
    if (e.action !== lich.action || lich.current === 'Idle') return;
    play(cycle ? ATTACKS[(ATTACKS.indexOf(lich.current) + 1) % ATTACKS.length] : 'Idle');
  });
  choreo.onPlay('Idle');
  statusEl.hidden = true;
}

// ---- UI
$('btn-play').addEventListener('click', () => { running = !running; $('btn-play').textContent = running ? '일시정지' : '재생'; });
document.querySelectorAll('[data-view]').forEach((b) => b.addEventListener('click', () => { autoCam = b.dataset.view === 'battle'; stage.setAction(autoCam); stage.setView(b.dataset.view, 0.8); }));
stage.controls.addEventListener('start', () => { autoCam = false; stage.setAction(false); stage.cancelTween(); });
$('btn-cycle').addEventListener('click', () => { cycle = !cycle; $('btn-cycle').setAttribute('aria-pressed', String(cycle)); if (cycle && lich && lich.current === 'Idle') play(ATTACKS[0]); });
$('btn-skel').addEventListener('click', () => { const on = $('btn-skel').getAttribute('aria-pressed') !== 'true'; $('btn-skel').setAttribute('aria-pressed', String(on)); lich && lich.showSkeleton(on); });
$('btn-rot').addEventListener('click', () => { const on = !stage.controls.autoRotate; stage.controls.autoRotate = on; $('btn-rot').setAttribute('aria-pressed', String(on)); if (on) { autoCam = false; stage.cancelTween(); } });
$('speed').addEventListener('input', (e) => { speed = +e.target.value; $('speed-out').textContent = speed.toFixed(2) + '×'; });

boot().catch((e) => { console.error(e); statusEl.hidden = false; statusEl.textContent = '모델을 불러오지 못했다: ' + (e?.message || e); });
requestAnimationFrame(tick);

// ---- deterministic hooks for captures and checks
const _v = new THREE.Vector3();
window.__lich = {
  ready: () => !!choreo,
  play: (n) => play(n),
  current: () => lich.current,
  setView(n) { autoCam = false; stage.setAction(false); stage.setView(n, 0); },
  setCam(p, t) { autoCam = false; stage.setAction(false); stage.cancelTween(); stage.camera.position.set(...p); stage.controls.target.set(...t); },
  seek(n, t) { if (lich.current !== n) play(n); lich.action.time = t; lich.mixer.update(0); lich.root.updateMatrixWorld(true); choreo.seek(n, t); },
  step(n, dt) { for (let i = 0; i < n; i++) advance(dt); lich.updateSkeleton(); },
  pause() { running = false; }, resume() { running = true; },
  probe(n) { lich.pos(n, _v); return [_v.x, _v.y, _v.z]; },
  skeleton(v) { lich.showSkeleton(v); },
  hide(re, v = false) { const r = new RegExp(re); Object.values(lich.meshes).forEach((m) => { if (r.test(m.name)) m.visible = v; }); },
  pose(name, x, y, z) { const b = lich.B[name]; b.rotateX(x); b.rotateY(y); b.rotateZ(z); lich.root.updateMatrixWorld(true); },
  rest() { lich.mixer.stopAllAction(); lich.root.traverse((o) => { if (o.isSkinnedMesh) o.skeleton.pose(); }); lich.root.updateMatrixWorld(true); },
  stats: () => ({ ...lich.stats, quality: stage.getQuality(), fx: fx.count() }),
  stage, VIEWS,
};
