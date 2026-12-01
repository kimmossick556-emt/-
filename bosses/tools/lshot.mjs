// Deterministic stills of the Lich viewer via window.__lich.
// usage: node lshot.mjs <html> <outPrefix> <clip> <t1,t2,...> [--view battle|front|side|back|quarter] [--cam "[x,y,z],[x,y,z]"] [--w 800 --h 600] [--skel]
import { createRequire } from 'node:module';
import path from 'node:path';
const req = createRequire('/opt/node-tools/node_modules/');
const { chromium } = req('playwright');
const args = process.argv.slice(2);
const opt = (k, d) => { const i = args.indexOf('--' + k); if (i < 0) return d; const v = args[i + 1]; args.splice(i, 2); return v; };
const flag = (k) => { const i = args.indexOf('--' + k); if (i < 0) return false; args.splice(i, 1); return true; };
const W = +opt('w', 800), H = +opt('h', 600), view = opt('view', 'battle'), cam = opt('cam', null), skel = flag('skel');
const html = path.resolve(args[0]), out = args[1], clip = args[2], times = args[3].split(',').map(Number);
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
const logs = [];
page.on('console', (m) => { if (m.type() === 'error') logs.push('console: ' + m.text().slice(0, 300)); });
page.on('pageerror', (e) => logs.push('pageerror: ' + String(e).slice(0, 600)));
await page.goto('file://' + html, { waitUntil: 'load', timeout: 120000 });
// make the stage fill the viewport so the canvas is exactly W x H
await page.addStyleTag({ content: '#stage{position:fixed!important;inset:0!important;width:100vw!important;height:100vh!important;max-height:none!important;aspect-ratio:auto!important;z-index:9999;border:0!important} .hint,.badge{display:none!important}' });
await page.waitForFunction('window.__lich && window.__lich.ready()', null, { timeout: 180000 });
await page.evaluate(() => window.dispatchEvent(new Event('resize')));
await page.waitForTimeout(300);
await page.evaluate(([clip, view, cam, skel]) => { const L = window.__lich; L.pause(); L.play(clip); L.seek(clip, 0); if (cam) { const c = JSON.parse('[' + cam + ']'); L.setCam(c[0], c[1]); } else L.setView(view); if (skel) L.skeleton(true); }, [clip, view, cam, skel]);
let cur = 0; const dt = 1 / 60;
for (const t of times) {
  const n = Math.max(0, Math.round((t - cur) / dt));
  await page.evaluate(([n, dt]) => window.__lich.step(n, dt), [n, dt]); cur += n * dt;
  await page.waitForTimeout(120); // let the paused rAF loop render the stepped state
  const fn = `${out}_${clip}_${t.toFixed(2).replace('.', 'p')}.png`;
  await page.screenshot({ path: fn });
  console.log('shot', fn);
}
if (logs.length) console.log(logs.slice(0, 12).join('\n'));
await browser.close();
