// The player stand-in: a blocky avatar (5 studs tall) that walks, flinches, gets thrown, chars and recovers.
import * as THREE from 'three';
import { TARGET } from './stage.js';

export function createDummy(stage) {
  const H = 3.6 / 2.5, u = H / 5.2;                               // lich is 2.5 avatars tall
  const g = new THREE.Group(), inner = new THREE.Group();
  const mat = (c) => new THREE.MeshStandardMaterial({ color: c, roughness: 0.6, metalness: 0.05, emissive: new THREE.Color(0, 0, 0) });
  const base = { torso: 0x6f7b8c, limb: 0xaeb4bd, leg: 0x454c58, head: 0xc6c9cf };
  const mats = { torso: mat(base.torso), limb: mat(base.limb), leg: mat(base.leg), head: mat(base.head) };
  const box = (parent, w, h, d, m, x, y, z) => { const b = new THREE.Mesh(new THREE.BoxGeometry(w * u, h * u, d * u), m); b.position.set(x * u, y * u, z * u); b.castShadow = true; b.receiveShadow = true; parent.add(b); return b; };
  const pivot = (x, y) => { const p = new THREE.Group(); p.position.set(x * u, y * u, 0); inner.add(p); return p; };
  const legL = pivot(-0.5, 2), legR = pivot(0.5, 2), armL = pivot(-1.5, 4), armR = pivot(1.5, 4);
  box(legL, 0.96, 2, 1, mats.leg, 0, -1, 0); box(legR, 0.96, 2, 1, mats.leg, 0, -1, 0); box(inner, 2, 2, 1, mats.torso, 0, 3, 0);
  box(armL, 0.96, 2, 1, mats.limb, 0, -1, 0); box(armR, 0.96, 2, 1, mats.limb, 0, -1, 0); const head = box(inner, 1.25, 1.2, 1.2, mats.head, 0, 4.62, 0);
  const eye = new THREE.MeshBasicMaterial({ color: 0x15181d });
  for (const x of [-0.22, 0.22]) { const e = new THREE.Mesh(new THREE.BoxGeometry(0.14 * u, 0.24 * u, 0.02 * u), eye); e.position.set(x * u, 4.72 * u, 0.61 * u); inner.add(e); }
  g.add(inner); g.position.copy(TARGET); g.rotation.y = Math.PI; stage.scene.add(g);

  const S = { z: TARGET.z, zGoal: TARGET.z, speed: 0, phase: 0, off: new THREE.Vector3(), vel: new THREE.Vector3(), air: false, tilt: 0, spin: 0, spinV: 0, flash: 0, char: 0, squash: 0, down: 0, stagger: 0 };
  const chest = new THREE.Vector3(), _c = new THREE.Color();
  const d = {
    g, H, chest,
    get z() { return S.z + S.off.z; }, get airborne() { return S.air; },
    walkTo(z, speed = 5) { S.zGoal = z; S.speed = speed; },
    /** str 0..2 knock-back, up = launch speed, burn = char amount */
    hit({ str = 0.5, up = 0, burn = 0.2, side = 0 } = {}) {
      S.flash = Math.max(S.flash, Math.min(1.6, str)); S.char = Math.min(1, S.char + burn); S.squash = Math.min(0.45, 0.25 * str);
      S.vel.z += 5.2 * str; S.vel.x += side * 3; S.stagger = 0.35 + 0.3 * str;
      if (up > 0) { S.vel.y = up; S.air = true; S.spinV = -(4 + 5 * str); }
      else S.tilt = Math.min(0.9, S.tilt + 0.45 * str); },
    reset() { S.z = S.zGoal = TARGET.z; S.off.set(0, 0, 0); S.vel.set(0, 0, 0); S.air = false; S.tilt = S.spin = S.spinV = S.flash = S.char = S.squash = S.down = S.stagger = 0; },
    update(dt) {
      // walking toward the goal (he faces the lich, so +z is "back")
      const dz = S.zGoal - S.z, moving = Math.abs(dz) > 0.02 && !S.air && S.down <= 0 && S.stagger <= 0;
      if (moving) { const st = Math.sign(dz) * Math.min(Math.abs(dz), S.speed * dt); S.z += st; S.phase += dt * (5 + S.speed * 1.6); }
      S.stagger = Math.max(0, S.stagger - dt);
      const sw = moving ? Math.sin(S.phase) * Math.min(0.9, 0.3 + S.speed * 0.09) : 0, k = Math.min(1, dt * 12);
      legL.rotation.x += (sw - legL.rotation.x) * k; legR.rotation.x += (-sw - legR.rotation.x) * k;
      const guard = S.stagger > 0 ? -1.9 : 0;                  // throws his arms up when struck
      armL.rotation.x += ((guard || -sw * 0.8) - armL.rotation.x) * k; armR.rotation.x += ((guard || sw * 0.8) - armR.rotation.x) * k;
      // knock-back / launch physics
      if (S.air) { S.vel.y -= 13 * dt; S.off.addScaledVector(S.vel, dt); S.spin += S.spinV * dt;
        if (S.off.y <= 0 && S.vel.y < 0) { S.off.y = 0; S.air = false; S.down = 0.75; S.vel.set(0, 0, S.vel.z * 0.3); S.spin = -Math.PI / 2; S.spinV = 0; stage.addTrauma(0.12); d.onLand && d.onLand(); } }
      else { S.off.x += S.vel.x * dt; S.off.z += S.vel.z * dt; const fr = Math.exp(-dt * 6); S.vel.x *= fr; S.vel.z *= fr;
        if (S.down > 0) { S.down -= dt; if (S.down <= 0.3) S.spin += (0 - S.spin) * Math.min(1, dt * 9); }
        else { S.spin += (0 - S.spin) * Math.min(1, dt * 8); if (S.stagger <= 0) { S.off.x += (0 - S.off.x) * Math.min(1, dt * 2.2); const back = Math.min(1, dt * 1.6); S.z += S.off.z * back; S.off.z -= S.off.z * back; } } }
      S.tilt *= Math.exp(-dt * 5); S.squash *= Math.exp(-dt * 9); S.flash *= Math.exp(-dt * 6); S.char = Math.max(0, S.char - dt * 0.12);
      g.position.set(S.off.x, S.off.y, S.z + S.off.z);
      inner.rotation.x = S.spin - S.tilt + (moving ? 0.08 * Math.sign(dz) * -1 : 0); inner.rotation.z = Math.sin(S.stagger * 40) * 0.05 * Math.min(1, S.stagger * 3);
      inner.scale.set(1 + S.squash * 0.6, 1 - S.squash, 1 + S.squash * 0.6); inner.position.y = S.air || S.down > 0.3 ? H * 0.5 * Math.abs(Math.sin(S.spin)) * 0.3 : 0;
      for (const kx in mats) { const m = mats[kx]; _c.setHex(base[kx]); m.color.copy(_c).multiplyScalar(1 - 0.82 * S.char); m.emissive.setRGB(S.flash * 1.9 + S.char * 0.25, S.flash * 0.42 + S.char * 0.03, S.flash * 0.12); }
      chest.set(g.position.x, g.position.y + H * 0.62, g.position.z);
    },
  };
  return d;
}
