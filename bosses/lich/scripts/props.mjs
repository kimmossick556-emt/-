// rest-pose prop sheet: every fx joint at scale 1
import { createRequire } from 'node:module';
const { chromium } = createRequire('/opt/node-tools/node_modules/')('playwright');
const sharp = (await import('/home/user/-/bosses/tools/node_modules/sharp/lib/index.js')).default;
const [html, out] = process.argv.slice(2);
const W = 800, H = 600;
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: W, height: H } });
page.on('pageerror', (e) => console.log('pageerror', String(e).slice(0, 300)));
await page.goto('file://' + html); await page.addStyleTag({ content: '#stage{position:fixed!important;inset:0!important;width:100vw!important;height:100vh!important;max-height:none!important;aspect-ratio:auto!important;z-index:9999} .hint,.badge{display:none!important}' });
await page.waitForFunction('window.__lich && window.__lich.ready()', null, { timeout: 240000 });
await page.evaluate(() => { window.dispatchEvent(new Event('resize')); const L = window.__lich; L.pause(); L.rest(); L.stage.LU; });
const cams = [[[0, 9, 13], [0, 2.4, 3]], [[13, 5, 3.5], [0, 2.4, 3]], [[0.01, 16, 2.5], [0, 0, 2.5]], [[4.5, 4.8, 7], [0, 3.6, 0]]];
const bufs = [];
for (const c of cams) { await page.evaluate(([p, t]) => { window.__lich.setCam(p, t); window.__lich.step(1, 0.016); }, c); await page.waitForTimeout(300); bufs.push(await page.screenshot({ timeout: 90000 })); }
await sharp({ create: { width: W * 2, height: H * 2, channels: 3, background: '#000' } }).composite(bufs.map((b, i) => ({ input: b, left: (i % 2) * W, top: (i >> 1) * H }))).png().toFile(out);
await browser.close(); console.log(out);
