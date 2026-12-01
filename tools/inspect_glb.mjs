#!/usr/bin/env node
// Static analysis of a GLB / glTF file without a browser or three.js.
// Reads the JSON + binary chunks directly and reports what a real-time engine
// has to deal with: triangles, attributes, skinning quality, animations,
// morph targets, textures, materials, LOD nodes and the rest-pose bounding box.

import fs from 'node:fs';
import path from 'node:path';
import {
  readGltf, readAccessor, imageBytes, imageSize, computeWorldMatrices, mat4Multiply,
  primitiveCounts, lodLevelOfName, COMPONENT, PRIMITIVE_MODE,
} from './lib/glb.mjs';
import { parseArgs, runMain, UsageError, fmtInt, fmtBytes, fmtNum, table } from './lib/cli.mjs';

const USAGE = `usage: node tools/inspect_glb.mjs <file.glb|file.gltf> [options]

  --json <out.json>        write the full report as JSON ("-" = stdout, suppresses text)
  --quiet                  do not print the text report
  --bones                  list every joint name in the text report
  --weight-tolerance <e>   allowed |sum(weights) - 1| per vertex (default 0.01)
  --max-triangles <n>      budget: fail when the scene (or LOD0) has more triangles
  --max-bones <n>          budget: fail when a skin has more joints
  --max-influences <n>     budget: fail when a vertex uses more joints (default 4)
  --max-texture <px>       budget: fail when a texture is larger than px on a side
  --strict                 exit code 1 also for problems found without a budget option

exit code: 0 ok, 1 budget exceeded (or problems with --strict), 2 usage, 3 crash`;

const TEXTURE_SLOTS = [
  ['baseColor', (m) => m.pbrMetallicRoughness?.baseColorTexture],
  ['metallicRoughness', (m) => m.pbrMetallicRoughness?.metallicRoughnessTexture],
  ['normal', (m) => m.normalTexture],
  ['occlusion', (m) => m.occlusionTexture],
  ['emissive', (m) => m.emissiveTexture],
];

/** Median of a numeric array (0 for empty input). */
function median(values) {
  if (!values.length) return 0;
  const s = Float64Array.from(values).sort();
  const h = s.length >> 1;
  return s.length % 2 ? s[h] : (s[h - 1] + s[h]) / 2;
}

/** Transform a point by a column-major 4x4 matrix, writing into out[o..o+2]. */
function applyMat(m, x, y, z, out, o) {
  out[o] = m[0] * x + m[4] * y + m[8] * z + m[12];
  out[o + 1] = m[1] * x + m[5] * y + m[9] * z + m[13];
  out[o + 2] = m[2] * x + m[6] * y + m[10] * z + m[14];
}

/** Collect every JOINTS_n / WEIGHTS_n pair of a primitive as float arrays. */
function readSkinSets(doc, prim) {
  const sets = [];
  for (let n = 0; prim.attributes[`JOINTS_${n}`] !== undefined && prim.attributes[`WEIGHTS_${n}`] !== undefined; n++) {
    sets.push({
      joints: readAccessor(doc, prim.attributes[`JOINTS_${n}`]).array,
      weights: readAccessor(doc, prim.attributes[`WEIGHTS_${n}`], { normalize: true }).array,
    });
  }
  return sets;
}

/**
 * Analyse skin weights of one primitive.
 * @returns {{vertices, maxInfluences, histogram, maxSumError, unnormalized, zeroWeight, usedJoints:Set<number>, outOfRange}}
 */
function analyseWeights(sets, vertexCount, jointCount, tolerance) {
  const histogram = {};
  const usedJoints = new Set();
  let maxInfluences = 0, maxSumError = 0, unnormalized = 0, zeroWeight = 0, outOfRange = 0;
  for (let v = 0; v < vertexCount; v++) {
    let sum = 0, inf = 0;
    for (const s of sets) {
      for (let k = 0; k < 4; k++) {
        const w = s.weights[v * 4 + k];
        if (w > 0) {
          sum += w;
          inf++;
          const j = s.joints[v * 4 + k];
          if (j >= jointCount) outOfRange++;
          usedJoints.add(j);
        }
      }
    }
    histogram[inf] = (histogram[inf] || 0) + 1;
    if (inf > maxInfluences) maxInfluences = inf;
    if (inf === 0) { zeroWeight++; continue; }
    const err = Math.abs(sum - 1);
    if (err > maxSumError) maxSumError = err;
    if (err > tolerance) unnormalized++;
  }
  return { vertices: vertexCount, maxInfluences, histogram, maxSumError, unnormalized, zeroWeight, usedJoints, outOfRange };
}

