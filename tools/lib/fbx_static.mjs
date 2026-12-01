// Minimal FBX reader for static checks (no three.js): walks the binary node tree
// without decoding geometry arrays and extracts the global settings, object counts,
// bone names, blend shape channels and animation stacks. ASCII files get a reduced,
// regex based report.

import fs from 'node:fs';

const BINARY_MAGIC = 'Kaydara FBX Binary  ';
const KTIME_PER_SECOND = 46186158000;

/** Split an FBX object name ("Name\0\1Class") into its parts. */
function splitName(raw) {
  const i = raw.indexOf('\u0000\u0001');
  return i >= 0 ? { name: raw.slice(0, i), cls: raw.slice(i + 2) } : { name: raw, cls: '' };
}

/**
 * Parse one node record at `offset`.
 * Array properties are skipped (only their length is recorded).
 * @returns {{name: string, props: any[], children: object[], end: number}|null} null = list terminator
 */
function readNode(buf, offset, is64) {
  let o = offset;
  const readSize = () => {
    const v = is64 ? Number(buf.readBigUInt64LE(o)) : buf.readUInt32LE(o);
    o += is64 ? 8 : 4;
    return v;
  };
  const endOffset = readSize();
  const numProps = readSize();
  const propListLen = readSize();
  const nameLen = buf.readUInt8(o); o += 1;
  if (endOffset === 0) return null;
  const name = buf.toString('latin1', o, o + nameLen); o += nameLen;
  const propsEnd = o + propListLen;
  const props = [];
  for (let i = 0; i < numProps && o < propsEnd; i++) {
    const type = String.fromCharCode(buf[o]); o += 1;
    switch (type) {
      case 'Y': props.push(buf.readInt16LE(o)); o += 2; break;
      case 'C': props.push(buf[o] !== 0); o += 1; break;
      case 'I': props.push(buf.readInt32LE(o)); o += 4; break;
      case 'F': props.push(buf.readFloatLE(o)); o += 4; break;
      case 'D': props.push(buf.readDoubleLE(o)); o += 8; break;
      case 'L': props.push(Number(buf.readBigInt64LE(o))); o += 8; break;
      case 'S': { const n = buf.readUInt32LE(o); o += 4; props.push(buf.toString('utf8', o, o + n)); o += n; break; }
      case 'R': { const n = buf.readUInt32LE(o); o += 4; props.push({ raw: n }); o += n; break; }
      case 'f': case 'd': case 'l': case 'i': case 'b': {
        const length = buf.readUInt32LE(o);
        const encoding = buf.readUInt32LE(o + 4);
        const compressed = buf.readUInt32LE(o + 8);
        o += 12;
        const width = { f: 4, d: 8, l: 8, i: 4, b: 1 }[type];
        o += encoding ? compressed : length * width;
        props.push({ array: type, length });
        break;
      }
      default: throw new Error(`unknown FBX property type "${type}" at byte ${o - 1}`);
    }
  }
  o = propsEnd;
  const children = [];
  const sentinel = is64 ? 25 : 13;
  while (o < endOffset) {
    if (endOffset - o <= sentinel) break;
    const child = readNode(buf, o, is64);
    if (!child) break;
    children.push(child);
    o = child.end;
  }
  return { name, props, children, end: endOffset };
}

/** Properties70 block as a plain `{name: value}` object. */
function properties70(node) {
  const out = {};
  const p70 = node.children.find((c) => c.name === 'Properties70');
  if (!p70) return out;
  for (const p of p70.children) {
    if (p.name !== 'P') continue;
    const values = p.props.slice(4);
    out[p.props[0]] = values.length === 1 ? values[0] : values;
  }
  return out;
}

/**
 * Read global settings and object statistics from an FBX file.
 * @param {string} file
 * @returns {object} static report
 */
