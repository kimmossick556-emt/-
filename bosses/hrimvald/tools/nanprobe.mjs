import { createRequire } from 'node:module';
const { chromium } = createRequire('/opt/node-tools/node_modules/')('playwright');
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: 992, height: 900 } });
page.on('pageerror', (e) => console.log('pageerror', String(e).slice(0, 300)));
await page.goto('file:///home/user/-/bosses/hrimvald/Hrimvald_Boss_Viewer.html?test'); await page.waitForFunction('window.__hvReady || window.__hvError', null, { timeout: 240000 });
for (const t of [10.0, 10.1, 11.2]) {
  const r = await page.evaluate((t) => { window.__hv.shot(t); const bad = window.__hv.nan();
    // sample the canvas: mean of a coarse grid
    const c = document.getElementById('c'); const gl = c.getContext('webgl2'); const w = gl.drawingBufferWidth, h = gl.drawingBufferHeight; const px = new Uint8Array(4); let sum = 0, n = 0;
    for (let y = 0.1; y < 1; y += 0.2) for (let x = 0.1; x < 1; x += 0.2) { gl.readPixels(Math.floor(x * w), Math.floor(y * h), 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); sum += px[0] + px[1] + px[2]; n++; }
    return { bad, mean: sum / n / 3 }; }, t);
  console.log(t, JSON.stringify(r));
}
await browser.close();
