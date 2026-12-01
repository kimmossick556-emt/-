// Neutral studio look shared by the headless renderer and the interactive viewer:
// image based lighting from three's RoomEnvironment plus one soft key light and a
// faint rim light. Asset materials are never replaced; this only lights them.

import * as THREE from 'three';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

export const TONE_MAPPINGS = {
  neutral: THREE.NeutralToneMapping,
  aces: THREE.ACESFilmicToneMapping,
  agx: THREE.AgXToneMapping,
  linear: THREE.LinearToneMapping,
  none: THREE.NoToneMapping,
};

/** Default lighting numbers (tuned so that white fur keeps shading detail). */
export const STUDIO_DEFAULTS = {
  tone: 'neutral',
  exposure: 1.0,
  envIntensity: 0.55,
  keyIntensity: 1.25,
  rimIntensity: 0.5,
  keyColor: 0xfff6ec,
  rimColor: 0xdfeaff,
};

/**
 * Create a WebGL renderer with sRGB output and the requested tone mapping.
 * The canvas is transparent (premultiplied alpha) so pages can put any backdrop behind it.
 */
export function createRenderer(canvas, { antialias = true, preserveDrawingBuffer = false, tone = STUDIO_DEFAULTS.tone, exposure = STUDIO_DEFAULTS.exposure, powerPreference = 'high-performance' } = {}) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias, alpha: true, premultipliedAlpha: true, preserveDrawingBuffer, powerPreference });
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = TONE_MAPPINGS[tone] ?? THREE.NeutralToneMapping;
  renderer.toneMappingExposure = exposure;
  renderer.setClearColor(0x000000, 0);
  return renderer;
}

/**
 * Add environment lighting and the key/rim lights to a scene.
 *
 * @param {THREE.WebGLRenderer} renderer
 * @param {THREE.Scene} scene
 * @param {object} [options] overrides of STUDIO_DEFAULTS
 * @returns {{key: THREE.DirectionalLight, rim: THREE.DirectionalLight, rig: THREE.Group,
 *            aim: (camera: THREE.Camera|null, target: THREE.Vector3, radius: number, yaw?: number) => void,
 *            dispose: () => void}}
 */
export function createStudio(renderer, scene, options = {}) {
  const o = { ...STUDIO_DEFAULTS, ...options };
  const pmrem = new THREE.PMREMGenerator(renderer);
  const room = new RoomEnvironment();
  const env = pmrem.fromScene(room, 0.04);
  room.dispose?.();
  pmrem.dispose();
  scene.environment = env.texture;
  scene.environmentIntensity = o.envIntensity;

  const rig = new THREE.Group();
  rig.name = 'studio-lights';
  const key = new THREE.DirectionalLight(o.keyColor, o.keyIntensity);
  const rim = new THREE.DirectionalLight(o.rimColor, o.rimIntensity);
  rig.add(key, key.target, rim, rim.target);
  scene.add(rig);

  // Light offsets relative to the viewing direction: key from the upper left of the
  // camera, rim from behind on the opposite side.
  const KEY = new THREE.Vector3(-0.55, 0.85, 0.75).normalize();
  const RIM = new THREE.Vector3(0.7, 0.55, -0.8).normalize();
  const basis = new THREE.Matrix4();
  const x = new THREE.Vector3(), y = new THREE.Vector3(), z = new THREE.Vector3();

  /**
   * Point the lights at `target`. With a camera the rig follows the view (every view of a
   * contact sheet is lit the same way); with `null` it stays fixed in world space with the
   * key light in front of the subject (+Z rotated about +Y by `yaw`).
   */
  function aim(camera, target, radius = 1, yaw = 0) {
    if (camera) {
      camera.updateMatrixWorld();
      basis.extractRotation(camera.matrixWorld);
      basis.extractBasis(x, y, z);
    } else {
      x.set(Math.cos(yaw), 0, -Math.sin(yaw)); y.set(0, 1, 0); z.set(Math.sin(yaw), 0, Math.cos(yaw));
    }
    const place = (light, offset) => {
      light.position.copy(target)
        .addScaledVector(x, offset.x * radius * 4)
        .addScaledVector(y, offset.y * radius * 4)
        .addScaledVector(z, offset.z * radius * 4);
      light.target.position.copy(target);
      light.target.updateMatrixWorld();
      light.updateMatrixWorld();
    };
    place(key, KEY);
    place(rim, RIM);
  }
  aim(null, new THREE.Vector3(), 1);

  return {
    key,
    rim,
    rig,
    aim,
    dispose() {
      scene.remove(rig);
      env.dispose();
      if (scene.environment === env.texture) scene.environment = null;
    },
  };
}
