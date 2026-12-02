// Deterministic stills of the Lich viewer through window.__lich, several clips/cameras in one browser session.
// usage: node scripts/shot.mjs <html> <outDir> <name> <spec...> [--w 800 --h 600] [--cols 4] [--skel] [--nosheet]
//   spec: "<clip>@<t1,t2,...>@<view|[x,y,z],[x,y,z]>"   (view: front|side|back|quarter|battle; default battle)
// Writes <outDir>/<name>_<clip>_<i>.png and a contact sheet <outDir>/<name>.png
import { createRequire } from 'node:module';
import path from 'node:path';
import fs from 'node:fs';
const req = createRequire('/opt/node-tools/node_modules/');
const { chromium } = req('playwright');
const sharp = (await import('/home/user/-/bosses/tools/node_modules/sharp/lib/index.js')).default;
const args = process.argv.slice(2);
const opt = (k, d) => { const i = args.indexOf('--' + k); if (i < 0) return d; const v = args[i + 1]; args.splice(i, 2); return v; };
const flag = (k) => { const i = args.indexOf('--' + k); if (i < 0) return false; args.splice(i, 1); return true; };
const hideRe = opt('hide', null);
const W = +opt('w', 800), H = +opt('h', 600), cols = +opt('cols', 4), skel = flag('skel'), nosheet = flag('nosheet'), keep = flag('keep');
const html = path.resolve(args[0]), outDir = args[1], name = args[2], specs = args.slice(3);
fs.mkdirSync(outDir, { recursive: true });
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
const logs = [];
page.on('console', (m) => { if (m.type() === 'error') logs.push('console: ' + m.text().slice(0, 400)); });
page.on('pageerror', (e) => logs.push('pageerror: ' + String(e.stack || e).slice(0, 900)));
await page.goto('file://' + html, { waitUntil: 'load', timeout: 180000 });
await page.addStyleTag({ content: '#stage{position:fixed!important;inset:0!important;width:100vw!important;height:100vh!important;max-height:none!important;aspect-ratio:auto!important;z-index:9999;border:0!important;border-radius:0!important} .hint,.badge{display:none!important}' });
try { await page.waitForFunction('window.__lich && window.__lich.ready()', null, { timeout: 240000 }); }
catch (e) { console.log('NOT READY', logs.join('\n')); await browser.close(); process.exit(1); }
await page.evaluate(() => window.dispatchEvent(new Event('resize')));
await page.waitForTimeout(400);
if (hideRe) await page.evaluate((r) => window.__lich.hide(r), hideRe);
const files = [];
for (const sp of specs) {
  const [clip, ts, cam = 'battle', sk = ''] = sp.split('@');
  const times = ts.split(',').map(Number);
  await page.evaluate(([clip, cam, skel]) => { const L = window.__lich; L.pause(); L.play(clip); L.seek(clip, 0);
    if (cam[0] === '[') { const c = JSON.parse('[' + cam + ']'); L.setCam(c[0], c[1]); } else L.setView(cam); L.skeleton(!!skel); }, [clip, cam, skel || sk === 'skel']);
  let cur = 0; const dt = 1 / 60;
  for (let i = 0; i < times.length; i++) {
    const n = Math.max(0, Math.round((times[i] - cur) / dt));
    await page.evaluate(([n, dt]) => window.__lich.step(n, dt), [n, dt]); cur += n * dt;
    await page.waitForTimeout(150);
    const fn = path.join(outDir, `${name}_${clip}_${String(files.length).padStart(2, '0')}.png`);
    for (let k = 0; k < 3; k++) { try { await page.screenshot({ path: fn, timeout: 90000 }); break; } catch (e) { if (k === 2) throw e; } }
    files.push({ fn, label: `${clip.replace(/Attack\d_/, '')} ${times[i].toFixed(2)}s` });
  }
}
if (logs.length) console.log(logs.slice(0, 12).join('\n'));
await browser.close();
if (!nosheet) {
  const rows = Math.ceil(files.length / cols);
  const tiles = await Promise.all(files.map(async (f) => {
    const svg = `<svg width="${W}" height="${H}"><rect x="6" y="6" width="${f.label.length * 9 + 14}" height="24" fill="rgba(0,0,0,0.6)"/><text x="12" y="23" font-family="monospace" font-size="15" fill="#ffd9a8">${f.label}</text></svg>`;
    return sharp(f.fn).composite([{ input: Buffer.from(svg), left: 0, top: 0 }]).png().toBuffer();
  }));
  const out = path.join(outDir, name + '.png');
  await sharp({ create: { width: W * cols, height: H * rows, channels: 3, background: '#000' } })
    .composite(tiles.map((b, i) => ({ input: b, left: (i % cols) * W, top: Math.floor(i / cols) * H }))).png().toFile(out);
  console.log('sheet', out, W * cols, H * rows);
  if (!keep) files.forEach((f) => fs.unlinkSync(f.fn));
}
