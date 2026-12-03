// Browser-side helpers shared by the headless render harness and the shipped viewer.
// Pure three.js, no DOM access apart from what three itself needs.

import * as THREE from 'three';

/**
 * Named camera presets in "creature space": +Z = creature front (face), +X = creature's
 * left side, +Y = up. `dir` points from the subject towards the camera.
 *
 * left/right follow the design sheets: "left" shows the creature's left flank
 * (it looks towards the left edge of the image), "right" the opposite.
 * top: the face points to the bottom of the image, bottom: the face points up
 * (third-angle projection around the front view).
 * hero34 matches the hero illustration (head on the left, tail trailing to the right);
 * back34 is the diametrically opposite camera.
 */
export const VIEW_PRESETS = {
  front: { dir: [0, 0, 1], up: [0, 1, 0] },
  back: { dir: [0, 0, -1], up: [0, 1, 0] },
  left: { dir: [1, 0, 0], up: [0, 1, 0] },
  right: { dir: [-1, 0, 0], up: [0, 1, 0] },
  top: { dir: [0, 1, 0], up: [0, 0, -1] },
  bottom: { dir: [0, -1, 0], up: [0, 0, 1] },
  hero34: { dir: [0.62, 0.3, 0.72], up: [0, 1, 0] },
  back34: { dir: [-0.62, 0.3, -0.72], up: [0, 1, 0] },
};

/** Rotation about +Y (radians) that maps creature space onto world space for a front axis. */
export const FRONT_AXIS_YAW = { '+z': 0, '-z': Math.PI, '+x': Math.PI / 2, '-x': -Math.PI / 2 };

/**
 * Resolve a view name into world-space camera direction and up vector.
 * Besides the presets, `az<deg>el<deg>` is accepted (azimuth from the front towards
 * the creature's left, elevation above the horizon), e.g. `az30el15`.
 *
 * @param {string} name
 * @param {string} frontAxis one of '+z', '-z', '+x', '-x', or a yaw in degrees (from +Z towards +X)
 * @returns {{dir: THREE.Vector3, up: THREE.Vector3}|null}
 */
export function resolveView(name, frontAxis = '+z') {
  let preset = VIEW_PRESETS[name];
  if (!preset) {
    const m = /^az(-?\d+(?:\.\d+)?)el(-?\d+(?:\.\d+)?)$/i.exec(name);
    if (!m) return null;
    const az = THREE.MathUtils.degToRad(Number(m[1]));
    const el = THREE.MathUtils.degToRad(Number(m[2]));
    preset = { dir: [Math.sin(az) * Math.cos(el), Math.sin(el), Math.cos(az) * Math.cos(el)], up: [0, 1, 0] };
    if (Math.abs(Math.cos(el)) < 1e-4) preset.up = [0, 0, el > 0 ? -1 : 1];
  }
  // a number is a yaw in degrees from +Z towards +X, for models that face a diagonal
  const yaw = FRONT_AXIS_YAW[frontAxis] ?? (Number.isFinite(Number(frontAxis)) ? THREE.MathUtils.degToRad(Number(frontAxis)) : 0);
  const q = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), yaw);
  return {
    dir: new THREE.Vector3(...preset.dir).normalize().applyQuaternion(q),
    up: new THREE.Vector3(...preset.up).normalize().applyQuaternion(q),
  };
}

/** True when the object and all its ancestors are visible. */
export function isVisibleInTree(object) {
  for (let o = object; o; o = o.parent) if (!o.visible) return false;
  return true;
}

/** Original (unsanitized) glTF node name of an object. */
export function originalName(object) {
  return object.userData?.name || object.userData?.originalName || object.name || '';
}

/** LOD level encoded in a node name such as `Body_LOD2`, else null. */
export function lodLevelOfName(name) {
  const m = /_LOD([0-9])(?:[._ ].*)?$/i.exec(name || '');
  return m ? Number(m[1]) : null;
}

/**
 * Find LOD nodes (`*_LOD0` .. `*_LOD9`) below root.
 * @returns {{levels: number[], nodes: Map<number, THREE.Object3D[]>}}
 */
