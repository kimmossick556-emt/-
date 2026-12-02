// Choreography: locks the effects to the authored clips (event times come from meta.json, written by author_clips.mjs).
// Each effect is built in layers with staggered timing: flash (1-3 frames) -> fire body -> sparks / debris -> smoke,
// scorch and cooling cracks -> light, refraction and camera response.
import * as THREE from 'three';
import { FX_LAYER, TARGET } from './stage.js';
import { shellMaterial, coronaMaterial, pillarMaterial, slashMaterial } from './fx.js';

const R = Math.random, rnd = (a, b) => a + R() * (b - a);
const sstep = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };

export function createChoreo(stage, lich, fx, dummy, META, hooks) {
  const { scene, FXU, FU, lights } = stage, { B, LU } = lich;
  const E = (n) => (META.clips[n] ? META.clips[n].events : {});
  const V = () => new THREE.Vector3();
  const _a = V(), _b = V(), _c = V(), _d = V(), _m = new THREE.Matrix4();
  const bpos = (n, out) => out.setFromMatrixPosition(B[n].matrixWorld);
  const bscale = (n) => { const e = B[n].matrixWorld.elements; return Math.hypot(e[0], e[1], e[2]); };
  const fxMesh = (geo, mat, order = 12) => { const m = new THREE.Mesh(geo, mat); m.layers.set(FX_LAYER); m.frustumCulled = false; m.renderOrder = order; m.visible = false; scene.add(m); return m; };

  // ---- persistent props
  const ico = new THREE.IcosahedronGeometry(1, 4), plane = new THREE.PlaneGeometry(1, 1);
  const orbShell = [0, 1, 2].map(() => fxMesh(ico, shellMaterial(FXU, { heat: 0.7, speed: 1.6, scale: 2.4 })));
  const orbTrail = [0, 1, 2].map(() => new fx.Trail(44, 0.2, 1.5, 0.5));
  const sunShell = fxMesh(ico, shellMaterial(FXU, { heat: 1.1, speed: 0.8, scale: 2.2 }), 13), sunCorona = fxMesh(plane, coronaMaterial(FXU, { heat: 0.9 }), 12);
  const sunTrail = new fx.Trail(40, 1.0, 1.7, 0.7);
  const coreCorona = fxMesh(plane, coronaMaterial(FXU, { heat: 0.8 }), 12); coreCorona.visible = true;
  const ringTrail = [new fx.Trail(30, 0.13, 1.4, 0.3), new fx.Trail(30, 0.13, 1.4, 0.3)];
  const clawTrail = { L: new fx.Trail(26, 0.22, 1.1, 0.3), R: new fx.Trail(26, 0.22, 1.1, 0.3) };
  const pillarMat = pillarMaterial(FXU), pillars = [];
  for (let i = 0; i < 12; i++) { const h = 6 + (i % 3) * 1.8, a = (i / 12) * 6.283; const p = fxMesh(new THREE.CylinderGeometry(0.035, 0.1, h, 10, 1, true), pillarMat, 9); p.position.set(Math.cos(a) * 2.95, h / 2, Math.sin(a) * 2.95); pillars.push(p); }
  const columnMat = pillarMaterial(FXU), column = fxMesh(new THREE.CylinderGeometry(0.9, 1.5, 11, 24, 1, true), columnMat, 9); column.position.set(TARGET.x, 5.5, TARGET.z);
  // slash crescent: u along the sweep (head at -Z end), v from inner radius to the cutting edge
  const cres = (() => { const N = 48, pos = [], uv = [], idx = [];
    for (let i = 0; i <= N; i++) { const u = i / N, ph = -1.75 + 3.5 * u, taper = Math.sin(Math.PI * Math.min(1, u * 1.15)) ; const r0 = 2.95 - 1.35 * taper, r1 = 3.05;
      pos.push(Math.cos(ph) * r0, 0.22 * taper, -Math.sin(ph) * r0, Math.cos(ph) * r1, -0.05, -Math.sin(ph) * r1); uv.push(u, 0, u, 1); if (i < N) idx.push(2 * i, 2 * i + 1, 2 * i + 3, 2 * i, 2 * i + 3, 2 * i + 2); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(idx); return g; })();
  const slashMat = slashMaterial(FXU), slash = fxMesh(cres, slashMat, 13); slash.matrixAutoUpdate = false;
  const tips = lich.bones.filter((b) => /^cloak._\d\d_2b$/.test(b.name));

  // ---- event plumbing
  let clip = 'Idle', lastT = -1, list = [], st = {}, power = 0, floorHeat = 0, exposure = 1, ray = 0;
  const acc = {}; const every = (key, rate, dt, f) => { acc[key] = (acc[key] || 0) + rate * dt; let n = 0; while (acc[key] >= 1 && n++ < 40) { acc[key] -= 1; f(); } };
  const at = (t, f) => list.push({ t, f });
  const inward = (c, n, rad, speed, heat = 1) => { for (let i = 0; i < n; i++) { const a = R() * 6.283, e = Math.acos(rnd(-1, 1)), x = Math.sin(e) * Math.cos(a), y = Math.cos(e), z = Math.sin(e) * Math.sin(a), life = rad / speed;
    fx.embers.emit(c.x + x * rad, c.y + y * rad, c.z + z * rad, -x * speed, -y * speed, -z * speed, life, 0.05, 0.02, 0, 0, heat); } };
  const castFlare = (size = 6.4, life = 1.5) => { fx.decal(3, 0, 0, size, life, 1); fx.decal(5, 0, 0, size * 0.8, life, 0.8); };

  const SETUP = {
    Idle() {},
    Attack1_EmberOrbs() { const ev = E('Attack1_EmberOrbs'); at(0.05, () => castFlare());
      for (const o of ev.orbs) { const n = 'fx_orb_' + o.i, big = o.size > 1.2, k = big ? 1.5 : 1;
        at(o.form, () => { bpos(n, _a); fx.flash(_a, 1.3 * k, 1.3, 0.14); inward(_a, 26, 1.1, 3.2); fx.haze(_a, 1.2, 0.6, 0.5); });
        at(o.launch, () => { bpos(n, _a); fx.flash(_a, 2.2 * k, 1.5, 0.1); fx.sparkBurst(_a, 34 * k, 6, { dir: _b.set(0, 0.2, -1), cone: 0.9, up: 0 }); fx.shock(_a, 2.4 * k, 0.3, 0.7); stage.addTrauma(0.12 * k); lights.flash(_a, 22 * k, 0.3); orbTrail[o.i].reset(); });
        at(o.hit, () => { _a.fromArray(o.to); fx.explosion(_a, big ? 1.55 : 1, { rocks: big ? 16 : 8 }); dummy.hit({ str: big ? 0.95 : 0.5, burn: big ? 0.4 : 0.22, side: big ? 0 : (o.i - 1) * -0.25 }); hooks.hitStop(big ? 0.1 : 0.05, 0.05);
          if (big) { fx.shock(_a, 8, 0.6, 1.3); fx.decal(2, _a.x, _a.z, 7, 0.7, 1.1); stage.flash(0.12); } }); } },
    Attack2_CloakSlash() { const ev = E('Attack2_CloakSlash'); at(0.05, () => castFlare(5.4, 1.1));
      at(ev.approach[0], () => dummy.walkTo(4.35, 5.2));
      at(ev.slash1[0] - 0.06, () => { bpos('core', _a); fx.flash(_a, 1.6, 1.6, 0.09); });
      at(ev.slash1[0], () => { bpos('body', _a); fx.shock(_a, 7, 0.4, 0.9); stage.addTrauma(0.2); lights.flash(_a, 30, 0.35); clawTrail.L.reset(); clawTrail.R.reset(); });
      at(ev.slash1[1], () => { _a.copy(dummy.chest); fx.flash(_a, 2.6, 1.6, 0.1); fx.sparkBurst(_a, 90, 11, { dir: _b.set(0.9, 0.3, 0.4), cone: 0.7, up: 0 }); fx.fireBall(_a, 6, 0.25, 2.5, { smoke: 0.5 }); dummy.hit({ str: 0.55, burn: 0.25, side: 0.5 }); hooks.hitStop(0.08, 0.04); stage.addTrauma(0.35); lights.flash(_a, 40, 0.4);
        fx.decal(4, _a.x - 1.6, _a.z - 0.2, 3.4, 2.6, 1, -Math.PI / 2 + 0.2, 0.5, 0.08); });
      at(ev.slash2[0], () => { bpos('body', _a); fx.shock(_a, 6, 0.4, 0.8); stage.addTrauma(0.2); });
      at(ev.slash2[1], () => { _a.copy(dummy.chest); fx.flash(_a, 3.4, 1.6, 0.1); fx.flash(_a, 7, 0.9, 0.3, 2); fx.sparkBurst(_a, 130, 13, { dir: _b.set(0, 1, 0.5), cone: 0.8, up: 0 }); fx.fireBall(_a, 10, 0.3, 3, { smoke: 0.6 }); fx.shock(_a, 6, 0.45, 1.1);
        _a.y = 0.05; fx.debris(_a, 10, 4.5, { size: 0.08 }); fx.decal(1, _a.x, _a.z, 2.6, 3.4, 1); fx.decal(4, _a.x, _a.z - 1.2, 3.6, 3, 1, 0, 0.6, 0.1); fx.decal(0, _a.x, _a.z, 1.4, 8, 1);
        dummy.hit({ str: 1.0, up: 6.8, burn: 0.35 }); hooks.hitStop(0.11, 0.04); stage.addTrauma(0.5); lights.flash(_a.setY(1.2), 60, 0.5); stage.flash(0.08); });
      at(ev.retreat, () => dummy.walkTo(TARGET.z, 3.6)); },
    Attack3_ThornRing() { const ev = E('Attack3_ThornRing'); at(0.05, () => castFlare(5.4, 1.2));
      at(ev.summon, () => { bpos('head', _a); _a.y += 1.15; fx.flash(_a, 2.2, 1.4, 0.16); inward(_a, 50, 1.6, 3.4); fx.shock(_a, 3, 0.4, 0.6); ringTrail[0].reset(); ringTrail[1].reset(); });
      at(ev.throw, () => { bpos('fx_ring', _a); fx.flash(_a, 2.6, 1.5, 0.1); fx.shock(_a, 4, 0.35, 0.9); fx.sparkBurst(_a, 40, 7, { dir: _b.set(0, 0, -1), cone: 0.8, up: 0 }); stage.addTrauma(0.2); });
      at(ev.arrive, () => { bpos('fx_ring', _a); fx.flash(_a, 2.6, 1.6, 0.1); fx.sparkBurst(_a, 110, 12, { up: 0.5 }); fx.shock(_a, 5, 0.4, 1); dummy.hit({ str: 0.4, burn: 0.15 }); hooks.hitStop(0.06, 0.05); stage.addTrauma(0.3); lights.flash(_a, 36, 0.4); fx.decal(0, _a.x, _a.z + 0.3, 1.3, 8, 1); });
      ev.ticks.forEach((t, i) => at(t, () => { bpos('fx_ring', _a); _a.z += 0.35; fx.flash(_a, 1.5, 1.5, 0.07); fx.sparkBurst(_a, 46, 10, { dir: _b.set(i % 2 ? 0.7 : -0.7, 0.9, -0.5), cone: 0.55, up: 0, stretch: 0.12 });
        dummy.hit({ str: 0.16, burn: 0.09, side: i % 2 ? 0.15 : -0.15 }); stage.addTrauma(0.1); lights.flash(_a, 16, 0.2); if (i % 3 === 0) fx.fireBall(_a, 3, 0.18, 1.6, { smoke: 0.9 }); }));
      at(ev.recall, () => { bpos('fx_ring', _a); fx.flash(_a, 2, 1.4, 0.1); fx.shock(_a, 3.4, 0.35, 0.7); fx.smokePuff(_a, 5, 0.45); });
      at(ev.catch, () => { bpos('clawL', _a); fx.flash(_a, 1.8, 1.5, 0.12); fx.sparkBurst(_a, 50, 5, { up: 0.3 }); fx.shock(_a, 2.6, 0.3, 0.6); fx.emberPuff(_a, 20, 1.4); lights.flash(_a, 18, 0.3); }); },
    Attack4_HellSpikes() { const ev = E('Attack4_HellSpikes'); at(0.05, () => castFlare(6.6, 1.3));
      at(ev.apex, () => { bpos('core', _a); fx.flash(_a, 2.2, 1.6, 0.1); });
      at(ev.slam, () => { _a.set(0, 0.1, 0.7); fx.flash(_a, 3.4, 1.5, 0.1); fx.shock(_a, 10, 0.5, 1.4); fx.sparkBurst(_a, 150, 12, { up: 0.3 }); fx.debris(_a, 18, 6, { size: 0.1, spread: 0.8 });
        fx.decal(2, 0, 0.7, 10, 0.55, 1.1); fx.decal(1, 0, 0.7, 5.2, 4.2, 1); fx.decal(0, 0, 0.7, 2.6, 9, 1); fx.decal(4, 0, 0.8, 6.9, 3.6, 1, 0, 0.95, 0.5);
        for (let i = 0; i < 10; i++) { const a = (i / 10) * 6.283; fx.smokePuff(_b.set(Math.cos(a) * 1.6, 0.15, 0.7 + Math.sin(a) * 1.6), 1, 0.7, { rise: 0.35, spread: 1.6, dark: 0.75 }); }
        hooks.hitStop(0.09, 0.04); stage.addTrauma(0.65); lights.flash(_a.setY(0.8), 70, 0.5); stage.flash(0.07); });
      ev.spikes.forEach((s, i) => at(s.t, () => { _a.set(s.x, 0.05, s.z); const k = 0.8 + i * 0.1;
        fx.flash(_a, 1.8 * k, 1.6, 0.1); fx.sparkBurst(_a, 44, 9 * k, { dir: _b.set(0, 1, 0), cone: 0.45, up: 0 }); fx.fireBall(_a, 5, 0.22 * k, 2.2, { lift: 3.2, smoke: 0.6, heat: 1.3 }); fx.debris(_a, 6, 4.4 * k, { size: 0.07 * k, up: 1.4 });
        fx.decal(1, s.x, s.z, 1.7 * k, 4.4, 1); fx.decal(5, s.x, s.z, 1.6 * k, 2.6, 1); fx.shock(_a.setY(0.4), 2.6 * k, 0.3, 0.6); stage.addTrauma(0.1); lights.flash(_a, 20 * k, 0.4); }));
      at(ev.hit, () => { _a.copy(dummy.chest); fx.flash(_a, 4, 1.6, 0.1); fx.sparkBurst(_a, 80, 11, { up: 0.8 }); dummy.hit({ str: 0.9, up: 8.6, burn: 0.4 }); hooks.hitStop(0.12, 0.04); stage.addTrauma(0.45); stage.flash(0.07); });
      ev.spikes.forEach((s, i) => at(ev.sink + i * 0.05 + 0.08, () => { _a.set(s.x, 0.1, s.z); for (let j = 0; j < 5; j++) fx.rock(s.x + rnd(-0.2, 0.2), rnd(0.2, s.h), s.z + rnd(-0.2, 0.2), rnd(-1, 1), rnd(0, 1.5), rnd(-1, 1), rnd(0.04, 0.1), 0.5); fx.smokePuff(_a, 2, 0.45, { rise: 0.5 }); fx.emberPuff(_a, 8, 0.8); })); },
    Attack5_DoomSun() { const ev = E('Attack5_DoomSun'); at(0.05, () => castFlare(7, 2));
      ev.pulses.forEach((t, i) => at(t, () => { bpos('fx_sun', _a); fx.flash(_a, 3.5 + 2.2 * i, 1.6, 0.14); fx.flash(_a, 8 + 3 * i, 0.8, 0.4, 2); fx.shock(_a, 6 + 3 * i, 0.5, 0.9 + 0.2 * i); fx.sparkBurst(_a, 60, 7 + 2 * i, { up: 0 });
        fx.decal(3, 0, 0, 7 + i, 1.6, 1); fx.decal(2, 0, 0, 8 + 2 * i, 0.6, 0.9); stage.addTrauma(0.16 + 0.06 * i); }));
      at(ev.peak + 0.25, () => { bpos('fx_sun', _a); inward(_a, 90, 3.2, 9, 1.2); fx.flash(_a, 2.5, 1.6, 0.2); hooks.hitStop(0.07, 0.25); });
      at(ev.throw, () => { bpos('fx_sun', _a); fx.shock(_a, 12, 0.5, 1.5); fx.flash(_a, 9, 1.4, 0.14); stage.addTrauma(0.4); sunTrail.reset(); });
      at(ev.impact, () => { const p = _a.fromArray(ev.to); p.y = 0.4;
        stage.flash(0.85); hooks.hitStop(0.2, 0.03); stage.addTrauma(1); exposure = 0.55;
        fx.flash(p, 18, 1.6, 0.16); fx.flash(p, 30, 1.0, 0.7, 2); fx.shock(p, 12, 0.5, 2.2); lights.flash(_b.copy(p).setY(2), 220, 1.2, 0xffa050, 26);
        fx.fireBall(p, 46, 1.1, 8, { heat: 1.45, life: [0.7, 1.5], smoke: 0.95, size: 1.2 }); fx.sparkBurst(p, 320, 19, { up: 0.5, heat: 1.3, life: [0.5, 1.5], size: 0.05 }); fx.debris(p, 60, 11, { size: 0.17, spread: 1.2, up: 1.2 });
        fx.decal(2, p.x, p.z, 16, 0.7, 1.2); fx.decal(1, p.x, p.z, 10, 7, 1.1); fx.decal(0, p.x, p.z, 6.5, 16, 1.1); fx.decal(5, p.x, p.z, 8, 5, 1.1);
        for (let i = 0; i < 11; i++) { const a = (i / 11) * 6.283 + rnd(-0.2, 0.2); fx.decal(4, p.x + Math.cos(a) * 0.8, p.z + Math.sin(a) * 0.8, rnd(3.6, 6.4), rnd(4, 6.5), 1, Math.PI / 2 - a, 0.6, 0.25); }
        dummy.hit({ str: 1.6, up: 10.5, burn: 1 }); st.column = 1; st.after = 0;
        fx.after(0.07, () => { fx.shock(_c.fromArray(ev.to).setY(0.6), 20, 0.7, 2); fx.decal(2, ev.to[0], ev.to[2], 24, 0.9, 1);
          for (let i = 0; i < 26; i++) { const a = (i / 26) * 6.283; fx.fire.emit(ev.to[0] + Math.cos(a) * 1.4, 0.35, ev.to[2] + Math.sin(a) * 1.4, Math.cos(a) * 9.5, 0.6, Math.sin(a) * 9.5, rnd(0.7, 1.1), 0.7, 2.2, 2.2, -0.6, 1.3, 0, rnd(-0.5, 0.5), 1, 1, 1, 0.9); } });   // flame wave across the floor
        fx.after(0.16, () => { fx.shock(_c.fromArray(ev.to).setY(1), 28, 0.9, 1.4); fx.fireBall(_c.fromArray(ev.to).setY(3.6), 26, 1.5, 3.2, { heat: 1.35, life: [1.0, 1.9], smoke: 1, size: 1.3, lift: 2.2 }); });   // the cap
      }); },
  };

  // every burst frame: afterimage + camera snap, and where the body stops dead a beat later, dust off the floor
  const arrive = (k) => { bpos('body', _c); const x = _c.x, z = _c.z, low = _c.y < 2.4; fx.decal(2, x, z, 4.5 + 3.5 * k, 0.55, 0.55 + 0.3 * k);
    for (let i = 0; i < 8; i++) { const a = (i / 8) * 6.283 + R(); fx.fire.emit(x + Math.cos(a) * 0.5, 0.12, z + Math.sin(a) * 0.5, Math.cos(a) * rnd(2, 4.5) * k, rnd(0.2, 0.7), Math.sin(a) * rnd(2, 4.5) * k, rnd(0.7, 1.3), 0.35, 1.3, 2.4, -0.25, 0.15, 0, rnd(-0.5, 0.5), 1, 1, 1, low ? 0.7 : 0.4); }
    fx.emberPuff(_c.set(x, 0.2, z), Math.round(18 * k), 2.2 * k, { spread: 0.8 }); };
  function onPlay(name) { clip = name; lastT = -1; list = []; st = { t0: FXU.uTime.value }; (SETUP[name] || SETUP.Idle)();
    for (const [t, k] of (E(name).bursts || [])) { at(t, () => hooks.burst(k)); at(t + 0.075, () => arrive(k)); }
    list.sort((a, b) => a.t - b.t);
    if (name !== 'Idle' && Math.abs(dummy.z - TARGET.z) > 0.3 && name !== 'Attack2_CloakSlash') dummy.walkTo(TARGET.z, 6);
    [slash, sunShell, sunCorona, column, ...pillars, ...orbShell].forEach((m) => { m.visible = false; }); LU.slash.value = -1; }
  function seek(name, t) { if (name !== clip) onPlay(name); lastT = t; }

  function update(dt, name, t) {
    if (name !== clip) onPlay(name);
    for (const e of list) if (e.t > lastT && e.t <= t) e.f();
    lastT = t;
    const live = dt > 0;
    // ---------------- always on: core, cloak embers, drifting motes, heat shimmer
    bpos('core', _a); let pw = 0, fh = 0, rayT = 0, expT = 1;
    if (live) { every('mote', 26, dt, () => fx.embers.emit(rnd(-9, 9), rnd(0, 0.3), rnd(-5, 11), rnd(-0.1, 0.1), rnd(0.25, 0.7), rnd(-0.1, 0.1), rnd(3, 6.5), rnd(0.018, 0.045), 0.012, 0.1, -0.05, rnd(0.55, 0.95)));
      every('tip', 34 + 60 * power, dt, () => { const b = tips[(R() * tips.length) | 0]; bpos(b.name, _b); fx.embers.emit(_b.x, _b.y - 0.15, _b.z, rnd(-0.3, 0.3), rnd(0.1, 0.7), rnd(-0.3, 0.3), rnd(0.8, 2.2), rnd(0.02, 0.05), 0.012, 0.8, -0.9, rnd(0.7, 1.05)); });
      every('haze', 3, dt, () => fx.haze(_b.set(_a.x + rnd(-0.5, 0.5), _a.y + rnd(-1.6, 0.4), _a.z + rnd(-0.3, 0.3)), rnd(1.3, 2.2), 1.3, 0.3 + 0.5 * power, 0.7)); }

    // ---------------- Attack 1: orbs
    if (name === 'Attack1_EmberOrbs') { const ev = E(name); pw = 0.25 + 0.45 * sstep(0, 0.8, t) * (1 - sstep(2.2, 3.0, t));
      for (const o of ev.orbs) { const n = 'fx_orb_' + o.i, s = bscale(n), sh = orbShell[o.i]; sh.visible = s > 0.05; if (!sh.visible) continue;
        bpos(n, _b); sh.position.copy(_b); sh.scale.setScalar(s * 0.36); const flying = t >= o.launch;
        sh.material.uniforms.uHeat.value = flying ? 0.95 : 0.62; lights.hold(1 + o.i, _b, 0xff6a2a, 9 * s * (flying ? 2 : 1), 6);
        if (live) { if (flying) { orbTrail[o.i].push(_b); every('ot' + o.i, 150, dt, () => fx.sparks.emit(_b.x + rnd(-0.1, 0.1), _b.y + rnd(-0.1, 0.1), _b.z + rnd(-0.1, 0.1), rnd(-1.4, 1.4), rnd(-0.5, 1.6), rnd(-3, 0), rnd(0.25, 0.6), 0.03, 0.01, 2, 5, rnd(0.8, 1.15), 0.08));
            every('of' + o.i, 46, dt, () => fx.fire.emit(_b.x, _b.y, _b.z, rnd(-0.4, 0.4), rnd(0, 0.8), rnd(-1.5, 0), rnd(0.3, 0.55), 0.3 * s, 0.75 * s, 2, -1, 1.25, 0, rnd(-1, 1), 1, 1, 1, 0.45)); }
          else { every('oe' + o.i, 40, dt, () => fx.embers.emit(_b.x + rnd(-0.25, 0.25), _b.y + rnd(-0.25, 0.25), _b.z + rnd(-0.25, 0.25), rnd(-0.4, 0.4), rnd(0.2, 1), rnd(-0.4, 0.4), rnd(0.4, 1), 0.04, 0.01, 1, -1.5, 1.0));
            every('oh' + o.i, 5, dt, () => fx.haze(_b, 0.9, 0.5, 0.5)); } } } }

    // ---------------- Attack 2: slash crescents + talon ribbons
    if (name === 'Attack2_CloakSlash') { const ev = E(name); pw = 0.55 * sstep(0.1, 0.8, t) * (1 - sstep(2.0, 2.8, t)) + 0.3 * (1 - sstep(2, 2.8, t)); let on = false;
      for (const w of [ev.slash1, ev.slash2]) if (t >= w[0] && t < w[2] + 0.12) { const kr = (t - w[0]) / (w[2] - w[0]), k = kr < 0.16 ? 0.74 * (kr / 0.16) : 0.74 + 0.26 * ((kr - 0.16) / 0.84); on = true;   // whole crescent on the burst frames, then a slow burn-off
        slash.matrix.copy(B.fx_slash.matrixWorld); slash.matrixWorldNeedsUpdate = true; slashMat.uniforms.uProg.value = k; slashMat.uniforms.uHeat.value = 1.35; LU.slash.value = k * 1.9;
        if (live && kr < 0.5) { const ph = -1.75 + 3.5 * Math.min(1, kr * 4); _b.set(Math.cos(ph) * 3.0, 0, -Math.sin(ph) * 3.0).applyMatrix4(B.fx_slash.matrixWorld); _c.set(-Math.sin(ph), 0.15, -Math.cos(ph)).transformDirection(B.fx_slash.matrixWorld);
          every('sl', 420, dt, () => fx.sparks.emit(_b.x + rnd(-0.2, 0.2), _b.y + rnd(-0.2, 0.2), _b.z + rnd(-0.2, 0.2), _c.x * rnd(2, 9) + rnd(-1, 1), _c.y * 4 + rnd(-1, 2.5), _c.z * rnd(2, 9) + rnd(-1, 1), rnd(0.25, 0.7), 0.035, 0.012, 2.2, 7, rnd(0.85, 1.2), 0.1));
          every('slh', 30, dt, () => fx.haze(_b, 1.6, 0.4, 0.9, 0.2)); lights.hold(1, _b, 0xff7a30, 26, 8); } }
      slash.visible = on; if (!on) LU.slash.value = -1;
      if (live && t > ev.slash1[0] - 0.05 && t < ev.slash2[2] + 0.1) for (const s of ['L', 'R']) { bpos(`claw${s}up_2`, _b); clawTrail[s].push(_b); }
      if (live && t < ev.slash1[0]) { bpos('body', _b); every('coil', 70 * sstep(0.15, 0.7, t), dt, () => inward(_b, 1, 2.6, 5.5, 1)); } }

    // ---------------- Attack 3: the saw
    if (name === 'Attack3_ThornRing') { const ev = E(name), s = bscale('fx_ring'); pw = 0.35 + 0.3 * sstep(ev.arrive, ev.arrive + 0.2, t) * (1 - sstep(ev.recall, ev.catch, t));
      if (s > 0.08) { bpos('fx_ring', _b); const grinding = t >= ev.arrive && t < ev.recall, flying = t >= ev.throw && !grinding;
        lights.hold(1, _b, 0xff7a3a, (grinding ? 20 : 11) * s, 7);
        if (live) { for (let i = 0; i < 2; i++) { _c.set(i ? 0.93 : -0.93, 0, 0).applyMatrix4(B.fx_ring.matrixWorld); if (t > ev.wind) ringTrail[i].push(_c);
            every('rs' + i, (flying || grinding ? 150 : 40), dt, () => { _d.set(0, 0, i ? -1 : 1).transformDirection(B.fx_ring.matrixWorld); fx.sparks.emit(_c.x, _c.y, _c.z, _d.x * rnd(2, 7) + rnd(-1, 1), _d.y * rnd(2, 7) + rnd(-0.5, 1.5), _d.z * rnd(2, 7) + rnd(-1, 1), rnd(0.2, 0.55), 0.03, 0.01, 2, 6, rnd(0.8, 1.15), 0.09); }); }
          if (grinding) { _c.copy(_b); _c.z += 0.4; every('gr', 300, dt, () => fx.sparks.emit(_c.x + rnd(-0.1, 0.1), _c.y + rnd(-0.5, 0.5), _c.z, rnd(-5, 5), rnd(1, 9), rnd(-7, -1), rnd(0.3, 0.9), 0.035, 0.012, 1.8, 10, rnd(0.9, 1.25), 0.11));
            every('grs', 9, dt, () => fx.fire.emit(_c.x, _c.y + rnd(-0.3, 0.3), _c.z, rnd(-0.6, 0.6), rnd(0.4, 1.2), rnd(-0.6, 0.4), rnd(0.6, 1.1), 0.25, 0.8, 1.6, -0.9, 0.9, 0, rnd(-1, 1), 1, 1, 1, 1));
            every('grh', 12, dt, () => fx.haze(_c, 1.4, 0.4, 0.8)); stage.addTrauma(dt * 0.5); } } } }

    // ---------------- Attack 4: smouldering spikes
    if (name === 'Attack4_HellSpikes') { const ev = E(name); pw = 0.7 * sstep(0.1, 0.72, t) * (1 - sstep(1.2, 2.6, t)) + 0.2 * (1 - sstep(2.6, 3.4, t)); fh = sstep(ev.slam, ev.slam + 0.2, t) * (1 - sstep(2.2, 3.4, t));
      if (live && t < ev.slam) { bpos('body', _b); every('rise', 80 * sstep(0.1, 0.6, t), dt, () => { const a = R() * 6.283, r = rnd(1, 3.2); fx.embers.emit(Math.cos(a) * r, rnd(0, 0.4), Math.sin(a) * r, -Math.cos(a) * 1.2, rnd(2.5, 5), -Math.sin(a) * 1.2, rnd(0.5, 0.9), 0.05, 0.015, 0.4, 0, 1.05); }); }
      if (live && t > ev.first && t < ev.sink + 0.4) every('smo', 60, dt, () => { const s = ev.spikes[(R() * 7) | 0]; if (t < s.t) return; fx.embers.emit(s.x + rnd(-0.25, 0.25), rnd(0.1, s.h), s.z + rnd(-0.25, 0.25), rnd(-0.3, 0.3), rnd(0.4, 1.6), rnd(-0.3, 0.3), rnd(0.6, 1.6), 0.04, 0.012, 0.8, -1, 1.0);
        if (R() < 0.12) fx.haze(_b.set(s.x, s.h * 0.7, s.z), 1.3, 0.8, 0.6); if (R() < 0.06) fx.fire.emit(s.x, 0.2, s.z, rnd(-0.2, 0.2), 0.6, rnd(-0.2, 0.2), rnd(0.8, 1.4), 0.3, 0.9, 1, -0.8, 0.5, 0, 0, 1, 1, 1, 1); }); }

    // ---------------- Attack 5: the sun
    if (name === 'Attack5_DoomSun') { const ev = E(name), s = bscale('fx_sun'), flying = t >= ev.throw && t < ev.impact, charging = t >= ev.pulses[0] && t < ev.throw;
      pw = sstep(0.3, ev.peak, t) * (1 - sstep(ev.impact, ev.impact + 1.2, t)); fh = sstep(0.6, ev.peak, t) * (1 - sstep(ev.impact + 1.5, ev.impact + 3, t)) + 0.6 * (t > ev.impact ? 1 - sstep(ev.impact + 1, ev.impact + 3, t) : 0);
      const on = s > 0.03 && t < ev.impact + 0.03; sunShell.visible = sunCorona.visible = on;
      if (on) { bpos('fx_sun', _b); sunShell.position.copy(_b); sunShell.scale.setScalar(s * 0.66); sunCorona.position.copy(_b); sunCorona.scale.setScalar(s * (flying ? 6.4 : 5.2) * (1 + 0.04 * Math.sin(FXU.uTime.value * 23)));
        sunShell.material.uniforms.uHeat.value = 1.0 + 0.25 * sstep(ev.peak, ev.throw, t); lights.hold(1, _b, 0xffa256, 80 * s * s, 22); rayT = 0.9 * s;
        _c.copy(_b).project(stage.camera); FU.uRay.value.set(_c.x * 0.5 + 0.5, _c.y * 0.5 + 0.5, FU.uRay.value.z);
        if (live) { if (charging) { every('gs', 150 * (0.3 + s), dt, () => { const a = R() * 6.283, e = Math.acos(rnd(-0.9, 0.6)), rad = rnd(3, 6.5), x = Math.sin(e) * Math.cos(a), y = Math.cos(e), z = Math.sin(e) * Math.sin(a), sp = rnd(4, 7);
              fx.sparks.emit(_b.x + x * rad, _b.y + y * rad, _b.z + z * rad, -x * sp, -y * sp, -z * sp, rad / sp, 0.035, 0.012, 0, 0, 1.1, 0.09); });
            every('sh', 6, dt, () => fx.haze(_c.copy(_b).add(_d.set(rnd(-1, 1), rnd(0, 1.6), rnd(-1, 1))), 2.6 * s + 0.6, 0.9, 0.9 * s, 0.8));
            every('gr5', 50 * s, dt, () => { const a = R() * 6.283; fx.embers.emit(Math.cos(a) * 2.95, 0.1, Math.sin(a) * 2.95, 0, rnd(2, 5), 0, rnd(0.8, 1.6), 0.05, 0.015, 0.2, 0, 1.1); }); }
          if (flying) { sunTrail.push(_b); every('st', 380, dt, () => fx.sparks.emit(_b.x + rnd(-0.6, 0.6), _b.y + rnd(-0.6, 0.6), _b.z + rnd(-0.6, 0.6), rnd(-3, 3), rnd(-1, 4), rnd(-6, 0), rnd(0.3, 0.9), 0.045, 0.015, 1.6, 4, rnd(0.9, 1.25), 0.09));
            every('sf', 70, dt, () => fx.fire.emit(_b.x + rnd(-0.3, 0.3), _b.y + rnd(-0.3, 0.3), _b.z, rnd(-0.6, 0.6), rnd(0, 1.2), rnd(-2, 0), rnd(0.4, 0.8), 0.7, 1.8, 2, -1.2, 1.35, 0, rnd(-1, 1), 1, 1, 1, 0.6)); stage.addTrauma(dt * 1.2); } } }
      const pil = charging ? sstep(ev.pulses[0], ev.pulses[2] + 0.4, t) * (0.75 + 0.25 * Math.sin(FXU.uTime.value * 17)) : 0; pillarMat.uniforms.uHeat.value = pil * 1.05; pillars.forEach((p) => { p.visible = pil > 0.01; });
      if (st.column > 0) { if (live) st.column = Math.max(0, st.column - dt / 1.5); columnMat.uniforms.uHeat.value = 1.5 * st.column * st.column; column.visible = st.column > 0.01; column.scale.set(1 + (1 - st.column) * 1.6, 1, 1 + (1 - st.column) * 1.6); }
      if (live && t > ev.impact + 0.25 && t < ev.impact + 2.6) { const k = 1 - (t - ev.impact - 0.25) / 2.35, px = ev.to[0], pz = ev.to[2];
        every('col', 16 * k, dt, () => fx.fire.emit(px + rnd(-0.7, 0.7), rnd(0.3, 4.5), pz + rnd(-0.7, 0.7), rnd(-0.5, 0.5), rnd(1, 3), rnd(-0.5, 0.5), rnd(1.2, 2.2), 0.9, 2.6, 0.8, -0.8, 0.9 * k, 0, rnd(-0.4, 0.4), 1, 1, 1, 1));
        every('gf', 26 * k, dt, () => { const a = R() * 6.283, r = rnd(0.5, 4.2); fx.fire.emit(px + Math.cos(a) * r, 0.15, pz + Math.sin(a) * r, 0, rnd(0.4, 1.2), 0, rnd(0.5, 1), 0.3, 0.9, 1, -1.4, 1.1 * k + 0.3, 0, 0, 1, 1, 1, 0.5); });
        every('rain', 70 * k, dt, () => fx.sparks.emit(px + rnd(-6, 6), rnd(3, 8), pz + rnd(-6, 6), rnd(-1, 1), rnd(-1, 1), rnd(-1, 1), rnd(0.8, 1.8), 0.035, 0.012, 0.6, 5, rnd(0.7, 1.05), 0.05));
        every('ah', 5, dt, () => fx.haze(_b.set(px + rnd(-2, 2), rnd(0.5, 3), pz + rnd(-2, 2)), rnd(3, 5), 1.2, 0.9 * k, 0.8)); } }

    // ---------------- shared levels
    const kf = Math.min(1, dt * 5); power += (pw - power) * kf; floorHeat += (fh - floorHeat) * kf; ray += (rayT - ray) * Math.min(1, dt * 8); exposure += (expT - exposure) * Math.min(1, dt * 1.6);
    LU.power.value = power; stage.U.heat.value = floorHeat; FU.uRay.value.z = ray; FU.uExposure.value = exposure;
    const beat = 0.5 + 0.5 * Math.sin(FXU.uTime.value * 3.1); coreCorona.position.copy(_a); coreCorona.scale.setScalar(0.5 + 0.55 * power + 0.08 * beat); coreCorona.material.uniforms.uHeat.value = 0.42 + 0.3 * power;
    lights.hold(0, _a, 0xff5a30, 1.4 + 5 * power + 0.5 * beat, 4.5); lights.under.intensity = 4 + 9 * power;
  }
  return { onPlay, update, seek, view: (n) => (META.clips[n] && META.clips[n].view) || 'battle' };
}