/**
 * Build the complete report object for a glTF document.
 * @param {ReturnType<typeof readGltf>} doc
 * @param {{weightTolerance?: number}} options
 */
export function inspect(doc, options = {}) {
  const tolerance = options.weightTolerance ?? 0.01;
  const json = doc.json;
  const nodes = json.nodes || [];
  const meshes = json.meshes || [];
  const materials = json.materials || [];
  const skins = json.skins || [];
  const warnings = [];
  const problems = [];
  const { world, parent, depth, inScene } = computeWorldMatrices(json);

  const nodeName = (i) => nodes[i].name ?? `node${i}`;
  const jointNodes = new Set();
  skins.forEach((s) => s.joints.forEach((j) => jointNodes.add(j)));

  // ---- node level -------------------------------------------------------
  const meshUsers = meshes.map(() => []);
  nodes.forEach((n, i) => { if (n.mesh !== undefined && inScene[i]) meshUsers[n.mesh].push(i); });
  const lodOfNode = (i) => {
    for (let k = i; k >= 0; k = parent[k]) {
      const l = lodLevelOfName(nodes[k].name);
      if (l !== null) return l;
    }
    return null;
  };

  // ---- materials / textures ----------------------------------------------
  const materialTriangles = materials.map(() => 0);
  const materialPrims = materials.map(() => 0);
  const textureUse = (json.textures || []).map(() => new Set());
  materials.forEach((m) => {
    for (const [slot, get] of TEXTURE_SLOTS) {
      const ref = get(m);
      if (ref && textureUse[ref.index]) textureUse[ref.index].add(slot);
    }
  });

  // ---- meshes --------------------------------------------------------------
  const bbox = { min: [Infinity, Infinity, Infinity], max: [-Infinity, -Infinity, -Infinity] };
  const grow = (p, o) => {
    for (let k = 0; k < 3; k++) {
      if (p[o + k] < bbox.min[k]) bbox.min[k] = p[o + k];
      if (p[o + k] > bbox.max[k]) bbox.max[k] = p[o + k];
    }
  };
  const skinTotals = { vertices: 0, maxInfluences: 0, histogram: {}, maxSumError: 0, unnormalized: 0, zeroWeight: 0, outOfRange: 0 };
  const skinUsedJoints = skins.map(() => new Set());
  const jointMatrixCache = new Map();
  const jointMatrices = (skinIndex) => {
    if (jointMatrixCache.has(skinIndex)) return jointMatrixCache.get(skinIndex);
    const skin = skins[skinIndex];
    const ibm = skin.inverseBindMatrices !== undefined ? readAccessor(doc, skin.inverseBindMatrices).array : null;
    const mats = skin.joints.map((j, k) => (ibm ? mat4Multiply(world[j], Array.from(ibm.subarray(k * 16, k * 16 + 16))) : world[j]));
    jointMatrixCache.set(skinIndex, mats);
    return mats;
  };

  let totalTriangles = 0, totalVertices = 0, totalPrimitives = 0, drawCalls = 0;
  let uniqueTriangles = 0;
  const tmp = [0, 0, 0];
  const meshReports = meshes.map((mesh, mi) => {
    const users = meshUsers[mi];
    const skinIndices = [...new Set(users.map((u) => nodes[u].skin).filter((s) => s !== undefined))];
    const targetNames = mesh.extras?.targetNames || null;
    const rep = {
      index: mi,
      name: mesh.name ?? `mesh${mi}`,
      nodes: users.map(nodeName),
      instances: users.length,
      skin: skinIndices.length ? skinIndices[0] : null,
      lod: users.length ? lodOfNode(users[0]) : lodLevelOfName(mesh.name),
      triangles: 0,
      vertices: 0,
      primitives: [],
      morphTargets: [],
      maxInfluences: 0,
      weightSumMaxError: 0,
    };
    let targetCount = 0;
    mesh.primitives.forEach((prim, pi) => {
      const c = primitiveCounts(json, prim);
      const attrs = Object.keys(prim.attributes);
      const matName = prim.material !== undefined ? (materials[prim.material]?.name ?? `material${prim.material}`) : null;
      rep.triangles += c.triangles;
      rep.vertices += c.vertices;
      targetCount = Math.max(targetCount, (prim.targets || []).length);
      if (prim.material !== undefined && materials[prim.material]) {
        materialTriangles[prim.material] += c.triangles * Math.max(users.length, 1);
        materialPrims[prim.material] += 1;
      }
      const primRep = {
        mode: PRIMITIVE_MODE[c.mode],
        triangles: c.triangles,
        vertices: c.vertices,
        attributes: attrs,
        indices: prim.indices !== undefined ? COMPONENT[json.accessors[prim.indices].componentType].name : null,
        material: matName,
        targets: (prim.targets || []).length,
        targetAttributes: prim.targets?.length ? Object.keys(prim.targets[0]) : [],
      };
      rep.primitives.push(primRep);
      if (c.mode !== 4) warnings.push(`mesh "${rep.name}" primitive ${pi} uses mode ${PRIMITIVE_MODE[c.mode]}`);
      if (prim.indices === undefined) warnings.push(`mesh "${rep.name}" primitive ${pi} is not indexed`);
      if (c.vertices > 65535 && primRep.indices === 'UNSIGNED_INT') primRep.note = 'more than 65535 vertices (32-bit indices)';

      // skin weights
      const sets = readSkinSets(doc, prim);
      let weightInfo = null;
      if (sets.length) {
        const jointCount = rep.skin !== null ? skins[rep.skin].joints.length : Infinity;
        weightInfo = analyseWeights(sets, c.vertices, jointCount, tolerance);
        primRep.maxInfluences = weightInfo.maxInfluences;
        rep.maxInfluences = Math.max(rep.maxInfluences, weightInfo.maxInfluences);
        rep.weightSumMaxError = Math.max(rep.weightSumMaxError, weightInfo.maxSumError);
        skinTotals.vertices += weightInfo.vertices;
        skinTotals.maxInfluences = Math.max(skinTotals.maxInfluences, weightInfo.maxInfluences);
        skinTotals.maxSumError = Math.max(skinTotals.maxSumError, weightInfo.maxSumError);
        skinTotals.unnormalized += weightInfo.unnormalized;
        skinTotals.zeroWeight += weightInfo.zeroWeight;
        skinTotals.outOfRange += weightInfo.outOfRange;
        for (const [k, v] of Object.entries(weightInfo.histogram)) skinTotals.histogram[k] = (skinTotals.histogram[k] || 0) + v;
        if (rep.skin !== null) weightInfo.usedJoints.forEach((j) => skinUsedJoints[rep.skin].add(j));
        if (rep.skin === null && users.length) warnings.push(`mesh "${rep.name}" has JOINTS/WEIGHTS but its node has no skin`);
      } else if (rep.skin !== null) {
        problems.push(`mesh "${rep.name}" primitive ${pi} is used with a skin but has no JOINTS_0/WEIGHTS_0`);
      }

      // rest-pose bounding box (skinned when a skin is bound)
      if (prim.attributes.POSITION !== undefined && users.length) {
        const pos = readAccessor(doc, prim.attributes.POSITION, { normalize: true }).array;
        for (const u of users) {
          const skinIndex = nodes[u].skin;
          if (skinIndex !== undefined && sets.length) {
            const jm = jointMatrices(skinIndex);
            for (let v = 0; v < c.vertices; v++) {
              const x = pos[v * 3], y = pos[v * 3 + 1], z = pos[v * 3 + 2];
              let ox = 0, oy = 0, oz = 0, ws = 0;
              for (const s of sets) {
                for (let k = 0; k < 4; k++) {
                  const w = s.weights[v * 4 + k];
                  if (w <= 0) continue;
                  const m = jm[s.joints[v * 4 + k]];
                  if (!m) continue;
                  applyMat(m, x, y, z, tmp, 0);
                  ox += tmp[0] * w; oy += tmp[1] * w; oz += tmp[2] * w; ws += w;
                }
              }
              if (ws > 0) { tmp[0] = ox / ws; tmp[1] = oy / ws; tmp[2] = oz / ws; } else applyMat(world[u], x, y, z, tmp, 0);
              grow(tmp, 0);
            }
          } else {
            const m = world[u];
            for (let v = 0; v < c.vertices; v++) {
              applyMat(m, pos[v * 3], pos[v * 3 + 1], pos[v * 3 + 2], tmp, 0);
              grow(tmp, 0);
            }
          }
        }
      }
    });
    if (targetCount) {
      rep.morphTargets = Array.from({ length: targetCount }, (_, i) => targetNames?.[i] ?? `target_${i}`);
      if (!targetNames) warnings.push(`mesh "${rep.name}" has ${targetCount} morph targets but no extras.targetNames`);
      else if (targetNames.length !== targetCount) warnings.push(`mesh "${rep.name}": extras.targetNames has ${targetNames.length} names for ${targetCount} targets`);
    }
    uniqueTriangles += rep.triangles;
    totalTriangles += rep.triangles * users.length;
    totalVertices += rep.vertices * users.length;
    totalPrimitives += mesh.primitives.length;
    drawCalls += mesh.primitives.length * users.length;
    if (!users.length) warnings.push(`mesh "${rep.name}" is not used by any node of the default scene`);
    return rep;
  });

  // ---- skins ---------------------------------------------------------------
  const skinReports = skins.map((s, si) => {
    const used = skinUsedJoints[si];
    const unused = s.joints.map((j, k) => (used.has(k) ? null : nodeName(j))).filter((n) => n !== null);
    return {
      index: si,
      name: s.name ?? `skin${si}`,
      joints: s.joints.length,
      skeletonRoot: s.skeleton !== undefined ? nodeName(s.skeleton) : null,
      hasInverseBindMatrices: s.inverseBindMatrices !== undefined,
      weightedJoints: used.size,
      unweightedJoints: unused,
      jointNames: s.joints.map(nodeName),
    };
  });
  const boneCount = jointNodes.size;

  // ---- animations ----------------------------------------------------------
  const animations = (json.animations || []).map((a, ai) => {
    const byPath = {};
    const targets = new Set();
    const interpolations = new Set();
    const deltas = [];
    let start = Infinity, end = -Infinity, maxKeys = 0;
    const loop = { translation: 0, rotationDeg: 0, scale: 0, weights: 0 };
    const seenInputs = new Set();
    for (const ch of a.channels) {
      const sampler = a.samplers[ch.sampler];
      const p = ch.target.path;
      byPath[p] = (byPath[p] || 0) + 1;
      if (ch.target.node !== undefined) targets.add(ch.target.node);
      const interp = sampler.interpolation || 'LINEAR';
      interpolations.add(interp);
      const inAcc = json.accessors[sampler.input];
      maxKeys = Math.max(maxKeys, inAcc.count);
      const times = readAccessor(doc, sampler.input).array;
      if (times.length) {
        start = Math.min(start, times[0]);
        end = Math.max(end, times[times.length - 1]);
      }
      if (!seenInputs.has(sampler.input)) {
        seenInputs.add(sampler.input);
        for (let i = 1; i < times.length; i++) deltas.push(times[i] - times[i - 1]);
      }
      // loop closure: compare first and last keyframe values
      const out = readAccessor(doc, sampler.output, { normalize: true }).array;
      const keys = inAcc.count;
      if (keys >= 2) {
        const perKey = out.length / keys;
        const width = interp === 'CUBICSPLINE' ? perKey / 3 : perKey;
        const off = interp === 'CUBICSPLINE' ? width : 0;
        const first = out.subarray(off, off + width);
        const last = out.subarray((keys - 1) * perKey + off, (keys - 1) * perKey + off + width);
        if (p === 'rotation') {
          const dot = Math.min(1, Math.abs(first[0] * last[0] + first[1] * last[1] + first[2] * last[2] + first[3] * last[3]));
          loop.rotationDeg = Math.max(loop.rotationDeg, (2 * Math.acos(dot) * 180) / Math.PI);
        } else {
          let d = 0;
          for (let k = 0; k < width; k++) d = Math.max(d, Math.abs(first[k] - last[k]));
          loop[p] = Math.max(loop[p] ?? 0, d);
        }
      }
    }
    const dt = median(deltas.filter((d) => d > 1e-6));
    const closed = loop.translation < 1e-4 && loop.rotationDeg < 0.1 && loop.scale < 1e-4 && loop.weights < 1e-3;
    const rep = {
      index: ai,
      name: a.name ?? `animation${ai}`,
      duration: end > -Infinity ? end : 0,
      start: start < Infinity ? start : 0,
      channels: a.channels.length,
      channelsByPath: byPath,
      samplers: a.samplers.length,
      targetNodes: targets.size,
      maxKeyframes: maxKeys,
      fps: dt > 0 ? Math.round((1 / dt) * 100) / 100 : null,
      interpolations: [...interpolations],
      loop: {
        closed,
        maxTranslationDelta: loop.translation,
        maxRotationDeltaDeg: loop.rotationDeg,
        maxScaleDelta: loop.scale,
        maxWeightDelta: loop.weights,
      },
    };
    if (rep.start > 1e-4) warnings.push(`animation "${rep.name}" starts at t=${fmtNum(rep.start)} s instead of 0`);
    return rep;
  });
  const animNames = animations.map((a) => a.name);
  animNames.forEach((n, i) => { if (animNames.indexOf(n) !== i) warnings.push(`duplicate animation name "${n}"`); });

  // ---- textures / images -----------------------------------------------------
  const images = (json.images || []).map((img, ii) => {
    const bytes = imageBytes(doc, ii);
    const size = imageSize(bytes);
    return {
      index: ii,
      name: img.name ?? (img.uri && !img.uri.startsWith('data:') ? img.uri : `image${ii}`),
      mimeType: img.mimeType ?? (size ? `image/${size.format}` : null),
      width: size?.width ?? null,
      height: size?.height ?? null,
      bytes: bytes ? bytes.length : null,
      embedded: img.bufferView !== undefined || (img.uri || '').startsWith('data:'),
    };
  });
  const textures = (json.textures || []).map((t, ti) => {
    const source = t.source ?? t.extensions?.KHR_texture_basisu?.source ?? t.extensions?.EXT_texture_webp?.source;
    const img = source !== undefined ? images[source] : null;
    const sampler = t.sampler !== undefined ? json.samplers[t.sampler] : {};
    if (img && img.width && ((img.width & (img.width - 1)) || (img.height & (img.height - 1)))) {
      warnings.push(`texture ${ti} "${img.name}" is not power-of-two (${img.width}x${img.height})`);
    }
    if (!textureUse[ti].size) warnings.push(`texture ${ti} is not referenced by any material`);
    return {
      index: ti,
      name: t.name ?? img?.name ?? `texture${ti}`,
      image: source ?? null,
      mimeType: img?.mimeType ?? null,
      width: img?.width ?? null,
      height: img?.height ?? null,
      bytes: img?.bytes ?? null,
      usedAs: [...textureUse[ti]],
      sampler: { magFilter: sampler.magFilter ?? null, minFilter: sampler.minFilter ?? null, wrapS: sampler.wrapS ?? 10497, wrapT: sampler.wrapT ?? 10497 },
    };
  });

  const materialReports = materials.map((m, mi) => {
    const pbr = m.pbrMetallicRoughness || {};
    const tex = {};
    for (const [slot, get] of TEXTURE_SLOTS) {
      const ref = get(m);
      if (ref) tex[slot] = { texture: ref.index, texCoord: ref.texCoord ?? 0 };
    }
    if (!materialPrims[mi]) warnings.push(`material "${m.name ?? mi}" is not used by any primitive`);
    return {
      index: mi,
      name: m.name ?? `material${mi}`,
      alphaMode: m.alphaMode ?? 'OPAQUE',
      alphaCutoff: m.alphaMode === 'MASK' ? (m.alphaCutoff ?? 0.5) : null,
      doubleSided: !!m.doubleSided,
      baseColorFactor: pbr.baseColorFactor ?? [1, 1, 1, 1],
      metallicFactor: pbr.metallicFactor ?? 1,
      roughnessFactor: pbr.roughnessFactor ?? 1,
      emissiveFactor: m.emissiveFactor ?? [0, 0, 0],
      emissiveStrength: m.extensions?.KHR_materials_emissive_strength?.emissiveStrength ?? null,
      textures: tex,
      extensions: Object.keys(m.extensions || {}),
      primitives: materialPrims[mi],
      triangles: materialTriangles[mi],
    };
  });

  // ---- LOD groups ------------------------------------------------------------
  let lods = null;
  const lodNodes = nodes.map((n, i) => (inScene[i] ? lodLevelOfName(n.name) : null));
  if (lodNodes.some((l) => l !== null)) {
    lods = {};
    nodes.forEach((n, i) => {
      if (n.mesh === undefined || !inScene[i]) return;
      const l = lodOfNode(i);
      const key = l === null ? 'shared' : `LOD${l}`;
      const g = (lods[key] ||= { nodes: [], triangles: 0, vertices: 0, drawCalls: 0 });
      g.nodes.push(nodeName(i));
      g.triangles += meshReports[n.mesh].triangles;
      g.vertices += meshReports[n.mesh].vertices;
      g.drawCalls += meshes[n.mesh].primitives.length;
    });
    lods = Object.fromEntries(Object.entries(lods).sort(([a], [b]) => a.localeCompare(b)));
  }

  // ---- skinning verdicts -------------------------------------------------------
  if (skinTotals.unnormalized) problems.push(`${fmtInt(skinTotals.unnormalized)} skinned vertices have weights that do not sum to 1 (max error ${fmtNum(skinTotals.maxSumError, 4)})`);
  if (skinTotals.zeroWeight) problems.push(`${fmtInt(skinTotals.zeroWeight)} skinned vertices have no joint influence at all`);
  if (skinTotals.outOfRange) problems.push(`${fmtInt(skinTotals.outOfRange)} joint indices point outside the skin's joint list`);
  if (skinTotals.maxInfluences > 4) warnings.push(`up to ${skinTotals.maxInfluences} joint influences per vertex (many engines support only 4)`);

  const hasBox = Number.isFinite(bbox.min[0]);
  const size = hasBox ? bbox.max.map((v, k) => v - bbox.min[k]) : [0, 0, 0];
  const report = {
    file: doc.file,
    fileSize: doc.fileSize,
    container: doc.kind,
    generator: json.asset?.generator ?? null,
    gltfVersion: json.asset?.version ?? null,
    extensionsUsed: json.extensionsUsed || [],
    extensionsRequired: json.extensionsRequired || [],
    totals: {
      nodes: nodes.length,
      meshes: meshes.length,
      primitives: totalPrimitives,
      drawCalls,
      triangles: totalTriangles,
      uniqueTriangles,
      vertices: totalVertices,
      materials: materials.length,
      textures: textures.length,
      images: images.length,
      animations: animations.length,
      skins: skins.length,
      bones: boneCount,
      morphTargets: [...new Set(meshReports.flatMap((m) => m.morphTargets))].length,
    },
    scene: {
      name: (json.scenes || [])[json.scene ?? 0]?.name ?? null,
      rootNodes: ((json.scenes || [])[json.scene ?? 0]?.nodes || []).map(nodeName),
      hierarchyDepth: depth.length ? Math.max(...depth) : 0,
      jointHierarchyDepth: (() => {
        let best = 0;
        for (const j of jointNodes) {
          let d = 0;
          for (let k = j; k >= 0 && jointNodes.has(k); k = parent[k]) d++;
          best = Math.max(best, d);
        }
        return best;
      })(),
    },
    bbox: hasBox ? {
      space: 'glTF (meters, +Y up, +Z front), rest pose, skinning applied',
      min: bbox.min,
      max: bbox.max,
      size,
      center: bbox.min.map((v, k) => (v + bbox.max[k]) / 2),
      heightMeters: size[1],
      blender: { note: 'same box in Blender axes (X, Y=-Zgltf, Z up)', min: [bbox.min[0], -bbox.max[2], bbox.min[1]], max: [bbox.max[0], -bbox.min[2], bbox.max[1]] },
    } : null,
    meshes: meshReports,
    skins: skinReports,
    skinning: skins.length || skinTotals.vertices ? {
      skinnedVertices: skinTotals.vertices,
      maxInfluences: skinTotals.maxInfluences,
      influenceHistogram: skinTotals.histogram,
      weightTolerance: tolerance,
      weightSumMaxError: skinTotals.maxSumError,
      unnormalizedVertices: skinTotals.unnormalized,
      zeroWeightVertices: skinTotals.zeroWeight,
      jointIndexOutOfRange: skinTotals.outOfRange,
      normalized: skinTotals.unnormalized === 0 && skinTotals.zeroWeight === 0,
    } : null,
    animations,
    morphTargets: Object.fromEntries(meshReports.filter((m) => m.morphTargets.length).map((m) => [m.name, m.morphTargets])),
    materials: materialReports,
    textures,
    images,
    lods,
    warnings,
    problems,
  };
  return report;
}

