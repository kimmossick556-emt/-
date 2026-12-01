#!/usr/bin/env node
// Khronos glTF-Validator front end: compact summary + optional full JSON report.

import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { readGltf, imageBytes, imageSize, primitiveCounts } from './lib/glb.mjs';
import { parseArgs, runMain, UsageError, fmtInt, fmtBytes, fmtNum, csv, table } from './lib/cli.mjs';

const require = createRequire(import.meta.url);

const USAGE = `usage: node tools/validate_gltf.mjs <file.glb|file.gltf> [options]

  --json <out.json>     write the full validator report plus the summary as JSON ("-" = stdout)
  --max-issues <n>      maximum number of issues collected by the validator (default 500)
  --ignore <codes>      comma separated issue codes to ignore (e.g. UNUSED_OBJECT,NODE_EMPTY)
  --show <n>            example messages printed per issue code (default 3)
  --strict              exit code 1 for warnings as well
  --quiet               print only the one-line verdict

exit code: 0 no errors, 1 validation errors (or warnings with --strict), 2 usage, 3 crash`;

const SEVERITY = ['error', 'warning', 'info', 'hint'];

/**
 * Run the Khronos validator on a file.
 * @param {string} file
 * @param {{maxIssues?: number, ignoredIssues?: string[]}} options
 * @returns {Promise<object>} raw validator report
 */
export async function validateFile(file, options = {}) {
  const validator = require('gltf-validator');
  const abs = path.resolve(file);
  const dir = path.dirname(abs);
  const bytes = new Uint8Array(fs.readFileSync(abs));
  return validator.validateBytes(bytes, {
    uri: path.basename(abs),
    format: abs.toLowerCase().endsWith('.glb') ? 'glb' : 'gltf',
    maxIssues: options.maxIssues ?? 500,
    ignoredIssues: options.ignoredIssues || [],
    writeTimestamp: false,
    externalResourceFunction: (uri) => new Promise((resolve, reject) => {
      fs.readFile(path.join(dir, decodeURIComponent(uri)), (err, data) => {
        if (err) reject(err.toString());
        else resolve(new Uint8Array(data));
      });
    }),
  });
}

/**
 * Condense a validator report (+ the document itself) into the summary shown on the console.
 */
export function summarize(report, doc) {
  const json = doc.json;
  const byCode = new Map();
  for (const m of report.issues.messages) {
    const key = `${m.severity}:${m.code}`;
    if (!byCode.has(key)) byCode.set(key, { code: m.code, severity: SEVERITY[m.severity], count: 0, examples: [] });
    const e = byCode.get(key);
    e.count++;
    if (e.examples.length < 10) e.examples.push({ pointer: m.pointer ?? null, message: m.message });
  }
  const codes = [...byCode.values()].sort((a, b) => SEVERITY.indexOf(a.severity) - SEVERITY.indexOf(b.severity) || b.count - a.count);
  const info = report.info || {};
  const textures = (json.textures || []).map((t, i) => {
    const source = t.source ?? t.extensions?.KHR_texture_basisu?.source ?? t.extensions?.EXT_texture_webp?.source;
    const img = source !== undefined ? json.images?.[source] : null;
    const bytes = img ? imageBytes(doc, source) : null;
    const size = imageSize(bytes);
    return { index: i, name: t.name ?? img?.name ?? `texture${i}`, width: size?.width ?? null, height: size?.height ?? null, format: size?.format ?? null, bytes: bytes?.length ?? null };
  });
  const animations = (json.animations || []).map((a, i) => {
    let duration = 0;
    for (const s of a.samplers || []) duration = Math.max(duration, json.accessors?.[s.input]?.max?.[0] ?? 0);
    return { name: a.name ?? `animation${i}`, duration, channels: (a.channels || []).length };
  });
  const morph = {};
  let morphCount = 0;
  for (const [i, mesh] of (json.meshes || []).entries()) {
    const n = Math.max(0, ...mesh.primitives.map((p) => (p.targets || []).length));
    if (!n) continue;
    morphCount += n;
    morph[mesh.name ?? `mesh${i}`] = Array.from({ length: n }, (_, k) => mesh.extras?.targetNames?.[k] ?? `target_${k}`);
  }
  let primitives = 0;
  let triangles = 0;
  for (const mesh of json.meshes || []) {
    primitives += mesh.primitives.length;
    for (const p of mesh.primitives) triangles += primitiveCounts(json, p).triangles;
  }
  return {
    file: doc.file,
    fileSize: doc.fileSize,
    validatorVersion: report.validatorVersion,
    generator: info.generator ?? null,
    valid: report.issues.numErrors === 0,
    errors: report.issues.numErrors,
    warnings: report.issues.numWarnings,
    infos: report.issues.numInfos,
    hints: report.issues.numHints,
    truncated: !!report.issues.truncated,
    codes,
    counts: {
      triangles: info.totalTriangleCount ?? triangles,
      vertices: info.totalVertexCount ?? null,
      drawCalls: info.drawCallCount ?? primitives,
      meshes: (json.meshes || []).length,
      nodes: (json.nodes || []).length,
      maxInfluences: info.maxInfluences ?? null,
      maxUVs: info.maxUVs ?? null,
      maxAttributes: info.maxAttributes ?? null,
    },
    materials: (json.materials || []).map((m, i) => ({ name: m.name ?? `material${i}`, alphaMode: m.alphaMode ?? 'OPAQUE', doubleSided: !!m.doubleSided })),
    textures,
    animations,
    skins: (json.skins || []).map((s, i) => ({ name: s.name ?? `skin${i}`, joints: s.joints.length })),
    morphTargets: morph,
    morphTargetCount: morphCount,
    extensionsUsed: json.extensionsUsed || [],
  };
}

