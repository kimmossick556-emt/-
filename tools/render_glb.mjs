#!/usr/bin/env node
// Headless three.js renderer for GLB / glTF files (Chromium + software WebGL).
// Shows the asset the way a real-time engine does: standard glTF PBR materials,
// skinning, morph targets, alpha blending, emissive, vertex colours.

import fs from 'node:fs';
import path from 'node:path';
import { parseArgs, runMain, UsageError, csv, fmtInt } from './lib/cli.mjs';
import { openHarness, writePng } from './lib/headless.mjs';

export const VIEW_NAMES = ['front', 'back', 'left', 'right', 'top', 'bottom', 'hero34', 'back34'];

const USAGE = `usage: node tools/render_glb.mjs <file.glb|file.gltf> (--out-dir <dir> | --sheet <out.png>) [options]

views
  --views <list>          comma list of ${VIEW_NAMES.join(', ')},
                          az<deg>el<deg> (e.g. az30el15) or "all"   (default hero34,front,left,back)
  --front-axis <axis>     +z | -z | +x | -x | auto                 (default +z = glTF convention;
                          a Blender model facing -Y exports facing +Z). "auto" guesses from node names
  --ortho                 orthographic projection (default: perspective)
  --fov <deg>             vertical field of view for perspective     (default 30)
  --margin <f>            empty border as a fraction of the image    (default 0.06)
  --frame <union|pose>    frame all poses identically (default) or every pose on its own

pose
  --animation <name|all>  clip to sample ("all" = every clip)
  --times <list>          fractions of the clip, e.g. 0,0.25,0.5,0.75 (1 = last keyframe)
  --frames <n>            n evenly spaced fractions i/n (alternative to --times)
  --seconds <list>        absolute times in seconds (alternative to --times)
  --morph <NAME=VALUE>    morph target override; repeatable / comma separated
  --each-morph            one variant per morph target (set to 1.0), plus the neutral pose
  --lod <n|all|each>      which *_LODn nodes to show (default: lowest index; "each" = one variant per LOD)

look
  --size <N|WxH>          image size in pixels                       (default 768)
  --ss <n>                supersampling factor on top of MSAA        (default 1)
  --background <value>    CSS colour, "transparent" or "gradient"    (default gradient)
  --wireframe             clay shading + wireframe overlay
  --skeleton              draw the bones on top
  --ground                soft contact shadow on the ground plane
  --light <camera|world>  key light follows the camera (default) or stays in front of the model
  --tone <name>           neutral | aces | agx | linear | none       (default neutral)
  --exposure <f>          tone mapping exposure                      (default 1)
  --env-intensity <f>     image based lighting strength              (default: studio preset)
  --key-intensity <f>     key light strength                         (default: studio preset)
  --rim-intensity <f>     rim light strength                         (default: studio preset)

output
  --out-dir <dir>         write one PNG per view/variant there
  --prefix <text>         file name prefix                           (default: input base name)
  --sheet <out.png>       labelled contact sheet of everything rendered
  --sheet-cell <px>       longer side of one sheet cell               (default 384)
  --sheet-cols <n>        cells per sheet row
  --stats <out.json>      stats JSON path (default <out-dir>/<prefix>_stats.json or <sheet>.json)
  --verbose               forward the page console

exit code: 0 ok, 2 usage, 3 failure`;

/** Parse "768" or "1024x768" into [w, h]. */
function parseSize(text) {
  const m = /^(\d+)(?:x(\d+))?$/i.exec(String(text));
  if (!m) throw new UsageError(`--size expects N or WxH, got "${text}"`);
  const w = Number(m[1]);
  const h = m[2] ? Number(m[2]) : w;
  if (w < 16 || h < 16 || w > 4096 || h > 4096) throw new UsageError('--size must be between 16 and 4096');
  return [w, h];
}