/** Evaluate budget options against a report; returns a list of failure strings. */
export function checkBudgets(report, opts) {
  const fails = [];
  const tri = report.lods?.LOD0 ? report.lods.LOD0.triangles + (report.lods.shared?.triangles || 0) : report.totals.triangles;
  if (opts.maxTriangles !== undefined && tri > opts.maxTriangles) {
    fails.push(`triangles ${fmtInt(tri)}${report.lods?.LOD0 ? ' (LOD0)' : ''} > budget ${fmtInt(opts.maxTriangles)}`);
  }
  if (opts.maxBones !== undefined) {
    for (const s of report.skins) if (s.joints > opts.maxBones) fails.push(`skin "${s.name}" has ${s.joints} joints > budget ${opts.maxBones}`);
  }
  if (opts.maxInfluences !== undefined && report.skinning && report.skinning.maxInfluences > opts.maxInfluences) {
    fails.push(`max joint influences ${report.skinning.maxInfluences} > budget ${opts.maxInfluences}`);
  }
  if (opts.maxTexture !== undefined) {
    for (const t of report.textures) {
      if (Math.max(t.width || 0, t.height || 0) > opts.maxTexture) fails.push(`texture "${t.name}" ${t.width}x${t.height} > budget ${opts.maxTexture}`);
    }
  }
  return fails;
}