/** Text rendering of the summary. */
export function formatSummary(s, { show = 3 } = {}) {
  const L = [];
  L.push(`${path.basename(s.file)}  (${fmtBytes(s.fileSize)}, ${s.generator ?? 'unknown generator'}, validator ${s.validatorVersion})`);
  L.push(`  ${s.valid ? 'VALID' : 'INVALID'}: ${s.errors} errors, ${s.warnings} warnings, ${s.infos} infos, ${s.hints} hints${s.truncated ? ' (issue list truncated)' : ''}`);
  const c = s.counts;
  L.push(`  triangles ${fmtInt(c.triangles)}  vertices ${c.vertices !== null ? fmtInt(c.vertices) : '?'}  draw calls ${c.drawCalls}  meshes ${c.meshes}  nodes ${c.nodes}  max influences ${c.maxInfluences ?? '-'}  UV sets ${c.maxUVs ?? '-'}`);
  L.push(`  materials ${s.materials.length}: ${s.materials.map((m) => `${m.name}[${m.alphaMode}]`).join(', ') || '-'}`);
  L.push(`  textures ${s.textures.length}: ${s.textures.map((t) => `${t.name} ${t.width ?? '?'}x${t.height ?? '?'} ${t.format ?? ''}`.trim()).join(', ') || '-'}`);
  L.push(`  animations ${s.animations.length}: ${s.animations.map((a) => `${a.name} ${fmtNum(a.duration, 2)}s/${a.channels}ch`).join(', ') || '-'}`);
  L.push(`  skins ${s.skins.length}: ${s.skins.map((k) => `${k.name} ${k.joints} joints`).join(', ') || '-'}`);
  const morphNames = [...new Set(Object.values(s.morphTargets).flat())];
  L.push(`  morph targets ${morphNames.length}: ${morphNames.join(', ') || '-'}${Object.keys(s.morphTargets).length ? `  (on ${Object.keys(s.morphTargets).join(', ')})` : ''}`);
  if (s.extensionsUsed.length) L.push(`  extensions: ${s.extensionsUsed.join(', ')}`);
  if (s.codes.length) {
    L.push('', 'Issues by code');
    L.push(table(s.codes.map((k) => [k.severity.toUpperCase(), k.code, `x${k.count}`]), { align: ['l', 'l', 'r'] }));
    for (const k of s.codes) {
      if (k.severity === 'hint' || show <= 0) continue;
      for (const e of k.examples.slice(0, show)) L.push(`    ${k.code} @ ${e.pointer ?? '-'}: ${e.message}`);
    }
  }
  return L.join('\n');
}

async function main() {
  const args = parseArgs(process.argv.slice(2), {
    flags: ['strict', 'quiet', 'help'],
    options: ['json', 'max-issues', 'ignore', 'show'],
    alias: { h: 'help' },
  });
  if (args.help) { console.log(USAGE); return 0; }
  if (args._.length !== 1) throw new UsageError('expected exactly one input file');
  const file = args._[0];
  if (!fs.existsSync(file)) throw new UsageError(`file not found: ${file}`);
  const report = await validateFile(file, {
    maxIssues: args.maxIssues !== undefined ? Number(args.maxIssues) : undefined,
    ignoredIssues: csv(args.ignore),
  });
  const doc = readGltf(file);
  let summary;
  try {
    summary = summarize(report, doc);
  } catch (err) {
    // A structurally broken file can defeat the summary; the validator verdict still stands.
    summary = summarize(report, { ...doc, json: { asset: doc.json.asset } });
    summary.summaryError = String(err && err.message ? err.message : err);
  }
  const toStdout = args.json === '-';
  const payload = JSON.stringify({ summary, report }, null, 2);
  if (args.json && !toStdout) {
    fs.mkdirSync(path.dirname(path.resolve(args.json)), { recursive: true });
    fs.writeFileSync(args.json, payload);
  }
  if (toStdout) console.log(payload);
  else if (args.quiet) console.log(`${path.basename(file)}: ${summary.valid ? 'VALID' : 'INVALID'} (${summary.errors} errors, ${summary.warnings} warnings)`);
  else {
    console.log(formatSummary(summary, { show: args.show !== undefined ? Number(args.show) : 3 }));
    if (args.json) console.log(`\njson: ${path.resolve(args.json)}`);
  }
  if (summary.errors > 0) return 1;
  if (args.strict && summary.warnings > 0) return 1;
  return 0;
}

const isCli = process.argv[1] && path.resolve(process.argv[1]) === path.resolve(new URL(import.meta.url).pathname);
if (isCli) runMain(main, USAGE);