export function findLods(root) {
  const nodes = new Map();
  root.traverse((o) => {
    const l = lodLevelOfName(originalName(o));
    if (l === null) return;
    // nested LOD names (a child of an LOD node) follow their ancestor
    for (let p = o.parent; p; p = p.parent) if (lodLevelOfName(originalName(p)) !== null) return;
    if (!nodes.has(l)) nodes.set(l, []);
    nodes.get(l).push(o);
  });
  return { levels: [...nodes.keys()].sort((a, b) => a - b), nodes };
}

/** Show exactly one LOD level (or every level when `level` is null). */
export function showLod(lods, level) {
  for (const [l, list] of lods.nodes) for (const o of list) o.visible = level === null || l === level;
}

/** Triangle count of one mesh (index or position based). */
export function meshTriangles(mesh) {
  const g = mesh.geometry;
  if (!g) return 0;
  const n = g.index ? g.index.count : g.attributes.position ? g.attributes.position.count : 0;
  return Math.floor(n / 3);
}

/** Sum triangles / vertices / mesh count of all (optionally only visible) meshes. */
export function countGeometry(root, { visibleOnly = false } = {}) {
  const out = { meshes: 0, skinnedMeshes: 0, triangles: 0, vertices: 0 };
  root.traverse((o) => {
    if (!o.isMesh) return;
    if (visibleOnly && !isVisibleInTree(o)) return;
    out.meshes++;
    if (o.isSkinnedMesh) out.skinnedMeshes++;
    out.triangles += meshTriangles(o);
    out.vertices += o.geometry?.attributes?.position?.count || 0;
  });
  return out;
}

/** Union of morph target names with the meshes carrying them. */
export function collectMorphTargets(root) {
  const map = new Map();
  root.traverse((o) => {
    if (!o.isMesh || !o.morphTargetDictionary || !o.morphTargetInfluences) return;
    for (const [name, index] of Object.entries(o.morphTargetDictionary)) {
      if (!map.has(name)) map.set(name, []);
      map.get(name).push({ mesh: o, index });
    }
  });
  return map;
}

/** Set a morph target by name on every mesh that has it. Returns false if unknown. */
export function setMorph(morphs, name, value) {
  const list = morphs.get(name);
  if (!list) return false;
  for (const { mesh, index } of list) mesh.morphTargetInfluences[index] = value;
  return true;
}

/**
 * World-space positions of every vertex of the visible meshes in their CURRENT pose
 * (morph targets and skinning applied on the CPU).
 * @returns {Float32Array} xyz triples
 */
export function posedWorldPositions(root) {
  root.updateMatrixWorld(true);
  const meshes = [];
  let total = 0;
  root.traverse((o) => {
    if (!o.isMesh || !o.geometry?.attributes?.position || !isVisibleInTree(o)) return;
    meshes.push(o);
    total += o.geometry.attributes.position.count;
  });
  const out = new Float32Array(total * 3);
  const v = new THREE.Vector3();
  let k = 0;
  for (const mesh of meshes) {
    const n = mesh.geometry.attributes.position.count;
    for (let i = 0; i < n; i++) {
      mesh.getVertexPosition(i, v);
      v.applyMatrix4(mesh.matrixWorld);
      out[k++] = v.x; out[k++] = v.y; out[k++] = v.z;
    }
  }
  return out;
}

/** Axis aligned box of a flat xyz array. */
export function boxOfPoints(points, box = new THREE.Box3()) {
  box.makeEmpty();
  const v = new THREE.Vector3();
  for (let i = 0; i < points.length; i += 3) box.expandByPoint(v.set(points[i], points[i + 1], points[i + 2]));
  return box;
}

/**
 * Place a perspective or orthographic camera so that all `points` fit the image.
 * The projected extent is centred, so the subject uses the frame as well as possible.
 *
 * @param {THREE.Camera} camera
 * @param {Float32Array[]} pointSets xyz arrays (several poses may be passed)
 * @param {{dir: THREE.Vector3, up: THREE.Vector3}} view
 * @param {{aspect?: number, margin?: number}} options margin = empty border fraction per side
 * @returns {{target: THREE.Vector3, distance: number}}
 */