/** Human readable text version of the report. */
export function formatReport(r, { listBones = false } = {}) {
  const L = [];
  const v3 = (a, d = 4) => `[${a.map((x) => fmtNum(x, d)).join(', ')}]`;
  L.push(`${path.basename(r.file)}  (${fmtBytes(r.fileSize)}, ${r.container}, ${r.generator ?? 'unknown generator'})`);
  const t = r.totals;
  L.push(`  triangles ${fmtInt(t.triangles)}  vertices ${fmtInt(t.vertices)}  draw calls ${t.drawCalls}  meshes ${t.meshes}  nodes ${t.nodes}  depth ${r.scene.hierarchyDepth}`);
  L.push(`  materials ${t.materials}  textures ${t.textures}  animations ${t.animations}  skins ${t.skins}  bones ${t.bones}  morph targets ${t.morphTargets}`);
  if (r.extensionsUsed.length) L.push(`  extensions: ${r.extensionsUsed.join(', ')}`);
  if (r.bbox) {
    L.push(`  bbox size ${v3(r.bbox.size)} m  (min ${v3(r.bbox.min)}, max ${v3(r.bbox.max)})  height ${fmtNum(r.bbox.heightMeters, 4)} m`);
  }
  if (r.lods) {
    L.push('', 'LOD groups');
    L.push(table(Object.entries(r.lods).map(([k, g]) => [k, `${fmtInt(g.triangles)} tris`, `${fmtInt(g.vertices)} verts`, `${g.drawCalls} draws`, g.nodes.join(', ')]), { align: ['l', 'r', 'r', 'r'] }));
  }
  L.push('', 'Meshes');
  const meshRows = [['#', 'name', 'tris', 'verts', 'prims', 'skin', 'infl', 'attributes', 'material']];
  for (const m of r.meshes) {
    const attrs = [...new Set(m.primitives.flatMap((p) => p.attributes))].join(' ');
    const mats = [...new Set(m.primitives.map((p) => p.material ?? '-'))].join(',');
    meshRows.push([m.index, m.name + (m.lod !== null ? ` [LOD${m.lod}]` : ''), fmtInt(m.triangles), fmtInt(m.vertices), m.primitives.length, m.skin ?? '-', m.maxInfluences || '-', attrs, mats]);
  }
  L.push(table(meshRows, { align: ['r', 'l', 'r', 'r', 'r', 'r', 'r'] }));
  if (r.skins.length) {
    L.push('', 'Skins');
    for (const s of r.skins) {
      L.push(`  ${s.index} "${s.name}": ${s.joints} joints, ${s.weightedJoints} weighted, root ${s.skeletonRoot ?? '-'}`);
      if (s.unweightedJoints.length) L.push(`     unweighted joints (${s.unweightedJoints.length}): ${s.unweightedJoints.slice(0, 12).join(', ')}${s.unweightedJoints.length > 12 ? ', ...' : ''}`);
      if (listBones) L.push(`     joints: ${s.jointNames.join(', ')}`);
    }
  }
  if (r.skinning) {
    const k = r.skinning;
    const hist = Object.entries(k.influenceHistogram).map(([n, c]) => `${n}:${fmtInt(c)}`).join(' ');
    L.push('', 'Skin weights');
    L.push(`  max influences ${k.maxInfluences}  histogram {${hist}}`);
    L.push(`  weight sums: max |sum-1| = ${fmtNum(k.weightSumMaxError, 5)}  unnormalized ${fmtInt(k.unnormalizedVertices)}  zero-weight ${fmtInt(k.zeroWeightVertices)}  -> ${k.normalized ? 'OK' : 'NOT NORMALIZED'}`);
  }
  if (r.animations.length) {
    L.push('', 'Animations');
    const rows = [['#', 'name', 'duration', 'fps', 'keys', 'channels', 'T/R/S/W', 'nodes', 'interp', 'loop']];
    for (const a of r.animations) {
      const p = a.channelsByPath;
      const loop = a.loop.closed ? 'closed' : `open (dT ${fmtNum(a.loop.maxTranslationDelta, 4)} m, dR ${fmtNum(a.loop.maxRotationDeltaDeg, 2)} deg${a.loop.maxWeightDelta > 1e-3 ? `, dW ${fmtNum(a.loop.maxWeightDelta, 3)}` : ''})`;
      rows.push([a.index, a.name, `${fmtNum(a.duration, 3)} s`, a.fps ?? '-', a.maxKeyframes, a.channels, `${p.translation || 0}/${p.rotation || 0}/${p.scale || 0}/${p.weights || 0}`, a.targetNodes, a.interpolations.join(','), loop]);
    }
    L.push(table(rows, { align: ['r', 'l', 'r', 'r', 'r', 'r', 'r', 'r'] }));
  }
  if (Object.keys(r.morphTargets).length) {
    L.push('', 'Morph targets');
    for (const [mesh, names] of Object.entries(r.morphTargets)) L.push(`  ${mesh}: ${names.join(', ')}`);
  }
  if (r.materials.length) {
    L.push('', 'Materials');
    const rows = [['#', 'name', 'alpha', 'sided', 'tris', 'metal/rough', 'emissive', 'texture slots']];
    for (const m of r.materials) {
      const slots = Object.entries(m.textures).map(([s, x]) => `${s}=tex${x.texture}`).join(' ') || '-';
      const em = m.emissiveFactor.some((x) => x > 0) ? `${v3(m.emissiveFactor, 2)}${m.emissiveStrength ? `x${m.emissiveStrength}` : ''}` : '-';
      rows.push([m.index, m.name, m.alphaMode + (m.alphaCutoff !== null ? `(${m.alphaCutoff})` : ''), m.doubleSided ? 'double' : 'single', fmtInt(m.triangles), `${fmtNum(m.metallicFactor, 2)}/${fmtNum(m.roughnessFactor, 2)}`, em, slots]);
    }
    L.push(table(rows, { align: ['r', 'l', 'l', 'l', 'r'] }));
  }
  if (r.textures.length) {
    L.push('', 'Textures');
    const rows = [['#', 'name', 'size', 'format', 'bytes', 'used as']];
    for (const x of r.textures) rows.push([x.index, x.name, x.width ? `${x.width}x${x.height}` : '?', x.mimeType ?? '?', x.bytes !== null ? fmtBytes(x.bytes) : 'missing', x.usedAs.join(',') || 'unused']);
    L.push(table(rows, { align: ['r'] }));
  }
  if (r.warnings.length) {
    L.push('', `Warnings (${r.warnings.length})`);
    const shown = r.warnings.slice(0, 20);
    shown.forEach((w) => L.push(`  - ${w}`));
    if (r.warnings.length > shown.length) L.push(`  ... ${r.warnings.length - shown.length} more (see --json)`);
  }
  if (r.problems.length) {
    L.push('', `Problems (${r.problems.length})`);
    r.problems.forEach((w) => L.push(`  ! ${w}`));
  }
  return L.join('\n');
}

