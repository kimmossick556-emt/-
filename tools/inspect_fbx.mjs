#!/usr/bin/env node
// Independent FBX check: read the file statically (global settings, object counts) and
// load it with three.js' FBXLoader in headless Chromium to prove it is readable outside
// Blender. Reports skeleton, meshes, clips, morph targets, bounding box, unit scale and
// renders a small preview sheet.

import fs from 'node:fs';
import path from 'node:path';
import { parseArgs, runMain, UsageError, csv, fmtInt, fmtBytes, fmtNum, table } from './lib/cli.mjs';
import { openHarness, writePng } from './lib/headless.mjs';
import { readFbxStatic, describeAxes } from './lib/fbx_static.mjs';

const USAGE = `usage: node tools/inspect_fbx.mjs <file.fbx> [options]

  --json <out.json>       write the full report as JSON ("-" = stdout, suppresses text)
  --sheet <out.png>       preview contact sheet (default views: front, hero34)
  --out-dir <dir>         also write one PNG per view there
  --views <list>          views for the preview (same names as render_glb.mjs)   (default front,hero34)
  --animation <name>      pose the preview with this clip (default: rest pose)
  --time <fraction>       clip fraction 0..1 used with --animation               (default 0.5)
  --size <N>              preview image size in pixels                            (default 640)
  --front-axis <axis>     +z | -z | +x | -x                                      (default +z)
  --background <value>    CSS colour, "transparent" or "gradient"                (default gradient)
  --bones                 list every bone name in the text report
  --expect-height <m>     fail when the height in meters differs by more than 10 %
  --no-render             skip the preview render
  --verbose               forward the page console

exit code: 0 readable, 1 not readable / check failed, 2 usage, 3 crash`;

/** Scale a bbox object by a factor. */
function scaleBox(b, f) {
  if (!b) return null;
  const r = (a) => a.map((x) => Math.round(x * f * 1e5) / 1e5);
  return { min: r(b.min), max: r(b.max), size: r(b.size), center: r(b.center) };
}

/**
 * Inspect an FBX file.
 * @param {string} file
 * @param {object} args parsed CLI options (camelCase)
 * @returns {Promise<object>} report
 */
