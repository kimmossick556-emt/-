// build.mjs — assemble the single-file Hrimvald viewer from src/ + assets/.
//   node build.mjs [--glb assets/hrimvald.glb] [--out Hrimvald_Boss_Viewer.html]
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const here = path.dirname(fileURLToPath(import.meta.url));
const args = process.argv.slice(2);
const opt = (k, d) => { const i = args.indexOf('--' + k); return i >= 0 ? args[i + 1] : d; };
const P = (f) => path.resolve(here, f);
const glb = P(opt('glb', fs.existsSync(P('assets/hrimvald.glb')) ? 'assets/hrimvald.glb' : 'assets/hrimvald_orig.glb'));
const out = P(opt('out', 'Hrimvald_Boss_Viewer.html'));
const wrap = (b64) => b64.replace(/(.{4096})/g, '$1\n');
const b64 = (f) => fs.readFileSync(f).toString('base64');
const app = fs.readFileSync(P('src/app.js'), 'utf8');
if (app.includes('</script')) throw new Error('app.js must not contain a closing script tag');
const parts = {
  '{{SHEET_JPEG_B64}}': b64(P('assets/sheet.jpg')),
  '{{HV_GLB_B64}}': wrap(b64(glb)),
  '{{HV_AXE_B64}}': wrap(b64(P('assets/axe_head.glb'))),
  '{{HV_POSES_JSON}}': JSON.stringify(JSON.parse(fs.readFileSync(P('assets/poses.json'), 'utf8'))),
  '{{APP_JS}}': app,
};
let html = fs.readFileSync(P('src/template.html'), 'utf8');
for (const [k, v] of Object.entries(parts)) { if (!html.includes(k)) throw new Error('template is missing ' + k); html = html.split(k).join(v); }
fs.writeFileSync(out, html);
console.log('built', path.relative(here, out), (fs.statSync(out).size / 1e6).toFixed(2) + ' MB', 'glb=' + path.relative(here, glb));
