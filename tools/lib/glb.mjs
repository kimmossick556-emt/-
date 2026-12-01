// Static glTF 2.0 / GLB reading helpers (no browser, no three.js).
//
// Everything here works on the raw JSON + binary buffers so the results are an
// independent cross-check of what three.js (render_glb.mjs) reports.

import fs from 'node:fs';
import path from 'node:path';

const GLB_MAGIC = 0x46546c67; // 'glTF'
const CHUNK_JSON = 0x4e4f534a;
const CHUNK_BIN = 0x004e4942;

export const COMPONENT = {
  5120: { name: 'BYTE', size: 1, array: Int8Array, max: 127 },
  5121: { name: 'UNSIGNED_BYTE', size: 1, array: Uint8Array, max: 255 },
  5122: { name: 'SHORT', size: 2, array: Int16Array, max: 32767 },
  5123: { name: 'UNSIGNED_SHORT', size: 2, array: Uint16Array, max: 65535 },
  5125: { name: 'UNSIGNED_INT', size: 4, array: Uint32Array, max: 4294967295 },
  5126: { name: 'FLOAT', size: 4, array: Float32Array, max: 1 },
};

export const TYPE_SIZE = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4, MAT2: 4, MAT3: 9, MAT4: 16 };

export const PRIMITIVE_MODE = ['POINTS', 'LINES', 'LINE_LOOP', 'LINE_STRIP', 'TRIANGLES', 'TRIANGLE_STRIP', 'TRIANGLE_FAN'];

/**
 * Load a .glb or .gltf file.
 * @param {string} file
 * @returns {{json: object, buffers: (Uint8Array|null)[], kind: 'glb'|'gltf', file: string, baseDir: string, fileSize: number}}
 */
export function readGltf(file) {
  const bytes = fs.readFileSync(file);
  const baseDir = path.dirname(path.resolve(file));
  let json;
  let glbBin = null;
  let kind = 'gltf';
  if (bytes.length >= 12 && bytes.readUInt32LE(0) === GLB_MAGIC) {
    kind = 'glb';
    const version = bytes.readUInt32LE(4);
    if (version !== 2) throw new Error(`unsupported GLB version ${version}`);
    const total = Math.min(bytes.readUInt32LE(8), bytes.length);
    let off = 12;
    while (off + 8 <= total) {
      const len = bytes.readUInt32LE(off);
      const type = bytes.readUInt32LE(off + 4);
      const start = off + 8;
      if (type === CHUNK_JSON) json = JSON.parse(bytes.toString('utf8', start, start + len));
      else if (type === CHUNK_BIN && !glbBin) glbBin = new Uint8Array(bytes.buffer, bytes.byteOffset + start, len);
      off = start + len;
    }
    if (!json) throw new Error('GLB has no JSON chunk');
  } else {
    json = JSON.parse(bytes.toString('utf8'));
  }
  const buffers = (json.buffers || []).map((b, i) => {
    if (b.uri === undefined) return i === 0 ? glbBin : null;
    return readUri(b.uri, baseDir);
  });
  return { json, buffers, kind, file: path.resolve(file), baseDir, fileSize: bytes.length };
}

/** Resolve a data: URI or a relative file URI into bytes (null if missing). */
export function readUri(uri, baseDir) {
  if (uri.startsWith('data:')) {
    const comma = uri.indexOf(',');
    const meta = uri.slice(5, comma);
    const data = uri.slice(comma + 1);
    return new Uint8Array(meta.endsWith(';base64') ? Buffer.from(data, 'base64') : Buffer.from(decodeURIComponent(data), 'utf8'));
  }
  const p = path.join(baseDir, decodeURIComponent(uri));
  if (!fs.existsSync(p)) return null;
  const b = fs.readFileSync(p);
  return new Uint8Array(b.buffer, b.byteOffset, b.length);
}

/** Bytes of a bufferView (or null when the buffer is unavailable). */
export function bufferViewBytes(doc, index) {
  const bv = doc.json.bufferViews[index];
  const buf = doc.buffers[bv.buffer];
  if (!buf) return null;
  return buf.subarray(bv.byteOffset || 0, (bv.byteOffset || 0) + bv.byteLength);
}

