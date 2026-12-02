// livecheck.mjs — run the real page (no ?test): skip the intro, fire every attack once, report console/page errors.
import { createRequire } from 'node:module';
import path from 'node:path';
const { chromium } = createRequire('/opt/node-tools/node_modules/')('playwright');
const html = path.resolve(process.argv[2] || 'Hrimvald_Boss_Viewer.html');
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: 420, height: 700 } }); page.setDefaultTimeout(600000);
const logs = [];
page.on('console', (m) => { if (m.type() === 'error' || m.type() === 'warning') logs.push(m.type() + ': ' + m.text().slice(0, 300)); });
page.on('pageerror', (e) => logs.push('pageerror: ' + String(e.stack || e).slice(0, 600)));
await page.goto('file://' + html, { waitUntil: 'load', timeout: 240000 });
await page.waitForFunction('window.__hvReady || window.__hvError', null, { timeout: 240000 });
console.log('boot error:', await page.evaluate('window.__hvError || null'));
await page.waitForTimeout(6000);                       // some of the intro in real time
await page.evaluate(() => document.getElementById('btnSkip').click()); await page.waitForTimeout(1500);
for (const id of [1, 2, 3, 4]) {
  await page.waitForFunction((id) => !document.querySelector(`[data-attack="${id}"]`).disabled, id, { timeout: 600000 });
  await page.evaluate((id) => document.querySelector(`[data-attack="${id}"]`).click(), id);
  await page.waitForTimeout(2500);
  console.log('attack', id, 'state', JSON.stringify(await page.evaluate(() => { const s = window.__hv.state(); return { atk: s.atk, nan: window.__hv.nan().length }; })));
}
await page.waitForFunction(() => !document.querySelector('[data-attack="1"]').disabled, null, { timeout: 240000 });
await page.evaluate(() => document.getElementById('btnReplay').click()); await page.waitForTimeout(3000);
console.log('errors:', logs.length ? '\n' + [...new Set(logs)].slice(0, 15).join('\n') : 'none');
await browser.close();