async function main() {
  const args = parseArgs(process.argv.slice(2), {
    flags: ['quiet', 'strict', 'bones', 'help'],
    options: ['json', 'weight-tolerance', 'max-triangles', 'max-bones', 'max-influences', 'max-texture'],
    alias: { h: 'help' },
  });
  if (args.help) { console.log(USAGE); return 0; }
  if (args._.length !== 1) throw new UsageError('expected exactly one input file');
  const num = (v, name) => {
    if (v === undefined) return undefined;
    const n = Number(v);
    if (!Number.isFinite(n)) throw new UsageError(`--${name} expects a number`);
    return n;
  };
  const doc = readGltf(args._[0]);
  const report = inspect(doc, { weightTolerance: num(args.weightTolerance, 'weight-tolerance') });
  const budgets = {
    maxTriangles: num(args.maxTriangles, 'max-triangles'),
    maxBones: num(args.maxBones, 'max-bones'),
    maxInfluences: num(args.maxInfluences, 'max-influences'),
    maxTexture: num(args.maxTexture, 'max-texture'),
  };
  report.budgetFailures = checkBudgets(report, budgets);
  const toStdout = args.json === '-';
  if (args.json && !toStdout) {
    fs.mkdirSync(path.dirname(path.resolve(args.json)), { recursive: true });
    fs.writeFileSync(args.json, JSON.stringify(report, null, 2));
  }
  if (toStdout) console.log(JSON.stringify(report, null, 2));
  else if (!args.quiet) {
    console.log(formatReport(report, { listBones: args.bones }));
    if (report.budgetFailures.length) {
      console.log(`\nBudget failures (${report.budgetFailures.length})`);
      report.budgetFailures.forEach((f) => console.log(`  ! ${f}`));
    }
    if (args.json) console.log(`\njson: ${path.resolve(args.json)}`);
  }
  if (report.budgetFailures.length) return 1;
  if (args.strict && report.problems.length) return 1;
  return 0;
}

const isCli = process.argv[1] && path.resolve(process.argv[1]) === path.resolve(new URL(import.meta.url).pathname);
if (isCli) runMain(main, USAGE);
