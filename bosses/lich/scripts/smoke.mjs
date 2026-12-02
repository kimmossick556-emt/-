// Real-time smoke test: boots the page, drives the UI (cycle, views, skeleton, speed), reports clip changes and any errors.
import { createRequire } from 'node:module';
import path from 'node:path';
const { chromium } = createRequire('/opt/node-tools/node_modules/')('playwright');
const html = path.resolve(process.argv[2] || 'Flame_Lich_Rig.html');
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: 640, height: 900 } });
const logs = [];
page.on('console', (m) => { if (m.type() === 'error' || m.type() === 'warning') logs.push(m.type() + ': ' + m.text().slice(0, 300)); });
page.on('pageerror', (e) => logs.push('pageerror: ' + String(e.stack || e).slice(0, 600)));
await page.goto('file://' + html);
await page.waitForFunction('window.__lich && window.__lich.ready()', null, { timeout: 240000 });
const info = await page.evaluate(() => ({ stats: window.__lich.stats(), spec: document.getElementById('spec').textContent, bones: document.getElementById('badge-bones').textContent,
  labels: [...document.querySelectorAll('[data-clip] small')].map((e) => e.textContent), durs: [...document.querySelectorAll('[data-dur]')].map((e) => e.textContent), status: document.getElementById('status').hidden }));
console.log(JSON.stringify(info));
await page.evaluate(() => { document.getElementById('speed').value = 2; document.getElementById('speed').dispatchEvent(new Event('input')); });
await page.click('#btn-cycle'); await page.click('#btn-skel'); await page.click('#v-quarter');
const seen = [];
for (let i = 0; i < 40; i++) { await page.waitForTimeout(1500); const c = await page.evaluate(() => [window.__lich.current(), document.getElementById('time').textContent, document.getElementById('badge-clip').textContent]); if (!seen.length || seen[seen.length - 1][0] !== c[0]) { seen.push(c); if (seen.length >= 4) break; } }
console.log('clips seen:', JSON.stringify(seen));
await page.click('#btn-cycle'); await page.click('#m-idle'); await page.click('#btn-play'); await page.click('#btn-rot'); await page.waitForTimeout(800);
console.log('after idle:', await page.evaluate(() => [window.__lich.current(), document.getElementById('btn-play').textContent]));
console.log(logs.length ? logs.slice(0, 15).join('\n') : 'no console errors or warnings');
await browser.close();