/** Parse NAME=VALUE pairs given as repeated and/or comma separated options. */
function parseMorphs(list) {
  const out = {};
  for (const item of (list || []).flatMap((s) => csv(s))) {
    const eq = item.lastIndexOf('=');
    if (eq <= 0) throw new UsageError(`--morph expects NAME=VALUE, got "${item}"`);
    const v = Number(item.slice(eq + 1));
    if (!Number.isFinite(v)) throw new UsageError(`--morph value is not a number in "${item}"`);
    out[item.slice(0, eq)] = v;
  }
  return out;
}

const slug = (s) => String(s).replace(/[^A-Za-z0-9+.=-]+/g, '_').replace(/^_+|_+$/g, '');

/**
 * Build the list of pose variants (LOD x animation x time x morph set).
 * @returns {{key: string, label: string, pose: object}[]}
 */
function buildVariants(args, names) {
  const baseMorphs = parseMorphs(args.morph);
  // --- LODs
  let lods = [undefined];
  if (args.lod !== undefined) {
    if (args.lod === 'each') {
      if (!names.lods.length) throw new UsageError('--lod each: the file has no *_LODn nodes');
      lods = names.lods;
    } else if (args.lod === 'all') lods = ['all'];
    else {
      const n = Number(args.lod);
      if (!Number.isInteger(n)) throw new UsageError('--lod expects a number, "all" or "each"');
      lods = [n];
    }
  }
  // --- animations and times
  let clips = [null];
  if (args.animation !== undefined) {
    if (args.animation === 'all') {
      if (!names.animations.length) throw new UsageError('--animation all: the file has no animations');
      clips = names.animations.map((a) => a.name);
    } else {
      if (!names.animations.some((a) => a.name === args.animation)) {
        throw new UsageError(`animation "${args.animation}" not found; available: ${names.animations.map((a) => a.name).join(', ') || '(none)'}`);
      }
      clips = [args.animation];
    }
  }
  const given = ['times', 'frames', 'seconds'].filter((k) => args[k] !== undefined);
  if (given.length > 1) throw new UsageError('use only one of --times, --frames, --seconds');
  if (given.length && args.animation === undefined) throw new UsageError(`--${given[0]} needs --animation`);
  let times = [{ fraction: 0 }];
  if (args.times !== undefined) times = csv(args.times).map((t) => ({ fraction: Number(t) }));
  if (args.frames !== undefined) {
    const n = Number(args.frames);
    if (!Number.isInteger(n) || n < 1 || n > 64) throw new UsageError('--frames expects an integer between 1 and 64');
    times = Array.from({ length: n }, (_, i) => ({ fraction: i / n }));
  }
  if (args.seconds !== undefined) times = csv(args.seconds).map((t) => ({ time: Number(t) }));
  for (const t of times) {
    if (!Number.isFinite(t.fraction ?? t.time)) throw new UsageError('time values must be numbers');
    if (t.fraction !== undefined && (t.fraction < 0 || t.fraction > 1)) throw new UsageError('--times fractions must be within 0..1');
  }
  // --- morph sets
  let morphSets = [{ morphs: baseMorphs, tag: Object.entries(baseMorphs).map(([k, v]) => `${k}=${v}`).join(' ') }];
  if (args.eachMorph) {
    if (!names.morphTargets.length) throw new UsageError('--each-morph: the file has no morph targets');
    morphSets = [{ morphs: Object.fromEntries(names.morphTargets.map((n) => [n, 0])), tag: 'neutral' }];
    for (const n of names.morphTargets) {
      morphSets.push({ morphs: { ...Object.fromEntries(names.morphTargets.map((k) => [k, 0])), ...baseMorphs, [n]: 1 }, tag: `${n}=1` });
    }
  }
  const variants = [];
  for (const lod of lods) {
    for (const clip of clips) {
      const dur = clip ? names.animations.find((a) => a.name === clip).duration : 0;
      for (const t of clip ? times : [{ fraction: 0 }]) {
        for (const ms of morphSets) {
          const labelParts = [];
          const keyParts = [];
          if (lod !== undefined) { labelParts.push(lod === 'all' ? 'all LODs' : `LOD${lod}`); keyParts.push(lod === 'all' ? 'LODall' : `LOD${lod}`); }
          if (clip) {
            const sec = t.time !== undefined ? t.time : t.fraction * dur;
            const frac = t.fraction !== undefined ? t.fraction : (dur > 0 ? t.time / dur : 0);
            labelParts.push(`${clip} ${frac.toFixed(2)} (${sec.toFixed(2)}s)`);
            keyParts.push(`${slug(clip)}_f${String(Math.round(frac * 1000)).padStart(4, '0')}`);
          }
          if (ms.tag) { labelParts.push(ms.tag); keyParts.push(`m-${slug(ms.tag)}`); }
          variants.push({
            key: keyParts.join('_'),
            label: labelParts.join(' | '),
            group: clip || '',
            pose: { animation: clip, fraction: t.fraction, time: t.time, morphs: ms.morphs, lod },
          });
        }
      }
    }
  }
  return variants;
}