export async function inspectFbx(file, args = {}) {
  const abs = path.resolve(file);
  if (!fs.existsSync(abs)) throw new UsageError(`file not found: ${file}`);
  const size = args.size !== undefined ? Number(args.size) : 640;
  if (!Number.isInteger(size) || size < 16 || size > 4096) throw new UsageError('--size must be an integer between 16 and 4096');
  const views = csv(args.views ?? 'front,hero34');
  const frontAxis = (args.frontAxis ?? '+z').toLowerCase();
  if (!['+z', '-z', '+x', '-x'].includes(frontAxis)) throw new UsageError('--front-axis must be +z, -z, +x or -x');
  const background = args.background ?? 'gradient';
  const doRender = !args.noRender && (args.sheet || args.outDir);
  const report = { file: abs, fileSize: fs.statSync(abs).size, static: null, three: null, checks: [], renders: [], sheet: null, pageMessages: [] };
  const check = (name, ok, detail) => report.checks.push({ name, ok: !!ok, detail });

  try {
    report.static = readFbxStatic(abs);
    check('static parse', true, `${report.static.format} FBX ${report.static.version}, ${report.static.creator ?? 'unknown creator'}`);
  } catch (err) {
    report.static = { error: String(err.message || err) };
    check('static parse', false, report.static.error);
  }

  const harness = await openHarness({ asset: abs, width: size, height: size, verbose: !!args.verbose });
  try {
    const env = await harness.call('init', { width: size, height: size, supersample: 1, tone: 'neutral', exposure: 1, fov: 30 });
    let model;
    try {
      model = await harness.call('load', { url: harness.assetUrl, kind: 'fbx' });
    } catch (err) {
      check('FBXLoader load', false, String(err.message || err).split('\n')[0]);
      report.pageMessages = harness.pageMessages;
      return report;
    }
    const unit = model.unitScaleFactor ?? report.static?.globalSettings?.UnitScaleFactor ?? 1;
    const metersPerUnit = unit / 100;
    report.three = {
      renderer: env,
      ...model,
      metersPerUnit,
      bboxMeters: scaleBox(model.bbox, metersPerUnit),
    };
    check('FBXLoader load', true, `${model.meshes} mesh(es), ${fmtInt(model.triangles)} triangles in ${model.loadMs} ms`);
    check('has geometry', model.triangles > 0, `${fmtInt(model.triangles)} triangles`);
    check('skeleton', model.bones > 0, `${model.bones} bones, ${model.skinnedMeshes} skinned mesh(es)`);
    check('animation clips', model.animations.length > 0, model.animations.map((a) => `${a.name} ${fmtNum(a.duration, 2)}s`).join(', ') || 'none');
    if (model.failedResources.length) check('external resources', false, `failed to load: ${model.failedResources.slice(0, 4).join(', ')}`);
    const st = report.static && !report.static.error ? report.static : null;
    if (st) {
      const staticBones = st.objects['Model/LimbNode'] || 0;
      if (staticBones) check('bone count matches file', staticBones === model.bones, `file ${staticBones} LimbNodes, three.js ${model.bones} bones`);
      const leaf = st.boneNames.filter((n) => /_end$/.test(n));
      if (leaf.length) check('no leaf "_end" bones', false, `${leaf.length} leaf bones (export with add_leaf_bones=False): ${leaf.slice(0, 4).join(', ')}`);
      const piped = st.animationStacks.filter((s) => s.name.includes('|'));
      if (piped.length) check('clean clip names', false, `stack names carry the armature prefix: ${piped.slice(0, 4).map((s) => s.name).join(', ')}`);
      const morphFile = st.blendShapeChannels.length;
      if (morphFile || model.morphTargets.length) check('morph targets match file', morphFile === model.morphTargets.length, `file ${morphFile} blend shape channels, three.js ${model.morphTargets.length}`);
    }
    if (args.expectHeight !== undefined && report.three.bboxMeters) {
      const want = Number(args.expectHeight);
      const got = report.three.bboxMeters.size[1];
      check('height in meters', Math.abs(got - want) <= want * 0.1, `${fmtNum(got, 4)} m (expected ${want} m +-10 %)`);
    }

    if (doRender) {
      let pose = { animation: null };
      if (args.animation) {
        const clip = model.animations.find((a) => a.name === args.animation);
        if (!clip) throw new UsageError(`animation "${args.animation}" not found; available: ${model.animations.map((a) => a.name).join(', ') || '(none)'}`);
        pose = { animation: clip.name, fraction: args.time !== undefined ? Number(args.time) : 0.5 };
      }
      await harness.call('setPose', pose);
      await harness.call('clearFramePoints');
      await harness.call('addFramePoints');
      const prefix = path.basename(abs).replace(/\.fbx$/i, '');
      for (const view of views) {
        const label = pose.animation ? `${view} | ${pose.animation} ${pose.fraction.toFixed(2)}` : view;
        const r = await harness.call('render', { view, frontAxis, background, label, row: '', keepCell: !!args.sheet, cellSize: Math.min(size, 512), returnPng: !!args.outDir });
        let outFile = null;
        if (args.outDir) {
          outFile = path.resolve(args.outDir, `${prefix}_fbx_${view}.png`);
          writePng(outFile, r.png);
        }
        report.renders.push({ file: outFile, view, ms: r.ms, drawCalls: r.drawCalls });
      }
      if (args.sheet) {
        const bm = report.three.bboxMeters;
        const s = await harness.call('sheet', {
          cols: Math.min(views.length, 4), background,
          title: `${path.basename(abs)} (FBXLoader)`,
          subtitle: `${fmtInt(model.triangles)} tris, ${model.meshes} meshes, ${model.bones} bones, ${model.animations.length} clips, ${model.morphTargets.length} morphs | unit ${unit} cm${bm ? `, height ${fmtNum(bm.size[1], 3)} m` : ''}`,
        });
        const sheetFile = path.resolve(args.sheet);
        writePng(sheetFile, s.png);
        report.sheet = { file: sheetFile, width: s.width, height: s.height };
      }
    }
    report.pageMessages = harness.pageMessages.filter((m) => !/GL Driver Message|KHR_parallel_shader_compile/.test(m));
    report.blockedRequests = harness.blocked;
  } finally {
    await harness.close();
  }
  return report;
}

