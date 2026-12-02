// rigshot.mjs — rig inspector stills: rest/posed model with weight colouring and a bone overlay.
//   node rigshot.mjs <glb> <out.png> [--views "back,front,left,right,3q"] [--color all|<regex>] [--pose '{"Bone":[rx,ry,rz]}'] [--bones] [--w 480 --h 640] [--target "0,1.6,0" --dist 5]
import { createRequire } from 'node:module';
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
const req = createRequire('/opt/node-tools/node_modules/');
const { chromium } = req('playwright');
const args = process.argv.slice(2);
const opt = (k, d) => { const i = args.indexOf('--' + k); if (i < 0) return d; const v = args[i + 1]; args.splice(i, 2); return v; };
const flag = (k) => { const i = args.indexOf('--' + k); if (i < 0) return false; args.splice(i, 1); return true; };
const W = +opt('w', 480), H = +opt('h', 640), views = opt('views', 'front,back,left,3q').split(','), color = opt('color', 'all'), pose = opt('pose', '{}'), bonesOn = flag('bones');
const target = opt('target', '0,1.65,0').split(',').map(Number), dist = +opt('dist', 5.2);
const glb = path.resolve(args[0]), out = args[1];
const THREE_DIR = '/home/user/-/bosses/tools/node_modules/three';
const page_html = `<!doctype html><html><body style="margin:0;background:#20242c"><canvas id=c></canvas>
<script type="importmap">{"imports":{"three":"/three/build/three.module.js","three/addons/":"/three/examples/jsm/"}}</script>
<script type="module">
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
const renderer = new THREE.WebGLRenderer({ canvas: document.getElementById('c'), antialias: true, preserveDrawingBuffer: true });
const scene = new THREE.Scene(); scene.background = new THREE.Color(0x20242c);
scene.add(new THREE.HemisphereLight(0xffffff, 0x444466, 2.2)); const dl = new THREE.DirectionalLight(0xffffff, 2.0); dl.position.set(2, 4, 3); scene.add(dl);
const camera = new THREE.PerspectiveCamera(30, 1, 0.05, 100);
const loader = new GLTFLoader(); loader.setMeshoptDecoder(MeshoptDecoder);
const gltf = await loader.loadAsync('/model.glb');
scene.add(gltf.scene);
const bones = []; const B = {};
gltf.scene.traverse((o) => { if (o.isBone) { bones.push(o); B[o.name] = o; } });
const hue = (i) => new THREE.Color().setHSL((i * 0.61803398875) % 1, 0.85, 0.55);
window.setup = (colorSpec) => {
  const re = (colorSpec === 'all' || colorSpec === 'seg') ? null : new RegExp(colorSpec);
  gltf.scene.traverse((o) => {
    if (!o.isSkinnedMesh) return;
    o.frustumCulled = false;
    const g = o.geometry, si = g.attributes.skinIndex, sw = g.attributes.skinWeight, n = si.count, col = new Float32Array(n * 3), c = new THREE.Color(), t = new THREE.Color();
    for (let i = 0; i < n; i++) {
      c.setRGB(0, 0, 0); let m = 0;
      for (let k = 0; k < 4; k++) { const w = sw.getComponent(i, k); if (w <= 0) continue; const j = si.getComponent(i, k), nm = o.skeleton.bones[j].name;
        if (!re) { t.copy(hue(j)); c.r += t.r * w; c.g += t.g * w; c.b += t.b * w; } else if (re.test(nm)) { t.copy(hue(j)); c.r += t.r * w; c.g += t.g * w; c.b += t.b * w; m += w; } }
      if (re) { c.r += 0.22 * (1 - m); c.g += 0.22 * (1 - m); c.b += 0.25 * (1 - m); }
      col[i * 3] = c.r; col[i * 3 + 1] = c.g; col[i * 3 + 2] = c.b;
    }
    if (colorSpec === 'seg' && g.attributes._seg) { const sg = g.attributes._seg; for (let i = 0; i < n; i++) { const v = sg.getX(i); if (v > 0.75) { col[i*3]=0.2; col[i*3+1]=0.75; col[i*3+2]=1.0; } else if (v > 0.25) { col[i*3]=1.0; col[i*3+1]=0.1; col[i*3+2]=0.1; } else { col[i*3]=0.45; col[i*3+1]=0.45; col[i*3+2]=0.45; } } }
    g.setAttribute('color', new THREE.BufferAttribute(col, 3));
    o.material = new THREE.MeshLambertMaterial({ vertexColors: true, side: THREE.DoubleSide });
  });
};
let lines = null;
window.applyPose = (pose) => { for (const k in pose) { const b = B[k]; if (!b) throw new Error('no bone ' + k); const e = pose[k]; b.quaternion.multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(e[0] * Math.PI / 180, e[1] * Math.PI / 180, e[2] * Math.PI / 180))); } scene.updateMatrixWorld(true); };
window.showBones = () => {
  const pts = []; const a = new THREE.Vector3(), b = new THREE.Vector3();
  for (const bn of bones) if (bn.parent && bn.parent.isBone) { bn.parent.getWorldPosition(a); bn.getWorldPosition(b); pts.push(a.x, a.y, a.z, b.x, b.y, b.z); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pts, 3));
  lines = new THREE.LineSegments(g, new THREE.LineBasicMaterial({ color: 0xffffff, depthTest: false })); lines.renderOrder = 10; scene.add(lines);
  const pg = new THREE.BufferGeometry(); const pp = []; for (const bn of bones) { bn.getWorldPosition(a); pp.push(a.x, a.y, a.z); }
  pg.setAttribute('position', new THREE.Float32BufferAttribute(pp, 3));
  const p = new THREE.Points(pg, new THREE.PointsMaterial({ color: 0xffee66, size: 5, sizeAttenuation: false, depthTest: false })); p.renderOrder = 11; scene.add(p);
};
window.shoot = (w, h, view, target, dist) => {
  renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix();
  const dirs = { front: [0, 0.1, 1], back: [0, 0.1, -1], left: [1, 0.1, 0], right: [-1, 0.1, 0], '3q': [0.7, 0.35, 0.8], '3qb': [-0.7, 0.35, -0.8], top: [0, 1, 0.01] };
  const d = new THREE.Vector3(...(dirs[view] || view.split('_').map(Number))).normalize();
  camera.position.set(target[0] + d.x * dist, target[1] + d.y * dist, target[2] + d.z * dist); camera.lookAt(...target);
  renderer.render(scene, camera);
};
window.ready = true;
</script></body></html>`;
const mime = { '.js': 'text/javascript', '.html': 'text/html', '.glb': 'model/gltf-binary', '.wasm': 'application/wasm' };
const server = http.createServer((rq, rs) => {
  const u = rq.url.split('?')[0];
  if (u === '/') { rs.writeHead(200, { 'content-type': 'text/html' }); rs.end(page_html); return; }
  const f = u === '/model.glb' ? glb : u.startsWith('/three/') ? path.join(THREE_DIR, u.slice(7)) : null;
  if (!f || !fs.existsSync(f)) { rs.writeHead(404); rs.end(); return; }
  rs.writeHead(200, { 'content-type': mime[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(rs);
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const port = server.address().port;
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: W, height: H } });
page.on('pageerror', (e) => console.log('pageerror', String(e).slice(0, 400)));
page.on('console', (m) => { if (m.type() === 'error') console.log('console', m.text().slice(0, 300)); });
await page.goto(`http://127.0.0.1:${port}/`);
await page.waitForFunction('window.ready', null, { timeout: 120000 });
await page.evaluate(([c, p, b]) => { window.setup(c); window.applyPose(JSON.parse(p)); if (b) window.showBones(); }, [color, pose, bonesOn]);
const sharp = (await import('/home/user/-/bosses/tools/node_modules/sharp/lib/index.js')).default;
const tiles = [];
for (const v of views) {
  await page.evaluate(([w, h, v, t, d]) => window.shoot(w, h, v, t, d), [W, H, v, target, dist]);
  tiles.push(await (await page.$('#c')).screenshot());
}
await sharp({ create: { width: W * tiles.length, height: H, channels: 3, background: '#000' } }).composite(tiles.map((b, i) => ({ input: b, left: i * W, top: 0 }))).png().toFile(out);
console.log('wrote', out);
await browser.close(); server.close();