export function frameCamera(camera, pointSets, view, { aspect = 1, margin = 0.06 } = {}) {
  const dir = view.dir.clone().normalize();
  const right = new THREE.Vector3().crossVectors(view.up, dir).normalize();
  const up = new THREE.Vector3().crossVectors(dir, right).normalize();
  // extents in camera axes (x right, y up, z towards camera)
  let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity, z0 = Infinity, z1 = -Infinity;
  for (const pts of pointSets) {
    for (let i = 0; i < pts.length; i += 3) {
      const px = pts[i], py = pts[i + 1], pz = pts[i + 2];
      const x = px * right.x + py * right.y + pz * right.z;
      const y = px * up.x + py * up.y + pz * up.z;
      const z = px * dir.x + py * dir.y + pz * dir.z;
      if (x < x0) x0 = x; if (x > x1) x1 = x;
      if (y < y0) y0 = y; if (y > y1) y1 = y;
      if (z < z0) z0 = z; if (z > z1) z1 = z;
    }
  }
  if (!Number.isFinite(x0)) { x0 = y0 = z0 = -0.5; x1 = y1 = z1 = 0.5; }
  const fill = 1 - 2 * margin;
  let cx = (x0 + x1) / 2, cy = (y0 + y1) / 2;
  const cz = (z0 + z1) / 2;
  const depth = Math.max(z1 - z0, 1e-6);
  let distance;
  if (camera.isOrthographicCamera) {
    const halfH = Math.max((y1 - y0) / 2, (x1 - x0) / 2 / aspect, 1e-6) / fill;
    camera.top = halfH; camera.bottom = -halfH;
    camera.left = -halfH * aspect; camera.right = halfH * aspect;
    distance = depth * 2 + 1;
    camera.near = distance - (z1 - cz) - depth * 0.5 - 0.01;
    camera.far = distance + (cz - z0) + depth * 0.5 + 0.01;
    camera.near = Math.max(camera.near, 1e-3);
  } else {
    const tanV = Math.tan(THREE.MathUtils.degToRad(camera.fov) / 2) * fill;
    const tanH = tanV * aspect;
    distance = 0;
    // Perspective makes the projected centre depend on distance: iterate a few times.
    for (let iter = 0; iter < 6; iter++) {
      let need = 0;
      let sx0 = Infinity, sx1 = -Infinity, sy0 = Infinity, sy1 = -Infinity;
      for (const pts of pointSets) {
        for (let i = 0; i < pts.length; i += 3) {
          const px = pts[i], py = pts[i + 1], pz = pts[i + 2];
          const x = px * right.x + py * right.y + pz * right.z - cx;
          const y = px * up.x + py * up.y + pz * up.z - cy;
          const z = px * dir.x + py * dir.y + pz * dir.z - cz;
          const d = z + Math.max(Math.abs(x) / tanH, Math.abs(y) / tanV);
          if (d > need) need = d;
          if (distance > 0) {
            const w = distance - z;
            const sx = x / w, sy = y / w;
            if (sx < sx0) sx0 = sx; if (sx > sx1) sx1 = sx;
            if (sy < sy0) sy0 = sy; if (sy > sy1) sy1 = sy;
          }
        }
      }
      if (distance > 0 && Number.isFinite(sx0)) {
        // shift the target towards the centre of the projected extent
        cx += ((sx0 + sx1) / 2) * distance;
        cy += ((sy0 + sy1) / 2) * distance;
      }
      distance = Math.max(need, 1e-4);
    }
    // final pass with the settled centre
    let need = 0;
    for (const pts of pointSets) {
      for (let i = 0; i < pts.length; i += 3) {
        const px = pts[i], py = pts[i + 1], pz = pts[i + 2];
        const x = px * right.x + py * right.y + pz * right.z - cx;
        const y = px * up.x + py * up.y + pz * up.z - cy;
        const z = px * dir.x + py * dir.y + pz * dir.z - cz;
        const d = z + Math.max(Math.abs(x) / tanH, Math.abs(y) / tanV);
        if (d > need) need = d;
      }
    }
    distance = Math.max(need, 1e-4);
    camera.aspect = aspect;
    camera.near = Math.max((distance - (z1 - cz)) * 0.5, distance * 0.005, 1e-4);
    camera.far = (distance + (cz - z0)) * 2 + depth;
  }
  const target = new THREE.Vector3()
    .addScaledVector(right, cx)
    .addScaledVector(up, cy)
    .addScaledVector(dir, cz);
  camera.position.copy(target).addScaledVector(dir, distance);
  camera.up.copy(up);
  camera.lookAt(target);
  camera.updateProjectionMatrix();
  camera.updateMatrixWorld(true);
  return { target, distance };
}

