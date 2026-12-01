// Page-side controller for the headless tools (render_glb.mjs, inspect_fbx.mjs).
// Node drives it through `window.harness.<method>(args)` via Playwright.

import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { FBXLoader } from 'three/addons/loaders/FBXLoader.js';
import { createRenderer, createStudio } from './studio.js';
import { ContactShadow } from './contact_shadow.js';
import {
  resolveView, findLods, showLod, collectMorphTargets, setMorph, posedWorldPositions, boxOfPoints,
  frameCamera, guessFrontAxis, describeModel, boxToJson, countGeometry, collectMaterials, FRONT_AXIS_YAW,
} from './scene_utils.js';

const S = {
  opts: null,
  canvas: null,
  renderer: null,
  scene: null,
  studio: null,
  persp: null,
  ortho: null,
  root: null,
  clips: [],
  mixer: null,
  action: null,
  morphs: new Map(),
  morphDefaults: new Map(),
  lods: { levels: [], nodes: new Map() },
  skeletonHelper: null,
  shadow: null,
  framePoints: [],
  restBox: new THREE.Box3(),
  cells: [],
  clay: null,
  wire: null,
  messages: [],
};

/** Sheet-like mid-gray backdrop (lighter centre, darker corners). */
function paintBackground(ctx, w, h, background) {
  if (!background || background === 'transparent') return;
  if (background === 'gradient' || background === 'studio') {
    const g = ctx.createRadialGradient(w * 0.5, h * 0.46, 0, w * 0.5, h * 0.5, Math.hypot(w, h) * 0.62);
    g.addColorStop(0, '#80858f');
    g.addColorStop(0.55, '#6c7079');
    g.addColorStop(1, '#565a62');
    ctx.fillStyle = g;
  } else {
    ctx.fillStyle = background;
  }
  ctx.fillRect(0, 0, w, h);
}

function canvasToBase64(canvas) {
  return canvas.toDataURL('image/png').split(',')[1];
}

