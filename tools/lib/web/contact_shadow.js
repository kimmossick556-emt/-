// Soft contact shadow on the ground plane (after three.js' webgl_shadow_contact example).
// The casters are rendered from below with a depth material into a small render target,
// blurred twice and shown on a transparent plane. Works with skinning and morph targets
// and does not touch the asset's own materials.

import * as THREE from 'three';
import { HorizontalBlurShader } from 'three/addons/shaders/HorizontalBlurShader.js';
import { VerticalBlurShader } from 'three/addons/shaders/VerticalBlurShader.js';

/** Layer used to mark shadow casting meshes. */
export const SHADOW_LAYER = 3;

export class ContactShadow {
  /**
   * @param {THREE.WebGLRenderer} renderer
   * @param {THREE.Scene} scene
   * @param {{resolution?: number, opacity?: number, darkness?: number, blur?: number}} [options]
   */
  constructor(renderer, scene, { resolution = 512, opacity = 0.5, darkness = 1.4, blur = 2.6 } = {}) {
    this.renderer = renderer;
    this.scene = scene;
    this.blur = blur;
    this.enabled = true;

    const rtOptions = { depthBuffer: true, type: THREE.UnsignedByteType };
    this.target = new THREE.WebGLRenderTarget(resolution, resolution, rtOptions);
    this.targetBlur = new THREE.WebGLRenderTarget(resolution, resolution, { depthBuffer: false });
    this.target.texture.generateMipmaps = false;
    this.targetBlur.texture.generateMipmaps = false;

    this.group = new THREE.Group();
    this.group.name = 'contact-shadow';
    const geometry = new THREE.PlaneGeometry(1, 1).rotateX(Math.PI / 2);
    this.plane = new THREE.Mesh(geometry, new THREE.MeshBasicMaterial({
      map: this.target.texture, opacity, transparent: true, depthWrite: false, toneMapped: false,
    }));
    this.plane.renderOrder = -1;
    this.plane.scale.y = -1; // geometry was rotated to face down; flip it to face up
    this.blurPlane = new THREE.Mesh(geometry);
    this.blurPlane.visible = false;
    this.group.add(this.plane, this.blurPlane);

    this.camera = new THREE.OrthographicCamera(-0.5, 0.5, 0.5, -0.5, 0, 1);
    this.camera.rotation.x = Math.PI / 2; // look up from the ground
    this.camera.layers.set(SHADOW_LAYER);
    this.group.add(this.camera);
    scene.add(this.group);

    const uniform = { value: darkness };
    this.darkness = uniform;
    this.depthMaterial = new THREE.MeshDepthMaterial();
    this.depthMaterial.onBeforeCompile = (shader) => {
      shader.uniforms.shadowDarkness = uniform;
      const marker = 'gl_FragColor = vec4( vec3( 1.0 - fragCoordZ ), opacity );';
      if (!shader.fragmentShader.includes(marker)) console.warn('ContactShadow: depth shader changed, shadow falloff disabled');
      shader.fragmentShader = `uniform float shadowDarkness;\n${shader.fragmentShader.replace(
        marker,
        'gl_FragColor = vec4( vec3( 0.0 ), clamp( ( 1.0 - fragCoordZ ) * shadowDarkness, 0.0, 1.0 ) );',
      )}`;
    };
    this.depthMaterial.side = THREE.DoubleSide;

    this.hBlur = new THREE.ShaderMaterial(HorizontalBlurShader);
    this.vBlur = new THREE.ShaderMaterial(VerticalBlurShader);
    this.hBlur.depthTest = false;
    this.vBlur.depthTest = false;
  }

  /**
   * Mark the meshes below `root` that cast the contact shadow.
   * Alpha blended materials (wind ribbons, glow cards) are skipped.
   */
  setCasters(root) {
    root.traverse((o) => {
      if (!o.isMesh) return;
      const mats = Array.isArray(o.material) ? o.material : [o.material];
      const solid = mats.some((m) => m && !m.transparent);
      if (solid) o.layers.enable(SHADOW_LAYER);
      else o.layers.disable(SHADOW_LAYER);
    });
  }

  /**
   * Position and size the shadow.
   * @param {THREE.Vector3} center point on the ground below the subject
   * @param {number} size   side length of the square shadow plane
   * @param {number} height casters higher than this above the ground cast no shadow
   */
  fit(center, size, height) {
    this.group.position.copy(center);
    this.plane.scale.set(size, -1, size);
    this.blurPlane.scale.set(size, 1, size);
    this.camera.left = -size / 2; this.camera.right = size / 2;
    this.camera.top = size / 2; this.camera.bottom = -size / 2;
    this.camera.near = 0; this.camera.far = height;
    this.camera.updateProjectionMatrix();
    this.group.updateMatrixWorld(true);
  }

  set opacity(v) { this.plane.material.opacity = v; }
  get opacity() { return this.plane.material.opacity; }

  set visible(v) { this.group.visible = v; }
  get visible() { return this.group.visible; }

  _blurPass(amount) {
    const r = this.renderer;
    this.blurPlane.visible = true;
    this.blurPlane.material = this.hBlur;
    this.hBlur.uniforms.tDiffuse.value = this.target.texture;
    this.hBlur.uniforms.h.value = amount / 256;
    r.setRenderTarget(this.targetBlur);
    r.render(this.blurPlane, this.camera);
    this.blurPlane.material = this.vBlur;
    this.vBlur.uniforms.tDiffuse.value = this.targetBlur.texture;
    this.vBlur.uniforms.v.value = amount / 256;
    r.setRenderTarget(this.target);
    r.render(this.blurPlane, this.camera);
    this.blurPlane.visible = false;
  }

  /** Re-render the shadow texture for the current pose. Call before the main render. */
  update() {
    if (!this.enabled || !this.group.visible) return;
    const r = this.renderer;
    const scene = this.scene;
    const prevTarget = r.getRenderTarget();
    const prevBackground = scene.background;
    const prevOverride = scene.overrideMaterial;
    const prevAlpha = r.getClearAlpha();
    const prevAutoClear = r.autoClear;
    const planeVisible = this.plane.visible;
    scene.background = null;
    scene.overrideMaterial = this.depthMaterial;
    this.plane.visible = false;
    r.autoClear = true;
    r.setClearAlpha(0);
    r.setRenderTarget(this.target);
    r.render(scene, this.camera);
    scene.overrideMaterial = prevOverride;
    // blur layers must see the helper plane, which lives on the default layer
    this.camera.layers.set(0);
    this._blurPass(this.blur);
    this._blurPass(this.blur * 0.4);
    this.camera.layers.set(SHADOW_LAYER);
    this.plane.visible = planeVisible;
    scene.background = prevBackground;
    r.setClearAlpha(prevAlpha);
    r.autoClear = prevAutoClear;
    r.setRenderTarget(prevTarget);
  }

  dispose() {
    this.scene.remove(this.group);
    this.target.dispose();
    this.targetBlur.dispose();
    this.plane.geometry.dispose();
    this.plane.material.dispose();
    this.depthMaterial.dispose();
    this.hBlur.dispose();
    this.vBlur.dispose();
  }
}