/**
 * Render a file. Usable as a library from other Node scripts.
 * @param {string} file
 * @param {object} args parsed CLI options (camelCase)
 * @returns {Promise<object>} stats object (also written to disk)
 */
export async function renderGlb(file, args = {}) {
  const tStart = Date.now();
  const abs = path.resolve(file);
  if (!fs.existsSync(abs)) throw new UsageError(`file not found: ${file}`);
  if (!args.outDir && !args.sheet) throw new UsageError('need --out-dir and/or --sheet');
  const [width, height] = parseSize(args.size ?? '768');
  const ss = args.ss !== undefined ? Number(args.ss) : 1;
  if (![1, 2, 3, 4].includes(ss)) throw new UsageError('--ss must be 1, 2, 3 or 4');
  let views = csv(args.views ?? 'hero34,front,left,back');
  if (views.includes('all')) views = VIEW_NAMES.slice();
  for (const v of views) {
    if (!VIEW_NAMES.includes(v) && !/^az-?\d+(\.\d+)?el-?\d+(\.\d+)?$/i.test(v)) throw new UsageError(`unknown view "${v}" (known: ${VIEW_NAMES.join(', ')}, az<deg>el<deg>)`);
  }
  const frontOpt = (args.frontAxis ?? '+z').toLowerCase().replace(/^z$/, '+z').replace(/^x$/, '+x');
  if (!['+z', '-z', '+x', '-x', 'auto'].includes(frontOpt)) throw new UsageError('--front-axis must be +z, -z, +x, -x or auto');
  const tone = args.tone ?? 'neutral';
  if (!['neutral', 'aces', 'agx', 'linear', 'none'].includes(tone)) throw new UsageError('--tone must be neutral, aces, agx, linear or none');
  const light = args.light ?? 'camera';
  if (!['camera', 'world'].includes(light)) throw new UsageError('--light must be camera or world');
  const frameMode = args.frame ?? 'union';
  if (!['union', 'pose'].includes(frameMode)) throw new UsageError('--frame must be union or pose');
  const background = args.background ?? 'gradient';
  const prefix = args.prefix ?? path.basename(abs).replace(/\.(glb|gltf|fbx)$/i, '');
  const kind = /\.fbx$/i.test(abs) ? 'fbx' : 'glb';
  const log = args.silent ? () => {} : (s) => console.log(s);

  const harness = await openHarness({ asset: abs, width, height, verbose: !!args.verbose });
  try {
    const tLaunch = Date.now();
    const env = await harness.call('init', {
      width, height, supersample: ss, tone, exposure: args.exposure !== undefined ? Number(args.exposure) : 1,
      fov: args.fov !== undefined ? Number(args.fov) : 30,
      studio: Object.fromEntries([['envIntensity', args.envIntensity], ['keyIntensity', args.keyIntensity], ['rimIntensity', args.rimIntensity]]
        .filter(([, v]) => v !== undefined).map(([k, v]) => [k, Number(v)])),
    });
    const model = await harness.call('load', { url: harness.assetUrl, kind });
    const tLoaded = Date.now();
    const names = await harness.call('names');
    const variants = buildVariants(args, names);

    let frontAxis = frontOpt;
    const hint = model.frontAxisHint;
    if (frontOpt === 'auto') frontAxis = hint && hint.confidence >= 0.5 ? hint.axis : '+z';
    const warnings = [];
    if (frontOpt !== 'auto' && hint && hint.confidence >= 0.5 && hint.axis !== frontAxis) {
      warnings.push(`node names suggest the model faces ${hint.axis} (${hint.evidence}), but --front-axis is ${frontAxis}`);
    }

    // framing pass: remember every pose so all cells share one camera per view
    if (frameMode === 'union') {
      await harness.call('clearFramePoints');
      for (const v of variants) {
        await harness.call('setPose', v.pose);
        await harness.call('addFramePoints');
      }
    }

    const renders = [];
    const wantImages = !!args.outDir;
    const cellSize = args.sheetCell !== undefined ? Number(args.sheetCell) : 384;
    const suffix = (args.wireframe ? '_wire' : '') + (args.skeleton ? '_skel' : '');
    let renderMs = 0;
    for (const v of variants) {
      const poseInfo = await harness.call('setPose', v.pose);
      if (frameMode === 'pose') { await harness.call('clearFramePoints'); await harness.call('addFramePoints'); }
      for (const view of views) {
        const label = [view, v.label].filter(Boolean).join(' | ');
        const row = views.length === 1 ? v.group : v.key;
        const r = await harness.call('render', {
          view, frontAxis, ortho: !!args.ortho, wireframe: !!args.wireframe, skeleton: !!args.skeleton, ground: !!args.ground,
          light, margin: args.margin !== undefined ? Number(args.margin) : 0.06, background,
          label, row, keepCell: !!args.sheet, cellSize, returnPng: wantImages,
        });
        renderMs += r.ms;
        let outFile = null;
        if (wantImages) {
          outFile = path.resolve(args.outDir, `${[prefix, v.key, view].filter(Boolean).join('_')}${suffix}.png`);
          writePng(outFile, r.png);
        }
        renders.push({
          file: outFile, view, variant: v.label || 'rest', animation: poseInfo.animation, time: poseInfo.time, duration: poseInfo.duration,
          morphs: v.pose.morphs, lod: v.pose.lod ?? null, ms: r.ms, drawCalls: r.drawCalls, renderedTriangles: r.renderedTriangles, visibleTriangles: poseInfo.triangles,
        });
      }
    }

    let sheet = null;
    if (args.sheet) {
      const total = variants.length * views.length;
      const cols = args.sheetCols !== undefined ? Number(args.sheetCols)
        : (views.length > 1 && variants.length > 1 ? views.length : Math.min(4, total));
      const flags = [args.ortho ? 'ortho' : `persp ${args.fov ?? 30}deg`, `front ${frontAxis}`, tone, args.wireframe ? 'wireframe' : null, args.ground ? 'ground' : null].filter(Boolean).join(', ');
      const s = await harness.call('sheet', {
        cols, background,
        title: `${path.basename(abs)}`,
        subtitle: `${fmtInt(model.triangles)} tris, ${model.meshes} meshes, ${model.bones} bones, ${model.animations.length} clips, ${model.morphTargets.length} morphs | ${flags}`,
      });
      const sheetFile = path.resolve(args.sheet);
      writePng(sheetFile, s.png);
      sheet = { file: sheetFile, width: s.width, height: s.height, rows: s.rows, cols: s.cols, cells: s.cells };
    }

    const tEnd = Date.now();
    const stats = {
      file: abs,
      fileSize: fs.statSync(abs).size,
      renderer: env,
      options: {
        views, size: [width, height], supersample: ss, ortho: !!args.ortho, fov: args.fov !== undefined ? Number(args.fov) : 30,
        background, tone, exposure: args.exposure !== undefined ? Number(args.exposure) : 1, light, wireframe: !!args.wireframe,
        skeleton: !!args.skeleton, ground: !!args.ground, frame: frameMode,
      },
      frontAxis,
      frontAxisHint: hint,
      model,
      renders,
      sheet,
      timing: {
        startupMs: tLaunch - tStart,
        loadMs: tLoaded - tLaunch,
        renderMsTotal: Math.round(renderMs),
        renderMsPerImage: renders.length ? Math.round((renderMs / renders.length) * 10) / 10 : 0,
        wallMsPerImage: renders.length ? Math.round((tEnd - tLoaded) / renders.length) : 0,
        totalMs: tEnd - tStart,
      },
      warnings,
      pageMessages: harness.pageMessages,
      blockedRequests: harness.blocked,
    };
    const statsFile = path.resolve(args.stats ?? (args.outDir ? path.join(args.outDir, `${prefix}_stats.json`) : args.sheet.replace(/\.png$/i, '') + '.json'));
    fs.mkdirSync(path.dirname(statsFile), { recursive: true });
    fs.writeFileSync(statsFile, JSON.stringify(stats, null, 2));
    stats.statsFile = statsFile;

    const b = model.bbox;
    log(`${path.basename(abs)}: ${fmtInt(model.triangles)} tris, ${model.meshes} meshes (${model.skinnedMeshes} skinned), ${model.bones} bones, ${model.animations.length} clips, ${model.morphTargets.length} morph targets`);
    if (b) log(`  bbox size [${b.size.join(', ')}]  min [${b.min.join(', ')}]  max [${b.max.join(', ')}]`);
    if (model.lods) log(`  LODs: ${Object.entries(model.lods).map(([k, g]) => `${k} ${fmtInt(g.triangles)} tris`).join(', ')}`);
    if (model.animations.length) log(`  clips: ${model.animations.map((a) => `${a.name} (${a.duration.toFixed(2)}s)`).join(', ')}`);
    if (model.morphTargets.length) log(`  morph targets: ${model.morphTargets.join(', ')}`);
    log(`  front axis ${frontAxis}${hint ? ` (name hint: ${hint.axis}, confidence ${hint.confidence})` : ''}; ${env.gpu ?? env.webgl}`);
    log(`  rendered ${renders.length} image(s) at ${width}x${height}${ss > 1 ? ` (x${ss} supersampled)` : ''}: ${stats.timing.renderMsPerImage} ms render / ${stats.timing.wallMsPerImage} ms wall per image, total ${(stats.timing.totalMs / 1000).toFixed(1)} s`);
    for (const w of warnings) log(`  warning: ${w}`);
    const notable = harness.pageMessages.filter((m) => !/GL Driver Message|KHR_parallel_shader_compile/.test(m));
    for (const m of notable.slice(0, 8)) log(`  page ${m.slice(0, 240)}`);
    if (harness.blocked.length) log(`  blocked ${harness.blocked.length} external request(s): ${harness.blocked.slice(0, 3).join(', ')}`);
    if (wantImages) log(`  images: ${path.resolve(args.outDir)}/${prefix}_*.png`);
    if (sheet) log(`  sheet:  ${sheet.file} (${sheet.width}x${sheet.height}, ${sheet.cols}x${sheet.rows})`);
    log(`  stats:  ${statsFile}`);
    return stats;
  } finally {
    await harness.close();
  }
}

async function main() {
  const args = parseArgs(process.argv.slice(2), {
    flags: ['ortho', 'wireframe', 'skeleton', 'ground', 'each-morph', 'verbose', 'help'],
    options: ['views', 'size', 'animation', 'times', 'frames', 'seconds', 'background', 'out-dir', 'sheet', 'sheet-cell', 'sheet-cols',
      'front-axis', 'fov', 'margin', 'frame', 'lod', 'ss', 'light', 'tone', 'exposure', 'prefix', 'stats',
      'env-intensity', 'key-intensity', 'rim-intensity'],
    multi: ['morph'],
    alias: { h: 'help', o: 'out-dir' },
  });
  if (args.help) { console.log(USAGE); return 0; }
  if (args._.length !== 1) throw new UsageError('expected exactly one input file');
  await renderGlb(args._[0], args);
  return 0;
}

const isCli = process.argv[1] && path.resolve(process.argv[1]) === path.resolve(new URL(import.meta.url).pathname);
if (isCli) runMain(main, USAGE);
