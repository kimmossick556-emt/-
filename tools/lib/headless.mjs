// Node-side plumbing for the headless tools: a local static server on a random port,
// a Chromium instance with software WebGL, and a thin RPC wrapper around the harness page.

import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

export const TOOLS_DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.mjs': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json',
  '.glb': 'model/gltf-binary',
  '.gltf': 'model/gltf+json',
  '.bin': 'application/octet-stream',
  '.fbx': 'application/octet-stream',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.webp': 'image/webp',
  '.ktx2': 'image/ktx2',
  '.wasm': 'application/wasm',
};

/** Chromium flags that give a deterministic software WebGL2 context without a GPU. */
export const CHROMIUM_ARGS = ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--force-color-profile=srgb', '--hide-scrollbars'];

/** Locate Playwright (globally installed in the build environment). */
export function loadPlaywright() {
  const require = createRequire(import.meta.url);
  const candidates = ['playwright', 'playwright-core', '/opt/node-tools/node_modules/playwright'];
  for (const id of candidates) {
    try { return require(id); } catch { /* try next */ }
  }
  throw new Error('playwright is not installed (expected a global install; never run "playwright install" here)');
}

/**
 * Serve `tools/` at `/` and one asset directory at `/asset/`.
 * @param {{assetDir?: string}} options
 * @returns {Promise<{port: number, origin: string, close: () => Promise<void>}>}
 */
export function startServer({ assetDir } = {}) {
  const roots = [['/asset/', assetDir], ['/', TOOLS_DIR]];
  const server = http.createServer((req, res) => {
    let pathname;
    try { pathname = decodeURIComponent(new URL(req.url, 'http://x').pathname); } catch { pathname = '/'; }
    for (const [prefix, dir] of roots) {
      if (!dir || !pathname.startsWith(prefix)) continue;
      const file = path.resolve(dir, pathname.slice(prefix.length));
      if (file !== dir && !file.startsWith(dir + path.sep)) break;
      fs.readFile(file, (err, data) => {
        if (err) { res.writeHead(404); res.end('not found'); return; }
        res.writeHead(200, { 'Content-Type': MIME[path.extname(file).toLowerCase()] || 'application/octet-stream', 'Cache-Control': 'no-store' });
        res.end(data);
      });
      return;
    }
    res.writeHead(404);
    res.end('not found');
  });
  return new Promise((resolve, reject) => {
    server.on('error', reject);
    server.listen(0, '127.0.0.1', () => {
      const port = server.address().port;
      resolve({
        port,
        origin: `http://127.0.0.1:${port}`,
        close: () => new Promise((r) => { server.closeAllConnections?.(); server.close(() => r()); }),
      });
    });
  });
}

/**
 * Open the harness page for one asset file.
 *
 * @param {object} options
 * @param {string} options.asset     path of the GLB / glTF / FBX
 * @param {number} options.width     output width in pixels
 * @param {number} options.height    output height in pixels
 * @param {boolean} [options.verbose] forward every console message of the page
 * @returns {Promise<{call: (method: string, arg?: any) => Promise<any>, assetUrl: string,
 *                    blocked: string[], pageMessages: string[], close: () => Promise<void>}>}
 */
export async function openHarness({ asset, width, height, verbose = false }) {
  const abs = path.resolve(asset);
  if (!fs.existsSync(abs)) throw new Error(`file not found: ${asset}`);
  const server = await startServer({ assetDir: path.dirname(abs) });
  const { chromium } = loadPlaywright();
  const browser = await chromium.launch({ args: CHROMIUM_ARGS });
  const blocked = [];
  const pageMessages = [];
  let page;
  try {
    const context = await browser.newContext({ viewport: { width: Math.min(width, 1920), height: Math.min(height, 1920) }, deviceScaleFactor: 1 });
    page = await context.newPage();
    // no network: everything that is not our own server is refused
    await page.route('**/*', (route) => {
      const url = route.request().url();
      if (url.startsWith(server.origin) || url.startsWith('data:') || url.startsWith('blob:')) return route.continue();
      blocked.push(url);
      return route.abort();
    });
    page.on('console', (msg) => {
      const type = msg.type();
      const text = msg.text();
      if (type === 'error' || type === 'warning') pageMessages.push(`${type}: ${text}`);
      if (verbose || type === 'error') console.error(`[page ${type}] ${text.slice(0, 500)}`);
    });
    page.on('pageerror', (err) => {
      pageMessages.push(`pageerror: ${err.message}`);
      console.error(`[page error] ${err.message}`);
    });
    await page.goto(`${server.origin}/lib/page/harness.html`);
    await page.waitForFunction('window.__harnessReady === true', null, { timeout: 60000 });
  } catch (err) {
    await browser.close();
    await server.close();
    throw err;
  }
  const call = (method, arg) => page.evaluate(([m, a]) => window.harness[m](a), [method, arg]);
  return {
    call,
    assetUrl: `${server.origin}/asset/${encodeURIComponent(path.basename(abs))}`,
    blocked,
    pageMessages,
    close: async () => { await browser.close(); await server.close(); },
  };
}

/** Write a base64 PNG to disk, creating directories as needed. */
export function writePng(file, base64) {
  fs.mkdirSync(path.dirname(path.resolve(file)), { recursive: true });
  fs.writeFileSync(file, Buffer.from(base64, 'base64'));
}
