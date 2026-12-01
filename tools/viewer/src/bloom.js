// Optional, subtle glow for emissive parts only.
//
// The asset's materials are not modified: for the glow buffer every mesh is drawn with a
// temporary unlit stand-in that outputs just its emissive colour (black for everything
// else, so occlusion stays correct). That buffer is blurred with three's UnrealBloomPass
// and added on top of the normal render.

import * as THREE from 'three';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { FullScreenQuad } from 'three/addons/postprocessing/Pass.js';

/** True when the material emits light. */
export function isEmissive(material) {
  if (!material || !material.emissive) return false;
  const e = material.emissive;
  return (e.r + e.g + e.b) * (material.emissiveIntensity ?? 1) > 1e-4;
}

export class EmissiveBloom {
  /**
   * @param {THREE.WebGLRenderer} renderer
   * @param {{strength?: number, radius?: number, scale?: number}} [options]
   */
  constructor(renderer, { strength = 0.85, radius = 0.5, scale = 0.5 } = {}) {
    this.renderer = renderer;
    this.scale = scale;
    this.target = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, depthBuffer: true });
    this.pass = new UnrealBloomPass(new THREE.Vector2(4, 4), strength, radius, 0);
    this.quad = new FullScreenQuad(new THREE.MeshBasicMaterial({
      map: this.pass.renderTargetsHorizontal[0].texture,
      blending: THREE.CustomBlending,
      blendEquation: THREE.AddEquation,
      blendSrc: THREE.OneFactor,
      blendDst: THREE.OneFactor,
      blendSrcAlpha: THREE.ZeroFactor,
      blendDstAlpha: THREE.OneFactor,
      depthTest: false,
      depthWrite: false,
      toneMapped: false,
      transparent: true,
    }));
    this.black = new THREE.MeshBasicMaterial({ color: 0x000000 });
    this.standIns = new Map();
  }

  static supported(renderer) {
    return renderer.capabilities.isWebGL2 && (renderer.extensions.has('EXT_color_buffer_float') || renderer.extensions.has('EXT_color_buffer_half_float'));
  }

  setSize(width, height) {
    const w = Math.max(2, Math.round(width * this.scale));
    const h = Math.max(2, Math.round(height * this.scale));
    this.target.setSize(w, h);
    this.pass.setSize(w, h);
  }

  /** Stand-in material for the glow buffer (null = hide the mesh). */
  _standIn(material) {
    if (this.standIns.has(material)) return this.standIns.get(material);
    let m;
    if (isEmissive(material)) {
      m = new THREE.MeshBasicMaterial({
        color: material.emissive.clone().multiplyScalar(material.emissiveIntensity ?? 1),
        map: material.emissiveMap || null,
        side: material.side,
        toneMapped: false,
      });
      if (material.transparent) {
        m.transparent = true;
        m.opacity = material.opacity;
        m.blending = THREE.AdditiveBlending;
        m.depthWrite = false;
      }
    } else if (material.transparent) {
      m = null; // see-through, non-glowing parts neither glow nor hide the glow behind them
    } else {
      m = this.black;
    }
    this.standIns.set(material, m);
    return m;
  }

  /**
   * Render the glow buffer for the current frame.
   * @param {THREE.Scene} scene
   * @param {THREE.Camera} camera
   * @param {THREE.Object3D} root   model root (only its meshes take part)
   * @param {THREE.Object3D[]} hide helpers to hide during the pass
   */
  update(scene, camera, root, hide = []) {
    const r = this.renderer;
    const restore = [];
    root.traverse((o) => {
      if (!o.isMesh) return;
      const single = !Array.isArray(o.material);
      const mapped = (single ? [o.material] : o.material).map((m) => this._standIn(m));
      restore.push([o, o.material, o.visible]);
      if (mapped.every((m) => m === null)) o.visible = false;
      else o.material = single ? mapped[0] : mapped.map((m) => m || this.black);
    });
    const hidden = hide.filter((h) => h && h.visible);
    hidden.forEach((h) => { h.visible = false; });
    const prevTarget = r.getRenderTarget();
    const prevAutoClear = r.autoClear;
    const prevEnv = scene.environment;
    r.autoClear = true;
    r.setRenderTarget(this.target);
    r.render(scene, camera);
    for (const [o, material, visible] of restore) { o.material = material; o.visible = visible; }
    hidden.forEach((h) => { h.visible = true; });
    scene.environment = prevEnv;
    this.pass.render(r, null, this.target, 0, false);
    r.setRenderTarget(prevTarget);
    r.autoClear = prevAutoClear;
  }

  /** Add the glow on top of whatever is in the current render target. */
  composite() {
    const r = this.renderer;
    const prevAutoClear = r.autoClear;
    r.autoClear = false;
    this.quad.render(r);
    r.autoClear = prevAutoClear;
  }

  dispose() {
    this.target.dispose();
    this.pass.dispose();
    this.quad.dispose();
    for (const m of this.standIns.values()) if (m && m !== this.black) m.dispose();
    this.black.dispose();
  }
}