/**
 * Guess which horizontal axis the creature faces from node names
 * (eyes / nose / head versus tail). Purely advisory.
 * @returns {{axis: string, confidence: number, evidence: string}|null}
 */
export function guessFrontAxis(root, box) {
  root.updateMatrixWorld(true);
  const face = [];
  const tail = [];
  const v = new THREE.Vector3();
  root.traverse((o) => {
    const n = originalName(o).toLowerCase();
    if (!n) return;
    if (/(^|[^a-z])(eye|nose|snout|muzzle|mouth|face|jaw)/.test(n) || /(eye|nose|mouth)[._ ]?[lr]?$/.test(n)) {
      face.push(o.isMesh ? boxCenterOfMesh(o) : o.getWorldPosition(v.clone()));
    } else if (/tail/.test(n)) {
      tail.push(o.isMesh ? boxCenterOfMesh(o) : o.getWorldPosition(v.clone()));
    }
  });
  const mean = (list) => list.reduce((a, p) => a.add(p), new THREE.Vector3()).multiplyScalar(1 / list.length);
  const center = box.getCenter(new THREE.Vector3());
  const size = box.getSize(new THREE.Vector3());
  const scale = Math.max(size.x, size.z, 1e-6);
  let d = null;
  let evidence = '';
  if (face.length && tail.length) { d = mean(face).sub(mean(tail)); evidence = `face nodes (${face.length}) vs tail nodes (${tail.length})`; }
  else if (face.length) { d = mean(face).sub(center); evidence = `face nodes (${face.length}) vs bbox centre`; }
  else if (tail.length) { d = center.clone().sub(mean(tail)); evidence = `bbox centre vs tail nodes (${tail.length})`; }
  if (!d) return null;
  d.y = 0;
  const ax = Math.abs(d.x) > Math.abs(d.z) ? (d.x > 0 ? '+x' : '-x') : (d.z > 0 ? '+z' : '-z');
  const major = Math.max(Math.abs(d.x), Math.abs(d.z));
  const minor = Math.min(Math.abs(d.x), Math.abs(d.z));
  const confidence = Math.min(1, major / scale / 0.1) * (major > 0 ? 1 - minor / major : 0);
  return { axis: ax, confidence: Math.round(confidence * 100) / 100, evidence };
}

function boxCenterOfMesh(mesh) {
  const g = mesh.geometry;
  if (!g.boundingBox) g.computeBoundingBox();
  return g.boundingBox.getCenter(new THREE.Vector3()).applyMatrix4(mesh.matrixWorld);
}

/** Describe a texture for stats output. */
function textureInfo(tex) {
  const img = tex.image || tex.source?.data;
  return { name: tex.name || null, width: img?.width ?? null, height: img?.height ?? null, colorSpace: tex.colorSpace || null };
}

const MATERIAL_MAPS = ['map', 'normalMap', 'roughnessMap', 'metalnessMap', 'aoMap', 'emissiveMap', 'alphaMap', 'specularMap', 'bumpMap'];

/** Unique materials below root. */
export function collectMaterials(root) {
  const set = new Set();
  root.traverse((o) => {
    if (!o.isMesh && !o.isLine && !o.isPoints) return;
    for (const m of Array.isArray(o.material) ? o.material : [o.material]) if (m) set.add(m);
  });
  return [...set];
}

/**
 * Summary of what three.js actually loaded (independent of the static file analysis).
 * @param {THREE.Object3D} root
 * @param {THREE.AnimationClip[]} clips
 */
