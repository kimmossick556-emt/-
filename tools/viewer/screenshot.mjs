#!/usr/bin/env node
// Open a built viewer HTML from disk in headless Chromium, verify that it comes up
// without any network request, and take screenshots (desktop + phone by default).

import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import { parseArgs, runMain, UsageError, csv } from '../lib/cli.mjs';
import { loadPlaywright, CHROMIUM_ARGS } from '../lib/headless.mjs';

const USAGE = `usage: node tools/viewer/screenshot.mjs <viewer.html> --out-dir <dir> [options]

  --out-dir <dir>        where the PNGs and report.json go
  --viewports <list>     comma list of desktop, phone, tablet, landscape or WxH[@dpr]   (default desktop,phone)
  --hash <options>       viewer options, e.g. "view=front&anim=Walk&time=0.4&wire=1&panel=0"
                         (keys: view, anim, time, pause, speed, morph=Name:1,Other:0.5, lod, rotate, wire,
                          skeleton, shadow, bloom, panel)
  --name <text>          file name prefix                                             (default: html base name)
  --wait <ms>            extra settle time after the viewer reports ready             (default 400)
  --timeout <ms>         how long to wait for window.__ready                          (default 120000)

exit code: 0 ok, 1 viewer failed / made network requests, 2 usage, 3 crash`;

const PRESETS = {
  desktop: { width: 1280, height: 800, dpr: 1, mobile: false },
  phone: { width: 390, height: 844, dpr: 2, mobile: true },
  tablet: { width: 820, height: 1180, dpr: 1, mobile: true },
  landscape: { width: 844, height: 390, dpr: 2, mobile: true },
};

function parseViewport(text) {
  if (PRESETS[text]) return { name: text, ...PRESETS[text] };
  const m = /^(\d+)x(\d+)(?:@(\d+(?:\.\d+)?))?$/.exec(text);
  if (!m) throw new UsageError(`unknown viewport "${text}"`);
  return { name: text.replace('@', '_at_'), width: Number(m[1]), height: Number(m[2]), dpr: m[3] ? Number(m[3]) : 1, mobile: false };
}

/**
 * Screenshot a viewer file.
 * @param {string} html
 * @param {{outDir: string, viewports?: string, hash?: string, name?: string, wait?: number, timeout?: number}} options
 * @returns {Promise<object>} report
 */
export async function screenshotViewer(html, options) {
  const file = path.resolve(html);
  if (!fs.existsSync(file)) throw new UsageError(`file not found: ${html}`);
  if (!options.outDir) throw new UsageError('--out-dir is required');
  const viewports = csv(options.viewports ?? 'desktop,phone').map(parseViewport);
  const name = options.name ?? path.basename(file).replace(/\.html?$/i, '');
  const url = pathToFileURL(file).href + (options.hash ? `#${options.hash.replace(/^#/, '')}` : '');
  const outDir = path.resolve(options.outDir);
  fs.mkdirSync(outDir, { recursive: true });
  const { chromium } = loadPlaywright();
  const browser = await chromium.launch({ args: CHROMIUM_ARGS });
  const report = { file, url, ok: true, shots: [], requests: [], externalRequests: [], messages: [], info: null };
  try {
    for (const vp of viewports) {
      const context = await browser.newContext({
        viewport: { width: vp.width, height: vp.height }, deviceScaleFactor: vp.dpr, isMobile: vp.mobile, hasTouch: vp.mobile, offline: true,
      });
      const page = await context.newPage();
      page.on('request', (req) => {
        const u = req.url();
        if (u.startsWith('data:') || u.startsWith('blob:')) return;
        report.requests.push(u.slice(0, 200));
        if (!u.startsWith('file:')) report.externalRequests.push(u.slice(0, 200));
      });
      page.on('console', (msg) => {
        if (msg.type() === 'error' || msg.type() === 'warning') {
          const text = msg.text();
          if (!/GL Driver Message|KHR_parallel_shader_compile/.test(text)) report.messages.push(`${vp.name} ${msg.type()}: ${text.slice(0, 300)}`);
        }
      });
      page.on('pageerror', (err) => { report.messages.push(`${vp.name} pageerror: ${err.message}`); report.ok = false; });
      const t0 = Date.now();
      await page.goto(url);
      let ready = true;
      try {
        await page.waitForFunction('window.__ready === true || !!window.__error', null, { timeout: options.timeout ?? 120000 });
      } catch {
        ready = false;
      }
      const error = await page.evaluate('window.__error || null');
      if (!ready || error) { report.ok = false; report.messages.push(`${vp.name}: ${error || 'timed out waiting for window.__ready'}`); }
      await page.waitForTimeout(options.wait ?? 400);
      const shot = path.join(outDir, `${name}_${vp.name}.png`);
      await page.screenshot({ path: shot });
      if (!report.info) {
        report.info = await page.evaluate(() => {
          const i = window.__viewer && window.__viewer.info;
          return i ? { triangles: i.triangles, meshes: i.meshes, bones: i.bones, animations: i.animations, morphTargets: i.morphTargets, lods: i.lods } : null;
        });
      }
      report.shots.push({ viewport: vp.name, width: vp.width, height: vp.height, dpr: vp.dpr, file: shot, readyMs: Date.now() - t0 });
      await context.close();
    }
  } finally {
    await browser.close();
  }
  if (report.externalRequests.length) report.ok = false;
  fs.writeFileSync(path.join(outDir, `${name}_report.json`), JSON.stringify(report, null, 2));
  return report;
}

async function main() {
  const args = parseArgs(process.argv.slice(2), {
    flags: ['help'],
    options: ['out-dir', 'viewports', 'hash', 'name', 'wait', 'timeout'],
    alias: { h: 'help', o: 'out-dir' },
  });
  if (args.help) { console.log(USAGE); return 0; }
  if (args._.length !== 1) throw new UsageError('expected exactly one viewer HTML file');
  const report = await screenshotViewer(args._[0], {
    outDir: args.outDir, viewports: args.viewports, hash: args.hash, name: args.name,
    wait: args.wait !== undefined ? Number(args.wait) : undefined,
    timeout: args.timeout !== undefined ? Number(args.timeout) : undefined,
  });
  console.log(`${path.basename(report.file)}: ${report.ok ? 'OK' : 'FAILED'}; requests: ${report.requests.length} (${report.externalRequests.length} external)`);
  if (report.info) console.log(`  model: ${report.info.triangles} tris, ${report.info.meshes} meshes, ${report.info.bones} bones, clips [${report.info.animations.map((a) => a.name).join(', ')}], morphs [${report.info.morphTargets.join(', ')}]`);
  for (const s of report.shots) console.log(`  ${s.viewport} ${s.width}x${s.height}@${s.dpr}: ${s.file} (ready in ${s.readyMs} ms)`);
  for (const m of report.messages.slice(0, 10)) console.log(`  ${m}`);
  return report.ok ? 0 : 1;
}

const isCli = process.argv[1] && path.resolve(process.argv[1]) === path.resolve(new URL(import.meta.url).pathname);
if (isCli) runMain(main, USAGE);