/** Copy `count` items of `itemSize` components from a bufferView into `target`. */
function fillFromView(doc, target, bvIndex, byteOffset, count, componentType, itemSize) {
  const comp = COMPONENT[componentType];
  const bv = doc.json.bufferViews[bvIndex];
  const buf = doc.buffers[bv.buffer];
  if (!buf) return;
  const base = buf.byteOffset + (bv.byteOffset || 0) + (byteOffset || 0);
  const stride = bv.byteStride || comp.size * itemSize;
  if (stride === comp.size * itemSize && base % comp.size === 0) {
    target.set(new comp.array(buf.buffer, base, count * itemSize));
    return;
  }
  const dv = new DataView(buf.buffer, base);
  const get = {
    5120: (o) => dv.getInt8(o),
    5121: (o) => dv.getUint8(o),
    5122: (o) => dv.getInt16(o, true),
    5123: (o) => dv.getUint16(o, true),
    5125: (o) => dv.getUint32(o, true),
    5126: (o) => dv.getFloat32(o, true),
  }[componentType];
  for (let i = 0; i < count; i++) for (let k = 0; k < itemSize; k++) target[i * itemSize + k] = get(i * stride + k * comp.size);
}

/**
 * Read an accessor into a flat typed array (de-interleaved, sparse applied).
 * Integer data are returned as stored; use `normalize: true` to get floats for
 * normalized integer accessors (weights, colors, UVs).
 *
 * @returns {{array: ArrayLike<number>, count: number, itemSize: number, componentType: string, normalized: boolean}}
 */
export function readAccessor(doc, index, { normalize = false } = {}) {
  const acc = doc.json.accessors[index];
  const comp = COMPONENT[acc.componentType];
  const itemSize = TYPE_SIZE[acc.type];
  const count = acc.count;
  const n = count * itemSize;
  let array = new comp.array(n);
  if (acc.bufferView !== undefined) fillFromView(doc, array, acc.bufferView, acc.byteOffset, count, acc.componentType, itemSize);
  if (acc.sparse) {
    const sp = acc.sparse;
    const idx = new COMPONENT[sp.indices.componentType].array(sp.count);
    fillFromView(doc, idx, sp.indices.bufferView, sp.indices.byteOffset, sp.count, sp.indices.componentType, 1);
    const vals = new comp.array(sp.count * itemSize);
    fillFromView(doc, vals, sp.values.bufferView, sp.values.byteOffset, sp.count, acc.componentType, itemSize);
    for (let i = 0; i < sp.count; i++) for (let k = 0; k < itemSize; k++) array[idx[i] * itemSize + k] = vals[i * itemSize + k];
  }
  if (normalize && acc.normalized && acc.componentType !== 5126) {
    const f = new Float32Array(n);
    const signed = acc.componentType === 5120 || acc.componentType === 5122;
    for (let i = 0; i < n; i++) f[i] = signed ? Math.max(array[i] / comp.max, -1) : array[i] / comp.max;
    array = f;
  }
  return { array, count, itemSize, componentType: comp.name, normalized: !!acc.normalized };
}

/**
 * Detect pixel size of an encoded image from its header.
 * Supports PNG, JPEG, WebP (VP8/VP8L/VP8X), KTX2 and GIF.
 * @returns {{format: string, width: number, height: number}|null}
 */
export function imageSize(bytes) {
  if (!bytes || bytes.length < 16) return null;
  const dv = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  if (dv.getUint32(0) === 0x89504e47) {
    return { format: 'png', width: dv.getUint32(16), height: dv.getUint32(20) };
  }
  if (bytes[0] === 0xff && bytes[1] === 0xd8) {
    let off = 2;
    while (off + 9 < bytes.length) {
      if (bytes[off] !== 0xff) { off++; continue; }
      const marker = bytes[off + 1];
      if (marker === 0xff) { off++; continue; }
      if ((marker >= 0xc0 && marker <= 0xcf) && marker !== 0xc4 && marker !== 0xc8 && marker !== 0xcc) {
        return { format: 'jpeg', width: dv.getUint16(off + 7), height: dv.getUint16(off + 5) };
      }
      if (marker === 0xd8 || (marker >= 0xd0 && marker <= 0xd7) || marker === 0x01) { off += 2; continue; }
      off += 2 + dv.getUint16(off + 2);
    }
    return { format: 'jpeg', width: 0, height: 0 };
  }
  const tag = String.fromCharCode(...bytes.subarray(0, 4));
  if (tag === 'RIFF' && String.fromCharCode(...bytes.subarray(8, 12)) === 'WEBP') {
    const fourcc = String.fromCharCode(...bytes.subarray(12, 16));
    if (fourcc === 'VP8X') {
      return { format: 'webp', width: 1 + (bytes[24] | (bytes[25] << 8) | (bytes[26] << 16)), height: 1 + (bytes[27] | (bytes[28] << 8) | (bytes[29] << 16)) };
    }
    if (fourcc === 'VP8L') {
      const b = dv.getUint32(21, true);
      return { format: 'webp', width: 1 + (b & 0x3fff), height: 1 + ((b >> 14) & 0x3fff) };
    }
    if (fourcc === 'VP8 ') {
      return { format: 'webp', width: dv.getUint16(26, true) & 0x3fff, height: dv.getUint16(28, true) & 0x3fff };
    }
  }
  if (bytes[0] === 0xab && tag.slice(1) === 'KTX' && bytes[5] === 0x30) {
    return { format: 'ktx2', width: dv.getUint32(20, true), height: dv.getUint32(24, true) };
  }
  if (tag.startsWith('GIF8')) return { format: 'gif', width: dv.getUint16(6, true), height: dv.getUint16(8, true) };
  return null;
}