export function describeModel(root, clips = []) {
  const bones = new Set();
  const skeletons = new Set();
  const meshes = [];
  let maxDepth = 0;
  const depthOf = (o) => { let d = 0; for (let p = o; p && p !== root.parent; p = p.parent) d++; return d; };
  root.traverse((o) => {
    maxDepth = Math.max(maxDepth, depthOf(o));
    if (o.isBone) bones.add(o);
    if (o.isSkinnedMesh && o.skeleton) { skeletons.add(o.skeleton); o.skeleton.bones.forEach((b) => bones.add(b)); }
    if (o.isMesh) {
      const g = o.geometry;
      meshes.push({
        name: originalName(o),
        triangles: meshTriangles(o),
        vertices: g.attributes.position?.count || 0,
        skinned: !!o.isSkinnedMesh,
        attributes: Object.keys(g.attributes),
        morphTargets: o.morphTargetDictionary ? Object.keys(o.morphTargetDictionary) : [],
        material: (Array.isArray(o.material) ? o.material : [o.material]).map((m) => m?.name || '').join(','),
        lod: (() => { for (let p = o; p; p = p.parent) { const l = lodLevelOfName(originalName(p)); if (l !== null) return l; } return null; })(),
      });
    }
  });
  const materials = collectMaterials(root).map((m) => {
    const maps = {};
    for (const k of MATERIAL_MAPS) if (m[k]) maps[k] = textureInfo(m[k]);
    return {
      name: m.name || '',
      type: m.type,
      transparent: !!m.transparent,
      opacity: m.opacity,
      alphaTest: m.alphaTest || 0,
      depthWrite: m.depthWrite,
      side: m.side === THREE.DoubleSide ? 'double' : m.side === THREE.BackSide ? 'back' : 'front',
      vertexColors: !!m.vertexColors,
      color: m.color ? m.color.toArray().map((x) => Math.round(x * 1000) / 1000) : null,
      emissive: m.emissive ? m.emissive.toArray().map((x) => Math.round(x * 1000) / 1000) : null,
      emissiveIntensity: m.emissiveIntensity ?? null,
      roughness: m.roughness ?? null,
      metalness: m.metalness ?? null,
      maps,
    };
  });
  const textures = new Map();
  for (const m of collectMaterials(root)) for (const k of MATERIAL_MAPS) if (m[k]) textures.set(m[k].uuid, textureInfo(m[k]));
  const morphs = collectMorphTargets(root);
  const lods = findLods(root);
  const geo = countGeometry(root);
  const lodStats = {};
  for (const level of lods.levels) {
    let tris = 0;
    for (const node of lods.nodes.get(level)) node.traverse((o) => { if (o.isMesh) tris += meshTriangles(o); });
    lodStats[`LOD${level}`] = { nodes: lods.nodes.get(level).map(originalName), triangles: tris };
  }
  return {
    meshes: geo.meshes,
    skinnedMeshes: geo.skinnedMeshes,
    triangles: geo.triangles,
    vertices: geo.vertices,
    bones: bones.size,
    skeletons: skeletons.size,
    boneNames: [...bones].map(originalName),
    hierarchyDepth: maxDepth,
    animations: clips.map((c) => ({ name: c.name, duration: c.duration, tracks: c.tracks.length })),
    morphTargets: [...morphs.keys()],
    morphDictionary: Object.fromEntries(meshes.filter((m) => m.morphTargets.length).map((m) => [m.name, m.morphTargets])),
    lods: lods.levels.length ? lodStats : null,
    materials,
    textures: [...textures.values()],
    meshList: meshes,
  };
}

/** Plain-object version of a Box3 for JSON output. */
export function boxToJson(box) {
  if (box.isEmpty()) return null;
  const size = box.getSize(new THREE.Vector3());
  const center = box.getCenter(new THREE.Vector3());
  const r = (v) => v.toArray().map((x) => Math.round(x * 1e5) / 1e5);
  return { min: r(box.min), max: r(box.max), size: r(size), center: r(center) };
}
