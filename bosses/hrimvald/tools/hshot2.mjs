// hshot2.mjs — deterministic stills of the Hrimvald viewer (?test hooks) + contact sheet.
//   node hshot2.mjs <html> <outDir/prefix> <spec...> [--sheet sheet.png --cols 4 --tile 480] [--cam '{"p":[x,y,z],"g":[x,y,z],"f":40}'] [--w 960] [--dbg '{"fog":false}'] [--keep]
//   spec: s:<t> intro still | a:<id>:<t> attack still | i:<t> idle still (after intro)   (times ascending per attack)
//   a "cam" given per spec as a:<id>:<t>@side uses a named debug camera (side|front|back|3q|top) that follows the boss
import { createRequire } from 'node:module';
import path from 'node:path';
import fs from 'node:fs';
const req = createRequire('/opt/node-tools/node_modules/');
const { chromium } = req('playwright');
const sharp = (await import('/home/user/-/bosses/tools/node_modules/sharp/lib/index.js')).default;
const args = process.argv.slice(2);
const opt = (k, d) => { const i = args.indexOf('--' + k); if (i < 0) return d; const v = args[i + 1]; args.splice(i, 2); return v; };
const flag = (k) => { const i = args.indexOf('--' + k); if (i < 0) return false; args.splice(i, 1); return true; };
const W = +opt('w', 960), cam = opt('cam', null), sheet = opt('sheet', null), cols = +opt('cols', 4), tile = +opt('tile', 480), dbg = opt('dbg', null), keep = flag('keep');
const html = path.resolve(args[0]), out = args[1], specs = args.slice(2);
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: W + 32, height: 900 }, deviceScaleFactor: 1 });
page.setDefaultTimeout(240000);
const logs = [];
page.on('console', (m) => { if (m.type() === 'error') logs.push('console: ' + m.text().slice(0, 400)); });
page.on('pageerror', (e) => logs.push('pageerror: ' + String(e.stack || e).slice(0, 900)));
await page.goto('file://' + html + '?test', { waitUntil: 'load', timeout: 240000 });
await page.waitForFunction('window.__hvReady || window.__hvError', null, { timeout: 240000 });
const err = await page.evaluate('window.__hvError || null');
if (err) { console.log('BOOT ERROR', err); await browser.close(); process.exit(1); }
if (dbg) await page.evaluate((o) => window.__hv.dbg(o), JSON.parse(dbg));
const camObj = cam ? JSON.parse(cam) : null;
const files = [];
for (const sp0 of specs) {
  const [sp, view] = sp0.split('@');
  const [kind, a, b] = sp.split(':');
  const c = view ? { view: view.split('~')[0], dist: +(view.split('~')[1] || 0) || undefined, y: view.split('~')[2] ? +view.split('~')[2] : undefined } : camObj;
  let r;
  try {
    if (kind === 's') r = await page.evaluate(([t, c]) => window.__hv.shot(t, c), [+a, c]);
    else if (kind === 'i') r = await page.evaluate(([t, c]) => window.__hv.idle(t, c), [+a, c]);
    else if (kind === 'p') r = await page.evaluate(([n, c]) => window.__hv.pose(n, c), [a, c]);
    else r = await page.evaluate(([id, t, c]) => window.__hv.attack(id, t, c), [+a, +b, c]);
  } catch (e) { console.log('EVAL ERROR', sp0, String(e).slice(0, 600)); break; }
  // read the drawing buffer itself (a page screenshot can catch the compositor between presents and come out black)
  const fn = `${out}_${sp0.replace(/[:.@~]/g, '_')}.png`;
  const url = await page.evaluate(() => document.getElementById('c').toDataURL('image/png'));
  fs.writeFileSync(fn, Buffer.from(url.split(',')[1], 'base64'));
  files.push(fn);
  if (!sheet) console.log('shot', fn, r);
}
if (logs.length) console.log(logs.slice(0, 12).join('\n'));
await browser.close();
if (sheet && files.length) {
  const m = await sharp(files[0]).metadata(), th = Math.round(tile * m.height / m.width), rows = Math.ceil(files.length / cols);
  const tiles = await Promise.all(files.map((f) => sharp(f).resize(tile, th).toBuffer()));
  await sharp({ create: { width: tile * cols, height: th * rows, channels: 3, background: '#000' } }).composite(tiles.map((b, i) => ({ input: b, left: (i % cols) * tile, top: Math.floor(i / cols) * th }))).png().toFile(sheet);
  console.log('sheet', sheet, tile * cols, th * rows, specs.join(' '));
  if (!keep) files.forEach((f) => fs.unlinkSync(f));
}