/** Text rendering of the report. */
export function formatFbxReport(r, { listBones = false } = {}) {
  const L = [];
  const v3 = (a, d = 4) => `[${a.map((x) => fmtNum(x, d)).join(', ')}]`;
  L.push(`${path.basename(r.file)}  (${fmtBytes(r.fileSize)})`);
  const st = r.static;
  if (st && !st.error) {
    const gs = st.globalSettings;
    L.push(`  file: ${st.format} FBX ${st.version}, ${st.creator ?? 'unknown creator'}`);
    L.push(`  axes: ${describeAxes(gs)}; UnitScaleFactor ${gs.UnitScaleFactor ?? '?'} (1 unit = ${gs.UnitScaleFactor ?? '?'} cm); frame rate ${gs.CustomFrameRate ?? '?'} (TimeMode ${gs.TimeMode ?? '?'})`);
    L.push(`  objects: ${Object.entries(st.objects).map(([k, v]) => `${k} ${v}`).join(', ')}`);
    if (st.animationStacks.length) L.push(`  animation stacks: ${st.animationStacks.map((s) => `${s.name}${s.durationSeconds !== null ? ` ${fmtNum(s.durationSeconds, 2)}s` : ''}`).join(', ')}`);
    if (st.blendShapeChannels.length) L.push(`  blend shape channels: ${st.blendShapeChannels.join(', ')}`);
    if (st.textures.length) L.push(`  textures: ${st.textures.map((t) => t.relativeFilename ?? t.name).join(', ')} (${st.embeddedMedia} embedded)`);
  }
  const t = r.three;
  if (t) {
    L.push('', 'three.js FBXLoader');
    L.push(`  triangles ${fmtInt(t.triangles)}  vertices ${fmtInt(t.vertices)}  meshes ${t.meshes} (${t.skinnedMeshes} skinned)  bones ${t.bones}  skeletons ${t.skeletons}  depth ${t.hierarchyDepth}`);
    if (t.bbox) {
      L.push(`  bbox (loader units): size ${v3(t.bbox.size)}  min ${v3(t.bbox.min)}  max ${v3(t.bbox.max)}`);
      L.push(`  bbox (meters, x${t.metersPerUnit}): size ${v3(t.bboxMeters.size)}  height ${fmtNum(t.bboxMeters.size[1], 4)} m`);
    }
    if (t.rootRotationDeg && t.rootRotationDeg.some((x) => Math.abs(x) > 0.01)) L.push(`  root rotation applied by the loader: ${v3(t.rootRotationDeg, 2)} deg`);
    const rows = [['mesh', 'tris', 'verts', 'skinned', 'material', 'morph targets']];
    for (const m of t.meshList) rows.push([m.name, fmtInt(m.triangles), fmtInt(m.vertices), m.skinned ? 'yes' : 'no', m.material || '-', m.morphTargets.join(',') || '-']);
    L.push(table(rows, { align: ['l', 'r', 'r'] }));
    if (t.animations.length) {
      L.push('  clips:');
      L.push(table(t.animations.map((a) => [a.name, `${fmtNum(a.duration, 3)} s`, `${a.tracks} tracks`]), { indent: '    ', align: ['l', 'r', 'r'] }));
    }
    if (t.morphTargets.length) L.push(`  morph targets: ${t.morphTargets.join(', ')}`);
    L.push(`  materials: ${t.materials.map((m) => `${m.name || '(unnamed)'}[${m.type}${m.transparent ? ', transparent' : ''}]`).join(', ') || '-'}`);
    if (listBones) L.push(`  bones: ${t.boneNames.join(', ')}`);
    else L.push(`  bones: ${t.boneNames.slice(0, 10).join(', ')}${t.boneNames.length > 10 ? `, ... (${t.boneNames.length} total, --bones lists all)` : ''}`);
  }
  L.push('', 'Checks');
  for (const c of r.checks) L.push(`  ${c.ok ? 'ok  ' : 'FAIL'} ${c.name}: ${c.detail}`);
  for (const m of (r.pageMessages || []).slice(0, 6)) L.push(`  page ${m.slice(0, 240)}`);
  if (r.sheet) L.push('', `sheet: ${r.sheet.file} (${r.sheet.width}x${r.sheet.height})`);
  return L.join('\n');
}

/** The file counts as readable when three.js loaded geometry from it. */
export function isReadable(report) {
  return !!report.three && report.three.triangles > 0;
}

async function main() {
  const args = parseArgs(process.argv.slice(2), {
    flags: ['bones', 'no-render', 'verbose', 'help'],
    options: ['json', 'sheet', 'out-dir', 'views', 'animation', 'time', 'size', 'front-axis', 'background', 'expect-height'],
    alias: { h: 'help' },
  });
  if (args.help) { console.log(USAGE); return 0; }
  if (args._.length !== 1) throw new UsageError('expected exactly one input file');
  const report = await inspectFbx(args._[0], args);
  const toStdout = args.json === '-';
  if (args.json && !toStdout) {
    fs.mkdirSync(path.dirname(path.resolve(args.json)), { recursive: true });
    fs.writeFileSync(args.json, JSON.stringify(report, null, 2));
  }
  if (toStdout) console.log(JSON.stringify(report, null, 2));
  else {
    console.log(formatFbxReport(report, { listBones: args.bones }));
    if (args.json) console.log(`json:  ${path.resolve(args.json)}`);
  }
  const hard = ['static parse', 'FBXLoader load', 'has geometry', 'height in meters'];
  const failed = report.checks.filter((c) => !c.ok && hard.includes(c.name));
  return isReadable(report) && !failed.length ? 0 : 1;
}

const isCli = process.argv[1] && path.resolve(process.argv[1]) === path.resolve(new URL(import.meta.url).pathname);
if (isCli) runMain(main, USAGE);