export function readFbxStatic(file) {
  const buf = fs.readFileSync(file);
  if (buf.toString('latin1', 0, BINARY_MAGIC.length) !== BINARY_MAGIC) return readAscii(buf);
  const version = buf.readUInt32LE(23);
  const is64 = version >= 7500;
  const top = [];
  let o = 27;
  while (o < buf.length - (is64 ? 25 : 13)) {
    const node = readNode(buf, o, is64);
    if (!node) break;
    top.push(node);
    o = node.end;
  }
  const find = (name) => top.find((n) => n.name === name);
  const header = find('FBXHeaderExtension');
  const creator = header?.children.find((c) => c.name === 'Creator')?.props[0] ?? find('Creator')?.props[0] ?? null;
  const settings = find('GlobalSettings') ? properties70(find('GlobalSettings')) : {};
  const objects = find('Objects')?.children || [];
  const counts = {};
  const boneNames = [];
  const meshModels = [];
  const blendShapeChannels = [];
  const stacks = [];
  const materials = [];
  const textures = [];
  let embeddedMedia = 0;
  for (const obj of objects) {
    const { name } = splitName(String(obj.props[1] ?? ''));
    const sub = String(obj.props[2] ?? '');
    const key = sub ? `${obj.name}/${sub}` : obj.name;
    counts[key] = (counts[key] || 0) + 1;
    if (obj.name === 'Model' && sub === 'LimbNode') boneNames.push(name);
    if (obj.name === 'Model' && sub === 'Mesh') meshModels.push(name);
    if (obj.name === 'Deformer' && sub === 'BlendShapeChannel') blendShapeChannels.push(name);
    if (obj.name === 'Material') materials.push(name);
    if (obj.name === 'Texture') {
      const rel = obj.children.find((c) => c.name === 'RelativeFilename')?.props[0] ?? null;
      textures.push({ name, relativeFilename: rel });
    }
    if (obj.name === 'Video' && obj.children.some((c) => c.name === 'Content' && (c.props[0]?.raw ?? 0) > 0)) embeddedMedia++;
    if (obj.name === 'AnimationStack') {
      const p = properties70(obj);
      const start = Number(p.LocalStart ?? 0);
      const stop = Number(p.LocalStop ?? 0);
      stacks.push({ name, durationSeconds: Math.round(((stop - start) / KTIME_PER_SECOND) * 1e4) / 1e4 });
    }
  }
  return {
    format: 'binary',
    version,
    creator,
    globalSettings: pickSettings(settings),
    objects: Object.fromEntries(Object.entries(counts).sort(([a], [b]) => a.localeCompare(b))),
    boneNames,
    meshModels,
    blendShapeChannels,
    animationStacks: stacks,
    materials,
    textures,
    embeddedMedia,
  };
}

function pickSettings(s) {
  const keys = ['UpAxis', 'UpAxisSign', 'FrontAxis', 'FrontAxisSign', 'CoordAxis', 'CoordAxisSign', 'OriginalUpAxis', 'OriginalUpAxisSign',
    'UnitScaleFactor', 'OriginalUnitScaleFactor', 'TimeMode', 'CustomFrameRate'];
  return Object.fromEntries(keys.filter((k) => s[k] !== undefined).map((k) => [k, s[k]]));
}

function readAscii(buf) {
  const text = buf.toString('utf8');
  const version = Number(/FBXVersion:\s*(\d+)/.exec(text)?.[1] ?? 0);
  const settings = {};
  for (const m of text.matchAll(/P:\s*"(UpAxis|UpAxisSign|FrontAxis|FrontAxisSign|CoordAxis|CoordAxisSign|UnitScaleFactor|OriginalUnitScaleFactor)"[^\n]*?,\s*(-?[\d.]+)\s*$/gm)) {
    settings[m[1]] = Number(m[2]);
  }
  const count = (re) => [...text.matchAll(re)].length;
  return {
    format: 'ascii',
    version,
    creator: /Creator:\s*"([^"]*)"/.exec(text)?.[1] ?? null,
    globalSettings: settings,
    objects: {
      'Model/LimbNode': count(/Model:[^\n]*"LimbNode"/g),
      'Model/Mesh': count(/Model:[^\n]*"Mesh"/g),
      'Geometry/Mesh': count(/Geometry:[^\n]*"Mesh"/g),
      'Geometry/Shape': count(/Geometry:[^\n]*"Shape"/g),
      'Deformer/Skin': count(/Deformer:[^\n]*"Skin"/g),
      'Deformer/Cluster': count(/Deformer:[^\n]*"Cluster"/g),
      AnimationStack: count(/AnimationStack:/g),
    },
    boneNames: [...text.matchAll(/Model:[^\n]*"Model::([^"]*)",\s*"LimbNode"/g)].map((m) => m[1]),
    meshModels: [...text.matchAll(/Model:[^\n]*"Model::([^"]*)",\s*"Mesh"/g)].map((m) => m[1]),
    blendShapeChannels: [...text.matchAll(/Deformer:[^\n]*"SubDeformer::([^"]*)",\s*"BlendShapeChannel"/g)].map((m) => m[1]),
    animationStacks: [...text.matchAll(/AnimationStack:[^\n]*"AnimStack::([^"]*)"/g)].map((m) => ({ name: m[1], durationSeconds: null })),
    materials: [...text.matchAll(/Material:[^\n]*"Material::([^"]*)"/g)].map((m) => m[1]),
    textures: [],
    embeddedMedia: 0,
  };
}

const AXIS = ['X', 'Y', 'Z'];

/** Human readable axis description such as "Y up, Z front, X right". */
export function describeAxes(gs) {
  if (gs.UpAxis === undefined) return 'unknown';
  const a = (i, s) => `${s < 0 ? '-' : ''}${AXIS[i] ?? '?'}`;
  return `${a(gs.UpAxis, gs.UpAxisSign ?? 1)} up, ${a(gs.FrontAxis, gs.FrontAxisSign ?? 1)} front, ${a(gs.CoordAxis, gs.CoordAxisSign ?? 1)} right`;
}
