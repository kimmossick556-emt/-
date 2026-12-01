// Deterministic stills of the Hrimvald viewer via its ?test hooks.
// usage: node hshot.mjs <html> <outPrefix> <spec...>   spec: "s:<t>" intro still, "a:<id>:<t>" attack still
//        options: --w 960 --h 412 --sheet out.png (contact sheet, cols via --cols)
import { createRequire } from 'node:module';
import path from 'node:path';
const req = createRequire('/opt/node-tools/node_modules/');
const { chromium } = req('playwright');
const args = process.argv.slice(2);
const opt = (k, d) => { const i = args.indexOf('--' + k); if (i < 0) return d; const v = args[i + 1]; args.splice(i, 2); return v; };
const W = +opt('w', 960), H = +opt('h', 412), cam = opt('cam', null);
const html = path.resolve(args[0]), out = args[1], specs = args.slice(2);
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: W + 32, height: H + 400 }, deviceScaleFactor: 1 });
const logs = [];
page.on('console', (m) => { if (m.type() === 'error') logs.push('console: ' + m.text().slice(0, 300)); });
page.on('pageerror', (e) => logs.push('pageerror: ' + String(e).slice(0, 600)));
await page.goto('file://' + html + '?test', { waitUntil: 'load', timeout: 120000 });
await page.waitForFunction('window.__hvReady || window.__hvError', null, { timeout: 180000 });
const err = await page.evaluate('window.__hvError || null');
if (err) { console.log('BOOT ERROR', err); await browser.close(); process.exit(1); }
const camObj = cam ? JSON.parse(cam) : null;
for (const sp of specs) {
  const [kind, a, b] = sp.split(':');
  let r;
  if (kind === 's') r = await page.evaluate(([t, c]) => window.__hv.shot(t, c), [+a, camObj]);
  else r = await page.evaluate(([id, t, c]) => window.__hv.attack(id, t, c), [+a, +b, camObj]);
  const box = await page.evaluate(() => { const r = document.getElementById('stage').getBoundingClientRect(); return { x: r.x + window.scrollX, y: r.y + window.scrollY, width: r.width, height: r.height }; });
  const fn = `${out}_${sp.replace(/[:.]/g, '_')}.png`;
  await page.screenshot({ path: fn, clip: box, fullPage: true });
  console.log('shot', fn, r);
}
if (logs.length) console.log(logs.slice(0, 12).join('\n'));
await browser.close();
