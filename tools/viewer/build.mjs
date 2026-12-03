#!/usr/bin/env node
// Build the single-file viewer: bundles viewer/src/main.js with three.js (esbuild),
// inlines CSS + JS + the GLB (base64) into ONE self-contained HTML. The result makes
// no network requests and can be opened straight from disk on desktop or phone.

import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { build } from 'esbuild';
import { parseArgs, runMain, UsageError, fmtBytes } from '../lib/cli.mjs';
import { readGltf } from '../lib/glb.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));

const USAGE = `usage: node tools/viewer/build.mjs --glb <file.glb> --out <file.html> [options]

  --glb <file.glb>      model to embed (binary glTF with embedded textures)
  --out <file.html>     output HTML (single file, no external requests)
  --title <text>        title shown in the viewer and the browser tab (default: GLB base name)
  --front-axis <axis>   +z | -z | +x | -x: horizontal axis the model faces (default +z),
                        or a yaw in degrees from +z towards +x for a model that faces a diagonal (e.g. -40)
  --bloom               start with the glow of emissive parts switched on
  --no-bloom            leave the glow option out of the viewer altogether
  --no-minify           keep the bundled JavaScript readable

exit code: 0 ok, 2 usage, 3 failure`;

const escapeHtml = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');

/** Bundle the viewer script into one IIFE string. */
export async function bundleViewer({ minify = true } = {}) {
  const result = await build({
    entryPoints: [path.join(HERE, 'src', 'main.js')],
    bundle: true,
    format: 'iife',
    platform: 'browser',
    target: ['es2020'],
    minify,
    legalComments: 'inline',
    write: false,
    logLevel: 'warning',
    absWorkingDir: path.resolve(HERE, '..'),
  });
  return result.outputFiles[0].text;
}

/**
 * Build the viewer HTML.
 * @param {{glb: string, out: string, title?: string, frontAxis?: string, minify?: boolean, bloom?: boolean}} options
 * @returns {Promise<{out: string, htmlBytes: number, glbBytes: number, jsBytes: number}>}
 */
export async function buildViewer({ glb, out, title, frontAxis = '+z', minify = true, bloom = false, noBloom = false }) {
  const glbPath = path.resolve(glb);
  if (!fs.existsSync(glbPath)) throw new UsageError(`file not found: ${glb}`);
  const doc = readGltf(glbPath);
  if (doc.kind !== 'glb') throw new UsageError('the viewer embeds binary .glb files only');
  const external = [...(doc.json.buffers || []), ...(doc.json.images || [])].filter((x) => x.uri && !x.uri.startsWith('data:'));
  if (external.length) throw new UsageError(`the GLB references external files (${external[0].uri}); embed them first`);
  if (!['+z', '-z', '+x', '-x'].includes(frontAxis) && !/^[+-]?\d+(\.\d+)?$/.test(frontAxis)) {
    throw new UsageError('--front-axis must be +z, -z, +x, -x or a yaw in degrees');
  }

  const js = await bundleViewer({ minify });
  const css = fs.readFileSync(path.join(HERE, 'src', 'style.css'), 'utf8');
  const template = fs.readFileSync(path.join(HERE, 'src', 'template.html'), 'utf8');
  const bytes = fs.readFileSync(glbPath);
  const name = title ?? path.basename(glbPath).replace(/\.glb$/i, '');
  const meta = { title: name, source: path.basename(glbPath), bytes: bytes.length, frontAxis, bloom: bloom && !noBloom, noBloom };

  // A literal "</script" inside inlined code would end the element early.
  const safeJs = js.replace(/<\/script/gi, '<\\/script').replace(/<!--/g, '<\\!--');
  const safeMeta = JSON.stringify(meta).replace(/</g, '\\u003c');
  const parts = {
    '__TITLE__': escapeHtml(name),
    '/*__CSS__*/': css,
    '__META__': safeMeta,
    '__GLB_BASE64__': bytes.toString('base64'),
    '/*__JS__*/': safeJs,
  };
  // Replace with functions so "$" sequences in the payloads are never interpreted.
  let html = template;
  for (const [token, value] of Object.entries(parts)) html = html.split(token).join('\u0000' + token + '\u0000');
  html = html.split('\u0000').map((piece) => (Object.prototype.hasOwnProperty.call(parts, piece) ? parts[piece] : piece)).join('');

  const outPath = path.resolve(out);
  fs.mkdirSync(path.dirname(outPath), { recursive: true });
  fs.writeFileSync(outPath, html);
  return { out: outPath, htmlBytes: Buffer.byteLength(html), glbBytes: bytes.length, jsBytes: Buffer.byteLength(js) };
}

async function main() {
  const args = parseArgs(process.argv.slice(2), {
    flags: ['no-minify', 'help', 'bloom', 'no-bloom'],
    options: ['glb', 'out', 'title', 'front-axis'],
    alias: { h: 'help', o: 'out' },
  });
  if (args.help) { console.log(USAGE); return 0; }
  if (!args.glb || !args.out) throw new UsageError('--glb and --out are required');
  const r = await buildViewer({ glb: args.glb, out: args.out, title: args.title, frontAxis: (args.frontAxis ?? '+z').toLowerCase(), minify: !args.noMinify, bloom: Boolean(args.bloom), noBloom: Boolean(args.noBloom) });
  console.log(`viewer: ${r.out}`);
  console.log(`  html ${fmtBytes(r.htmlBytes)} = script ${fmtBytes(r.jsBytes)} + model ${fmtBytes(r.glbBytes)} (base64 ${fmtBytes(Math.ceil(r.glbBytes / 3) * 4)})`);
  return 0;
}

const isCli = process.argv[1] && path.resolve(process.argv[1]) === path.resolve(new URL(import.meta.url).pathname);
if (isCli) runMain(main, USAGE);