/** Encoded bytes of image `index` (bufferView, data URI or external file). */
export function imageBytes(doc, index) {
  const img = doc.json.images[index];
  if (img.bufferView !== undefined) return bufferViewBytes(doc, img.bufferView);
  if (img.uri) return readUri(img.uri, doc.baseDir);
  return null;
}

// ---------------------------------------------------------------------------
// Minimal column-major 4x4 matrix helpers (glTF convention).
// ---------------------------------------------------------------------------

export function mat4Identity() {
  return [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1];
}

/** Compose translation, rotation quaternion (x,y,z,w) and scale. */
export function mat4Compose(t = [0, 0, 0], q = [0, 0, 0, 1], s = [1, 1, 1]) {
  const [x, y, z, w] = q;
  const x2 = x + x, y2 = y + y, z2 = z + z;
  const xx = x * x2, xy = x * y2, xz = x * z2;
  const yy = y * y2, yz = y * z2, zz = z * z2;
  const wx = w * x2, wy = w * y2, wz = w * z2;
  return [
    (1 - (yy + zz)) * s[0], (xy + wz) * s[0], (xz - wy) * s[0], 0,
    (xy - wz) * s[1], (1 - (xx + zz)) * s[1], (yz + wx) * s[1], 0,
    (xz + wy) * s[2], (yz - wx) * s[2], (1 - (xx + yy)) * s[2], 0,
    t[0], t[1], t[2], 1,
  ];
}

/** a * b (column-major). */
export function mat4Multiply(a, b) {
  const o = new Array(16);
  for (let c = 0; c < 4; c++) {
    for (let r = 0; r < 4; r++) {
      o[c * 4 + r] = a[r] * b[c * 4] + a[4 + r] * b[c * 4 + 1] + a[8 + r] * b[c * 4 + 2] + a[12 + r] * b[c * 4 + 3];
    }
  }
  return o;
}

/** Local matrix of a glTF node (matrix or TRS). */
export function nodeLocalMatrix(node) {
  if (node.matrix) return node.matrix.slice();
  return mat4Compose(node.translation, node.rotation, node.scale);
}

/**
 * World matrices of every node in the default scene (rest pose).
 * Nodes outside the scene get their local matrix chain as well.
 * @returns {{world: number[][], parent: Int32Array, depth: Int32Array, inScene: boolean[]}}
 */
export function computeWorldMatrices(json) {
  const nodes = json.nodes || [];
  const parent = new Int32Array(nodes.length).fill(-1);
  nodes.forEach((n, i) => (n.children || []).forEach((c) => { parent[c] = i; }));
  const world = new Array(nodes.length).fill(null);
  const depth = new Int32Array(nodes.length);
  const inScene = new Array(nodes.length).fill(false);
  const visit = (i, pm, d, flag) => {
    const m = pm ? mat4Multiply(pm, nodeLocalMatrix(nodes[i])) : nodeLocalMatrix(nodes[i]);
    world[i] = m;
    depth[i] = d;
    inScene[i] = flag;
    for (const c of nodes[i].children || []) visit(c, m, d + 1, flag);
  };
  const scene = (json.scenes || [])[json.scene ?? 0];
  const roots = scene ? scene.nodes || [] : [];
  for (const r of roots) visit(r, null, 1, true);
  nodes.forEach((n, i) => { if (!world[i] && parent[i] < 0) visit(i, null, 1, false); });
  return { world, parent, depth, inScene };
}

/** Number of triangles drawn by a primitive given its mode and element count. */
export function trianglesForMode(mode, count) {
  if (mode === 4) return Math.floor(count / 3);
  if (mode === 5 || mode === 6) return Math.max(0, count - 2);
  return 0;
}

/** Element count (indices or vertices) and vertex count of a primitive. */
export function primitiveCounts(json, prim) {
  const pos = prim.attributes?.POSITION;
  const vertices = pos !== undefined ? (json.accessors?.[pos]?.count ?? 0) : 0;
  const elements = prim.indices !== undefined ? (json.accessors?.[prim.indices]?.count ?? 0) : vertices;
  const mode = prim.mode ?? 4;
  return { vertices, elements, mode, triangles: trianglesForMode(mode, elements) };
}

/** LOD level encoded in a node name such as `Body_LOD2` (or null). */
export function lodLevelOfName(name) {
  const m = /_LOD([0-9])(?:[._ ].*)?$/i.exec(name || '');
  return m ? Number(m[1]) : null;
}
