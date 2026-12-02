// endcheck.mjs — step every attack to its end through the test hook (fixed 1/60 steps) and confirm it finishes cleanly.
import { createRequire } from 'node:module';
import path from 'node:path';
const { chromium } = createRequire('/opt/node-tools/node_modules/')('playwright');
const html = path.resolve(process.argv[2] || 'Hrimvald_Boss_Viewer.html');
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: 420, height: 700 } }); page.setDefaultTimeout(300000);
const logs = []; page.on('pageerror', (e) => logs.push('pageerror: ' + String(e.stack || e).slice(0, 500))); page.on('console', (m) => { if (m.type() === 'error') logs.push('console: ' + m.text().slice(0, 300)); });
await page.goto('file://' + html + '?test'); await page.waitForFunction('window.__hvReady || window.__hvError', null, { timeout: 300000 });
for (const id of [1, 2, 3, 4]) {
  const r = await page.evaluate((id) => { const t0 = performance.now(); const r = window.__hv.attack(id, 99); const s = window.__hv.state(); return { ret: r, atk: s.atk, home: s.home, nan: window.__hv.nan().length, ms: Math.round(performance.now() - t0) }; }, id);
  console.log('attack', id, JSON.stringify(r));
}
console.log('errors:', logs.length ? logs.join('\n') : 'none');
await browser.close();
