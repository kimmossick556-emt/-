// build.mjs — bundle src/main.js (three r170 inline, IIFE) and inline it with the GLB into one self-contained page.
//   node build.mjs [--glb assets/lich.glb] [--out Flame_Lich_Rig.html]
import { build } from '../tools/node_modules/esbuild/lib/main.js';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const here = path.dirname(fileURLToPath(import.meta.url));
const args = process.argv.slice(2);
const opt = (k, d) => { const i = args.indexOf('--' + k); return i >= 0 ? args[i + 1] : d; };
const glb = path.resolve(here, opt('glb', 'assets/lich.glb'));
const out = path.resolve(here, opt('out', 'Flame_Lich_Rig.html'));
const res = await build({
  entryPoints: [path.join(here, 'src/main.js')], bundle: true, format: 'iife', minify: !args.includes('--nomin'), write: false,
  target: 'es2020', legalComments: 'eof', nodePaths: [path.join(here, '../tools/node_modules')], loader: { '.json': 'json', '.glsl': 'text' },
  logLevel: 'warning',
});
const js = res.outputFiles[0].text.replace(/<\/script/gi, '<\\/script');
let html = fs.readFileSync(path.join(here, 'src/template.html'), 'utf8');
html = html.replace('<!--GLB-->', () => fs.readFileSync(glb).toString('base64')).replace('<!--APP-->', () => js);
fs.writeFileSync(out, html);
console.log('built', path.relative(here, out), (fs.statSync(out).size / 1e6).toFixed(2) + ' MB', '(app+three', (js.length / 1e3).toFixed(0) + ' KB, glb', (fs.statSync(glb).size / 1e6).toFixed(2) + ' MB)');