const H = {
  /** Create renderer, scene and cameras. */
  async init(opts) {
    S.opts = opts;
    const ss = opts.supersample || 1;
    const canvas = document.createElement('canvas');
    canvas.width = opts.width * ss;
    canvas.height = opts.height * ss;
    document.body.appendChild(canvas);
    S.canvas = canvas;
    S.renderer = createRenderer(canvas, { antialias: opts.antialias !== false, preserveDrawingBuffer: true, tone: opts.tone, exposure: opts.exposure });
    S.renderer.setPixelRatio(1);
    S.renderer.setSize(canvas.width, canvas.height, false);
    S.scene = new THREE.Scene();
    S.studio = createStudio(S.renderer, S.scene, opts.studio || {});
    S.persp = new THREE.PerspectiveCamera(opts.fov || 30, opts.width / opts.height, 0.01, 100);
    S.ortho = new THREE.OrthographicCamera(-1, 1, 1, -1, 0.01, 100);
    S.clay = new THREE.MeshStandardMaterial({ color: 0xb9bcc4, roughness: 0.85, metalness: 0, polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1, side: THREE.DoubleSide });
    S.wire = new THREE.MeshBasicMaterial({ color: 0x15171c, wireframe: true, toneMapped: false });
    const gl = S.renderer.getContext();
    const dbg = gl.getExtension('WEBGL_debug_renderer_info');
    return {
      three: THREE.REVISION,
      webgl: gl.getParameter(gl.VERSION),
      gpu: dbg ? gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : null,
      maxTextureSize: gl.getParameter(gl.MAX_TEXTURE_SIZE),
    };
  },

  /** Load a GLB/glTF or FBX and add it to the scene. Returns what three.js loaded. */
  async load({ url, kind }) {
    const t0 = performance.now();
    const failed = [];
    const manager = new THREE.LoadingManager();
    const settled = new Promise((resolve) => { manager.onLoad = resolve; });
    manager.onError = (u) => failed.push(u);
    let root;
    let clips;
    if (kind === 'fbx') {
      root = await new FBXLoader(manager).loadAsync(url);
      clips = root.animations || [];
    } else {
      const gltf = await new GLTFLoader(manager).loadAsync(url);
      root = gltf.scene;
      clips = gltf.animations || [];
    }
    // FBX textures are fetched after the loader resolves: wait until the manager is idle.
    await Promise.race([settled, new Promise((r) => setTimeout(r, 15000))]);
    S.root = root;
    S.clips = clips;
    S.scene.add(root);
    root.traverse((o) => {
      if (o.isSkinnedMesh) o.frustumCulled = false;
      if (o.isLight || o.isCamera) o.visible = false; // lights/cameras stored in the file must not change the studio
    });
    root.updateMatrixWorld(true);
    S.mixer = new THREE.AnimationMixer(root);
    S.morphs = collectMorphTargets(root);
    S.morphDefaults = new Map();
    root.traverse((o) => { if (o.isMesh && o.morphTargetInfluences) S.morphDefaults.set(o, o.morphTargetInfluences.slice()); });
    S.lods = findLods(root);
    if (S.lods.levels.length) showLod(S.lods, S.lods.levels[0]);
    S.skeletonHelper = new THREE.SkeletonHelper(root);
    S.skeletonHelper.visible = false;
    S.scene.add(S.skeletonHelper);

    // make sure every texture is decoded + uploaded and every program is compiled
    for (const m of collectMaterials(root)) {
      for (const v of Object.values(m)) if (v && v.isTexture) S.renderer.initTexture(v);
    }
    const pts = posedWorldPositions(root);
    boxOfPoints(pts, S.restBox);
    S.restPoints = pts;
    frameCamera(S.persp, [pts], resolveView('hero34'), { aspect: S.opts.width / S.opts.height });
    await S.renderer.compileAsync(S.scene, S.persp);

    const info = describeModel(root, clips);
    info.kind = kind;
    info.bbox = boxToJson(S.restBox);
    info.frontAxisHint = guessFrontAxis(root, S.restBox);
    info.morphDefaults = Object.fromEntries([...S.morphs].map(([name, list]) => [name, list[0].mesh.morphTargetInfluences[list[0].index]]));
    info.failedResources = failed;
    info.loadMs = Math.round(performance.now() - t0);
    if (kind === 'fbx') {
      info.unitScaleFactor = root.userData?.unitScaleFactor ?? null;
      info.rootScale = root.scale.toArray();
      info.rootRotationDeg = [root.rotation.x, root.rotation.y, root.rotation.z].map((r) => Math.round(THREE.MathUtils.radToDeg(r) * 100) / 100);
    }
    return info;
  },

  /**
   * Put the model into a pose.
   * @param {{animation?: string|null, time?: number, fraction?: number, morphs?: object, lod?: number|null}} pose
   */
  setPose(pose) {
    const out = { animation: null, time: 0, duration: 0 };
    S.mixer.stopAllAction();
    S.action = null;
    // back to the file's default morph weights before the clip / overrides are applied
    for (const [mesh, values] of S.morphDefaults) for (let i = 0; i < values.length; i++) mesh.morphTargetInfluences[i] = values[i];
    if (pose.animation) {
      const clip = S.clips.find((c) => c.name === pose.animation);
      if (!clip) throw new Error(`animation "${pose.animation}" not found; available: ${S.clips.map((c) => c.name).join(', ') || '(none)'}`);
      const action = S.mixer.clipAction(clip);
      action.reset();
      action.setLoop(THREE.LoopOnce, 1);
      action.clampWhenFinished = true;
      action.play();
      const t = pose.time !== undefined && pose.time !== null ? pose.time : (pose.fraction || 0) * clip.duration;
      S.mixer.setTime(Math.min(Math.max(t, 0), clip.duration));
      S.action = action;
      out.animation = clip.name;
      out.time = t;
      out.duration = clip.duration;
    }
    // explicit morph overrides win over whatever the clip animates
    for (const [name, value] of Object.entries(pose.morphs || {})) {
      if (!setMorph(S.morphs, name, value)) throw new Error(`morph target "${name}" not found; available: ${[...S.morphs.keys()].join(', ') || '(none)'}`);
    }
    if (S.lods.levels.length) {
      const level = pose.lod === 'all' ? null : (pose.lod ?? S.lods.levels[0]);
      if (level !== null && !S.lods.levels.includes(level)) throw new Error(`LOD${level} not found; available: ${S.lods.levels.map((l) => `LOD${l}`).join(', ')}`);
      showLod(S.lods, level);
    } else if (pose.lod !== undefined && pose.lod !== null && pose.lod !== 0 && pose.lod !== 'all') {
      throw new Error('the file has no *_LODn nodes');
    }
    S.root.updateMatrixWorld(true);
    const visible = countGeometry(S.root, { visibleOnly: true });
    out.triangles = visible.triangles;
    out.meshes = visible.meshes;
    return out;
  },

  /** Remember the current pose for framing (union of all remembered poses is framed). */
  addFramePoints() {
    const pts = posedWorldPositions(S.root);
    S.framePoints.push(pts);
    return boxToJson(boxOfPoints(pts));
  },

  clearFramePoints() { S.framePoints = []; },

  /**
   * Render the current pose from one view and return a PNG (base64).
   * @param {object} o view, frontAxis, ortho, wireframe, skeleton, ground, light, margin,
   *                   background, label, row, keepCell, cellSize
   */
  render(o) {
    const { renderer, scene } = S;
    const view = resolveView(o.view, o.frontAxis || '+z');
    if (!view) throw new Error(`unknown view "${o.view}"`);
    const camera = o.ortho ? S.ortho : S.persp;
    const aspect = S.opts.width / S.opts.height;
    const sets = S.framePoints.length ? S.framePoints : [posedWorldPositions(S.root)];
    const { target } = frameCamera(camera, sets, view, { aspect, margin: o.margin ?? 0.06 });
    const size = S.restBox.getSize(new THREE.Vector3());
    const radius = Math.max(size.length() / 2, 1e-3);
    if (o.light === 'world') S.studio.aim(null, S.restBox.getCenter(new THREE.Vector3()), radius, FRONT_AXIS_YAW[o.frontAxis || '+z'] || 0);
    else S.studio.aim(camera, target, radius);

    if (o.ground) {
      if (!S.shadow) S.shadow = new ContactShadow(renderer, scene);
      S.shadow.setCasters(S.root);
      const c = S.restBox.getCenter(new THREE.Vector3());
      const groundY = Math.min(S.restBox.min.y, 0);
      S.shadow.fit(new THREE.Vector3(c.x, groundY, c.z), Math.max(size.x, size.z) * 2.4, Math.max(size.y * 0.5, 1e-3));
      S.shadow.visible = true;
      S.shadow.update();
    } else if (S.shadow) S.shadow.visible = false;

    S.skeletonHelper.visible = !!o.skeleton;
    const t0 = performance.now();
    renderer.setRenderTarget(null);
    renderer.info.reset();
    renderer.info.autoReset = false;
    renderer.autoClear = true;
    if (o.wireframe) {
      const helperVisible = S.skeletonHelper.visible;
      const shadowVisible = S.shadow ? S.shadow.visible : false;
      S.skeletonHelper.visible = false;
      if (S.shadow) S.shadow.visible = false;
      scene.overrideMaterial = S.clay;
      renderer.render(scene, camera);
      renderer.autoClear = false;
      scene.overrideMaterial = S.wire;
      renderer.render(scene, camera);
      scene.overrideMaterial = null;
      if (helperVisible) {
        // draw the skeleton on top without the override material
        S.root.visible = false;
        S.skeletonHelper.visible = true;
        renderer.render(scene, camera);
        S.root.visible = true;
      }
      if (S.shadow) S.shadow.visible = shadowVisible;
      renderer.autoClear = true;
    } else {
      renderer.render(scene, camera);
    }
    const stats = { calls: renderer.info.render.calls, triangles: renderer.info.render.triangles };
    renderer.info.autoReset = true;

    // composite onto the requested background at the final resolution
    const w = S.opts.width, h = S.opts.height;
    const out = document.createElement('canvas');
    out.width = w; out.height = h;
    const ctx = out.getContext('2d');
    paintBackground(ctx, w, h, o.background);
    ctx.imageSmoothingEnabled = true;
    ctx.imageSmoothingQuality = 'high';
    ctx.drawImage(S.canvas, 0, 0, w, h);
    // software GL renders lazily: reading a pixel back makes the timing include the real work
    ctx.getImageData(0, 0, 1, 1);
    const ms = performance.now() - t0;
    let png = null;
    if (o.returnPng !== false) png = canvasToBase64(out);
    if (o.keepCell) {
      const cs = o.cellSize || Math.min(Math.max(w, h), 512);
      const cellW = aspect >= 1 ? cs : Math.round(cs * aspect);
      const cellH = aspect >= 1 ? Math.round(cs / aspect) : cs;
      const cell = document.createElement('canvas');
      cell.width = cellW; cell.height = cellH;
      const cctx = cell.getContext('2d');
      cctx.imageSmoothingQuality = 'high';
      cctx.drawImage(out, 0, 0, cellW, cellH);
      S.cells.push({ canvas: cell, label: o.label || o.view, row: o.row || '' });
    }
    return { png, ms: Math.round(ms * 10) / 10, drawCalls: stats.calls, renderedTriangles: stats.triangles };
  },

  /** Compose the remembered cells into a labelled contact sheet and return it as PNG (base64). */
  sheet({ cols, title, subtitle, background } = {}) {
    const cells = S.cells;
    if (!cells.length) throw new Error('no cells captured');
    // rows: consecutive cells with the same row key share a row (wrapping at `cols`)
    const rows = [];
    let current = null;
    for (const c of cells) {
      if (!current || current.key !== c.row || (cols && current.cells.length >= cols)) {
        current = { key: c.row, cells: [] };
        rows.push(current);
      }
      current.cells.push(c);
    }
    const cw = cells[0].canvas.width, ch = cells[0].canvas.height;
    const gap = 6;
    const ncols = Math.max(...rows.map((r) => r.cells.length));
    const header = title ? (subtitle ? 58 : 40) : 0;
    const W = ncols * cw + (ncols + 1) * gap;
    const Hh = header + rows.length * ch + (rows.length + 1) * gap;
    const sheet = document.createElement('canvas');
    sheet.width = W; sheet.height = Hh;
    const ctx = sheet.getContext('2d');
    ctx.fillStyle = background === 'transparent' ? '#2a2c31' : '#2a2c31';
    ctx.fillRect(0, 0, W, Hh);
    ctx.textBaseline = 'middle';
    if (title) {
      ctx.fillStyle = '#f2f3f5';
      ctx.font = '600 18px "DejaVu Sans", "Noto Sans", Arial, sans-serif';
      ctx.fillText(title, gap + 4, subtitle ? 19 : 21, W - 2 * gap - 8);
      if (subtitle) {
        ctx.fillStyle = '#b4b8c0';
        ctx.font = '13px "DejaVu Sans", "Noto Sans", Arial, sans-serif';
        ctx.fillText(subtitle, gap + 4, 42, W - 2 * gap - 8);
      }
    }
    const fontPx = Math.max(12, Math.round(cw / 26));
    rows.forEach((row, r) => {
      row.cells.forEach((c, i) => {
        const x = gap + i * (cw + gap);
        const y = header + gap + r * (ch + gap);
        if (background === 'transparent') {
          // checkerboard so transparency stays readable in the sheet
          const q = 16;
          for (let yy = 0; yy < ch; yy += q) for (let xx = 0; xx < cw; xx += q) {
            ctx.fillStyle = ((xx / q + yy / q) & 1) ? '#5a5d64' : '#6a6d75';
            ctx.fillRect(x + xx, y + yy, Math.min(q, cw - xx), Math.min(q, ch - yy));
          }
        }
        ctx.drawImage(c.canvas, x, y);
        ctx.font = `600 ${fontPx}px "DejaVu Sans", "Noto Sans", Arial, sans-serif`;
        const tw = Math.min(ctx.measureText(c.label).width, cw - 16);
        ctx.fillStyle = 'rgba(20,22,26,0.72)';
        ctx.fillRect(x, y, tw + 14, fontPx + 10);
        ctx.fillStyle = '#ffffff';
        ctx.fillText(c.label, x + 7, y + (fontPx + 10) / 2 + 1, cw - 16);
      });
    });
    return { png: canvasToBase64(sheet), width: W, height: Hh, cells: cells.length, rows: rows.length, cols: ncols };
  },

  clearCells() { S.cells = []; },

  /** Names available in the loaded file (for CLI validation). */
  names() {
    return {
      animations: S.clips.map((c) => ({ name: c.name, duration: c.duration })),
      morphTargets: [...S.morphs.keys()],
      lods: S.lods.levels,
    };
  },
};

window.harness = H;
window.__harnessReady = true;
