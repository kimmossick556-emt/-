// 코드로 그리는 16px 픽셀아트 스프라이트(외부 이미지 없음): 지형 타일, 나무, 집, 마을 소품, 주민, 아이콘
import { PixelBuf } from './pixel.js';
import { hash01 } from '../sim/rng.js';

export const TS = 16;

export const PAL = {
  grass: ['#4f8f36', '#62a83f', '#78bd4f', '#97d266'],
  forestFloor: ['#456f2e', '#527f35', '#5f8f3c'],
  road: ['#8d6640', '#b38653', '#c99d68', '#7a5838'],
  plaza: ['#7d776d', '#a59d8e', '#bfb6a4', '#d2cab8'],
  water: ['#2a5592', '#356bb0', '#4a86cc', '#9fd3f5'],
  sand: ['#d9c48c', '#b8a26a'],
  soil: ['#5e3f26', '#78512f', '#91663c'],
  rock: ['#4d4b55', '#68666f', '#86848f', '#aba9b3', '#eef2f6'],
  leaf: ['#2c6430', '#3c8239', '#55a344', '#7cc35a'],
  leafLine: '#17351b',
  pine: ['#1f4f33', '#2c6a43', '#438a57'],
  trunk: ['#7a4e2c', '#553419'],
  wood: ['#8a5a32', '#b07a45', '#4a3020'],
  wall: ['#eadbb8', '#cbb48c'],
  timber: '#6e4a2c',
  stone: ['#77737a', '#9e9aa1', '#c4c0c6'],
  roofs: [
    ['#b5463a', '#cf6050', '#86302a'],
    ['#3f63a3', '#5a80c4', '#2c477a'],
    ['#8f5d33', '#ad7845', '#664023'],
    ['#4f7f3c', '#69994f', '#38602a'],
  ],
  glassDay: ['#8fc3e8', '#d8f0ff'],
  glassNight: ['#ffcf5a', '#fff2b8'],
  outline: '#1f1a24',
  houseLine: '#2b1d14',
};

const pick = (arr, n) => arr[Math.min(arr.length - 1, Math.floor(n * arr.length))];

// ───────────── 지형 타일(16×16, 외곽선 없음) ─────────────

function grassTile(k, base = PAL.grass) {
  const b = new PixelBuf(TS, TS).rect(0, 0, TS, TS, base[1]);
  for (let y = 0; y < TS; y++)
    for (let x = 0; x < TS; x++) {
      const n = hash01('g', k, x, y);
      if (n < 0.1) b.set(x, y, base[0]);
      else if (n > 0.93) b.set(x, y, base[2]);
    }
  for (let t = 0; t < 3; t++) {
    const tx = 1 + Math.floor(hash01('gt', k, t) * 13);
    const ty = 2 + Math.floor(hash01('gy', k, t) * 12);
    b.set(tx, ty, base[2]).set(tx + 2, ty, base[2]).set(tx + 1, ty + 1, base[0]).set(tx, ty + 1, base[0]);
    if (base[3]) b.set(tx + 1, ty - 1, base[3]);
  }
  return b.toCanvas();
}

function waterTile(k, deep) {
  const W = PAL.water;
  const b = new PixelBuf(TS, TS).rect(0, 0, TS, TS, deep ? W[0] : W[1]);
  for (let y = 0; y < TS; y++)
    for (let x = 0; x < TS; x++) if (hash01('w', k, x, y) < 0.08) b.set(x, y, deep ? W[1] : W[2]);
  for (let t = 0; t < 2; t++) {
    const tx = Math.floor(hash01('wx', k, t) * 12);
    const ty = 2 + Math.floor(hash01('wy', k, t) * 12);
    b.rect(tx, ty, 4, 1, deep ? W[1] : W[2]);
  }
  return b.toCanvas();
}

function roadTile(k) {
  const R = PAL.road;
  const b = new PixelBuf(TS, TS).rect(0, 0, TS, TS, R[1]);
  for (let y = 0; y < TS; y++)
    for (let x = 0; x < TS; x++) {
      const n = hash01('r', k, x, y);
      if (n < 0.1) b.set(x, y, R[0]);
      else if (n > 0.9) b.set(x, y, R[2]);
    }
  for (let t = 0; t < 2; t++) {
    const px = 2 + Math.floor(hash01('rp', k, t) * 11);
    const py = 2 + Math.floor(hash01('rq', k, t) * 11);
    b.rect(px, py, 2, 1, PAL.stone[1]).set(px, py + 1, R[3]);
  }
  return b.toCanvas();
}

function plazaTile(k) {
  const P = PAL.plaza;
  const b = new PixelBuf(TS, TS).rect(0, 0, TS, TS, P[0]);
  for (let row = 0; row < 4; row++) {
    const off = row % 2 ? 2 : 0;
    for (let col = -1; col < 4; col++) {
      const x = col * 4 + off;
      const c = pick([P[1], P[2], P[1], P[3]], hash01('pz', k, row, col));
      b.rect(x + 1, row * 4 + 1, 3, 3, c);
      b.set(x + 1, row * 4 + 1, P[3]);
    }
  }
  return b.toCanvas();
}

function soilTile() {
  const S = PAL.soil;
  const b = new PixelBuf(TS, TS).rect(0, 0, TS, TS, S[1]);
  for (const y of [4, 9, 14]) {
    b.rect(0, y, TS, 1, S[0]);
    b.rect(0, y - 1, TS, 1, S[2]);
  }
  for (let y = 0; y < TS; y++) for (let x = 0; x < TS; x++) if (hash01('s', x, y) < 0.06) b.set(x, y, S[0]);
  return b.toCanvas();
}

function rockTile(k) {
  const M = PAL.rock;
  const b = new PixelBuf(TS, TS).rect(0, 0, TS, TS, M[1]);
  for (let y = 0; y < TS; y++)
    for (let x = 0; x < TS; x++) {
      const n = hash01('m', k, x, y);
      if (n < 0.12) b.set(x, y, M[0]);
      else if (n > 0.88) b.set(x, y, M[2]);
    }
  const cx = 3 + Math.floor(hash01('mc', k) * 9);
  for (let i = 0; i < 5; i++) b.set(cx + (i % 2), 4 + i * 2, M[0]);
  return b.toCanvas();
}

function bridgeTile(horizontal) {
  const W = PAL.wood;
  const b = new PixelBuf(TS, TS);
  for (let i = 0; i < TS; i++) {
    const board = Math.floor(i / 4);
    const c = board % 2 ? W[0] : W[1];
    if (horizontal) b.rect(i, 0, 1, TS, i % 4 === 3 ? W[2] : c);
    else b.rect(0, i, TS, 1, i % 4 === 3 ? W[2] : c);
  }
  if (horizontal) b.rect(0, 0, TS, 2, W[2]).rect(0, 14, TS, 2, W[2]).rect(0, 1, TS, 1, W[0]).rect(0, 14, TS, 1, W[0]);
  else b.rect(0, 0, 2, TS, W[2]).rect(14, 0, 2, TS, W[2]).rect(1, 0, 1, TS, W[0]).rect(14, 0, 1, TS, W[0]);
  return b.toCanvas();
}

export function makeTiles() {
  const range = (n, f) => Array.from({ length: n }, (_, k) => f(k));
  return {
    grass: range(8, (k) => grassTile(k)),
    forestFloor: range(4, (k) => grassTile(k + 50, PAL.forestFloor)),
    water: range(4, (k) => waterTile(k, false)),
    deep: range(4, (k) => waterTile(k + 10, true)),
    road: range(4, (k) => roadTile(k)),
    plaza: range(3, (k) => plazaTile(k)),
    soil: soilTile(),
    rock: range(4, (k) => rockTile(k)),
    bridgeH: bridgeTile(true),
    bridgeV: bridgeTile(false),
  };
}

// ───────────── 물체(외곽선 있음, 바닥 기준으로 세워 그린다) ─────────────

function oak(k, young) {
  const W = young ? 14 : 18;
  const H = young ? 17 : 22;
  const b = new PixelBuf(W, H);
  const cx = W / 2 - 0.5;
  const tw = young ? 2 : 4;
  const th = young ? 5 : 8;
  const tx = Math.round(cx - tw / 2 + 0.5);
  b.rect(tx, H - th - 1, tw, th, PAL.trunk[0]).rect(tx + tw - 1, H - th - 1, 1, th, PAL.trunk[1]);
  const r = young ? 4.6 : 6.6;
  const cy = young ? 5.5 : 7.5;
  const L = PAL.leaf;
  b.disc(cx, cy, r, L[1]).disc(cx - r * 0.55, cy + r * 0.35, r * 0.62, L[1]).disc(cx + r * 0.55, cy + r * 0.35, r * 0.62, L[1]);
  b.shade((x, y, c) => {
    if (c !== L[1]) return null;
    const dx = x - cx;
    const dy = y - cy;
    if (dx * 0.5 + dy > r * 0.45) return L[0];
    if (dx + dy < -r * 0.95) return L[3];
    if (dx + dy < -r * 0.45 && (x + y) % 2 === 0) return L[2];
    if (hash01('oak', k, x, y) < 0.07) return L[2];
    return null;
  });
  return b.outline(PAL.leafLine).toCanvas();
}

function pine(k) {
  const b = new PixelBuf(16, 24);
  b.rect(7, 18, 2, 5, PAL.trunk[0]).set(8, 18, PAL.trunk[1]);
  const P = PAL.pine;
  for (let tier = 0; tier < 3; tier++) {
    const y0 = 1 + tier * 5;
    for (let y = y0; y < y0 + 8; y++) {
      const half = Math.round(1 + (y - y0) * 0.65 + tier * 0.9);
      for (let x = 8 - half; x < 8 + half; x++) b.set(x, y, x >= 8 ? P[0] : P[1]);
      b.set(8 - half, y, P[2]);
    }
  }
  b.shade((x, y, c) => (c === P[1] && hash01('pine', k, x, y) < 0.12 ? P[2] : null));
  return b.outline(PAL.leafLine).toCanvas();
}

function stump() {
  const b = new PixelBuf(10, 7);
  b.rect(1, 2, 8, 4, PAL.trunk[0]).rect(1, 1, 8, 2, '#c2925a').set(4, 2, PAL.trunk[0]).set(5, 2, PAL.trunk[0]);
  b.rect(7, 2, 1, 4, PAL.trunk[1]);
  return b.outline(PAL.leafLine).toCanvas();
}

function house(roof, lit) {
  const b = new PixelBuf(26, 30);
  const S = PAL.stone;
  b.rect(18, 1, 3, 7, S[1]).rect(18, 1, 3, 1, S[2]).set(19, 4, S[0]);
  for (let y = 3; y <= 14; y++) {
    const t = (y - 3) / 11;
    const x0 = Math.round(6 - t * 5);
    const x1 = Math.round(19 + t * 5);
    for (let x = x0; x <= x1; x++) {
      const line = (y - 3) % 3 === 2;
      let c = x < 13 ? roof[1] : roof[0];
      if (line) c = (x + y) % 3 === 0 ? roof[0] : roof[2];
      b.set(x, y, c);
    }
  }
  b.rect(6, 3, 14, 1, roof[1]);
  const [wall, wallShade] = PAL.wall;
  b.rect(3, 15, 20, 11, wall).rect(19, 16, 3, 10, wallShade);
  b.rect(3, 15, 20, 1, PAL.timber).rect(4, 16, 18, 1, wallShade);
  b.rect(3, 15, 1, 11, PAL.timber).rect(22, 15, 1, 11, PAL.timber);
  b.rect(3, 26, 20, 2, S[0]);
  for (let x = 4; x < 22; x += 3) b.set(x, 26, S[1]);
  const glass = lit ? PAL.glassNight : PAL.glassDay;
  for (const wx of [4, 17]) {
    b.rect(wx, 19, 5, 4, glass[0]).set(wx, 19, glass[1]).rect(wx + 2, 19, 1, 4, PAL.timber);
    b.rect(wx - 1, 18, 7, 1, PAL.timber).rect(wx, 23, 5, 1, PAL.timber);
    b.set(wx, 24, '#e46a8a').set(wx + 2, 24, '#f2d35a').set(wx + 4, 24, '#e46a8a');
  }
  b.rect(10, 18, 6, 1, PAL.timber).rect(11, 19, 4, 7, '#6a4428').rect(13, 19, 1, 7, '#55361f').set(14, 22, '#f0cf6a');
  return b.outline(PAL.houseLine).toCanvas();
}
// 집 스프라이트 안 창문 중심(밤 불빛 위치), 스프라이트를 칸에 놓는 오프셋
export const HOUSE_SPRITE = { w: 26, h: 30, dx: -5, dy: -12, windows: [ [6.5, 21], [19.5, 21] ] };

function well() {
  const b = new PixelBuf(16, 19);
  const S = PAL.stone;
  b.rect(2, 4, 2, 9, PAL.wood[0]).rect(12, 4, 2, 9, PAL.wood[0]);
  for (let y = 0; y < 5; y++) b.rect(7 - y * 1.4, y, 2 + y * 2.8, 1, y % 2 ? '#b5463a' : '#cf6050');
  b.rect(4, 6, 8, 1, PAL.wood[2]).set(8, 7, '#9e9aa1').set(8, 8, '#9e9aa1');
  b.rect(1, 11, 14, 6, S[1]).rect(1, 11, 14, 1, S[2]).rect(3, 12, 10, 2, '#24456a');
  for (let x = 2; x < 15; x += 4) b.set(x, 14, S[0]).set(x + 2, 16, S[0]);
  return b.outline(PAL.outline).toCanvas();
}

function lamp() {
  const b = new PixelBuf(8, 22);
  b.rect(3, 8, 2, 12, '#3a3a44').rect(2, 20, 4, 1, '#3a3a44');
  b.rect(1, 2, 6, 1, '#2a2a32').rect(2, 3, 4, 5, '#2a2a32').rect(3, 4, 2, 3, '#f5e3a0');
  return b.outline(PAL.outline).toCanvas();
}
export const LAMP_LIGHT = { x: 4, y: 5, dx: 4, dy: -6 };

function barrel() {
  const b = new PixelBuf(10, 12);
  b.rect(1, 2, 8, 9, PAL.wood[0]).rect(2, 1, 6, 1, PAL.wood[1]).rect(1, 3, 8, 1, '#4a3a2a').rect(1, 8, 8, 1, '#4a3a2a');
  b.rect(7, 2, 1, 9, PAL.wood[2]);
  return b.outline(PAL.outline).toCanvas();
}

function hay() {
  const b = new PixelBuf(13, 10);
  b.rect(1, 2, 11, 7, '#e2c25a').rect(8, 3, 4, 6, '#c4a040').rect(1, 1, 11, 1, '#f0d878');
  for (let x = 2; x < 11; x += 3) b.set(x, 4, '#b8963a').set(x + 1, 6, '#b8963a');
  return b.outline('#5a3d18').toCanvas();
}

function flowers(k) {
  const b = new PixelBuf(TS, TS);
  const colors = ['#f27a9a', '#f6d65a', '#ffffff', '#b28af0', '#ff9a4a'];
  for (let i = 0; i < 6; i++) {
    const x = 2 + Math.floor(hash01('fx', k, i) * 12);
    const y = 3 + Math.floor(hash01('fy', k, i) * 10);
    const c = pick(colors, hash01('fc', k, i));
    b.set(x, y + 1, '#3c8239').set(x, y, c).set(x - 1, y, c).set(x + 1, y, c).set(x, y - 1, c).set(x, y, '#ffe08a');
  }
  return b.toCanvas();
}

function peak(k) {
  const b = new PixelBuf(16, 21);
  const M = PAL.rock;
  for (let y = 1; y <= 18; y++) {
    const half = (y - 1) * 0.47 + 0.5;
    for (let x = Math.round(8 - half); x < Math.round(8 + half); x++) {
      let c = x < 8 ? M[2] : M[1];
      if (y < 6 + (hash01('pk', k, x) < 0.5 ? 0 : 1)) c = x < 8 ? M[4] : M[3];
      b.set(x, y, c);
    }
  }
  b.shade((x, y, c) => (c === M[1] && hash01('pkd', k, x, y) < 0.1 ? M[0] : null));
  return b.outline('#2e2d35').toCanvas();
}

function boulder(k) {
  const b = new PixelBuf(12, 10);
  b.disc(6, 5.5, 4, PAL.rock[2]).shade((x, y) => (x + y > 11 ? PAL.rock[1] : x + y < 7 ? PAL.rock[3] : null));
  if (hash01('bd', k) < 0.5) b.set(4, 4, PAL.rock[4]);
  return b.outline('#2e2d35').toCanvas();
}

function crop(stage) {
  const b = new PixelBuf(TS, TS);
  for (const y of [4, 9, 14])
    for (const x of [2, 6, 10, 14]) {
      if (stage === 0) b.set(x, y - 1, '#7ccf4a');
      else if (stage === 1) b.set(x, y - 1, '#4f9a33').set(x - 1, y - 2, '#7ccf4a').set(x + 1, y - 2, '#7ccf4a');
      else if (stage === 2)
        b.rect(x, y - 3, 1, 3, '#4f9a33').set(x - 1, y - 2, '#7ccf4a').set(x + 1, y - 3, '#7ccf4a').set(x, y - 4, '#8fdc5a');
      else b.rect(x, y - 3, 1, 3, '#7f9a33').rect(x - 1, y - 5, 2, 2, '#e8c95a').set(x, y - 5, '#c79a35').set(x + 1, y - 4, '#f3dc7c');
    }
  return b.toCanvas();
}

function fromRows(rows, colors, line = PAL.outline) {
  const b = new PixelBuf(rows[0].length + 2, rows.length + 2);
  rows.forEach((r, y) => [...r].forEach((ch, x) => ch !== '.' && b.set(x + 1, y + 1, colors[ch])));
  return b.outline(line).toCanvas();
}

function icons() {
  const C = { w: '#ffffff', k: '#1f1a24', r: '#e0453a', h: '#ff9a8a', g: '#4f9a33', y: '#f6d65a', Y: '#fff6c0', s: '#b8bcc6', b: '#8a5a32', f: '#6bb6e8' };
  return {
    sleep: fromRows(['wwww', '..w.', '.w..', 'wwww'], C),
    eat: fromRows(['..g..', '.rrr.', 'rrhrr', 'rrrrr', '.rrr.'], C),
    pray: fromRows(['..y..', '.yyy.', 'yyYyy', '.yyy.', '..y..'], C),
    talk: fromRows(['wwwwwww', 'wkwkwkw', 'wwwwwww', '.ww....'], C),
    build: fromRows(['sssss', 'sssss', '..b..', '..b..', '..b..'], C),
    farmer: fromRows(['ss...', '.sb..', '..b..', '...b.', '....b'], C),
    woodcutter: fromRows(['.ss..', 'sssb.', '.ssb.', '...b.', '...b.'], C),
    fisher: fromRows(['.fff.f', 'ffkfff', '.fff.f'], C),
    builder: fromRows(['sssss', 'sssss', '..b..', '..b..', '..b..'], C),
    wait: fromRows(['w.w.w'], C),
  };
}

export function makeObjects() {
  return {
    oak: [0, 1, 2].map((k) => oak(k, false)),
    young: [0, 1].map((k) => oak(k + 9, true)),
    pine: [0, 1].map((k) => pine(k)),
    stump: stump(),
    houses: PAL.roofs.map((r) => ({ day: house(r, false), night: house(r, true) })),
    well: well(),
    lamp: lamp(),
    barrel: barrel(),
    hay: hay(),
    flowers: [0, 1, 2, 3].map(flowers),
    peak: [0, 1, 2].map(peak),
    boulder: [0, 1].map(boulder),
    crops: [0, 1, 2, 3].map(crop),
    icons: icons(),
  };
}

// ───────────── 주민(16×19, 방향 4개 × 프레임 3개) ─────────────

const SKINS = [
  ['#f4d3b5', '#dcb08e'],
  ['#e9b98f', '#cc9a70'],
  ['#c98c62', '#a8704a'],
  ['#99643f', '#7a4c2e'],
  ['#f7e0cb', '#e0bfa2'],
];
const HAIRS = [
  ['#2b2220', '#1a1414'],
  ['#5a3a24', '#3f2818'],
  ['#8a5a32', '#6a4224'],
  ['#d0a050', '#a87c34'],
  ['#d9d4cc', '#aaa49a'],
  ['#b5523a', '#8a3a28'],
  ['#3a2f4a', '#261e33'],
];
const OUTFITS = {
  farmer: { shirt: ['#ece2c6', '#c9bb98'], pants: '#4f6fa8', hat: ['#e8c45e', '#b8943a'], hatKind: 'straw' },
  woodcutter: { shirt: ['#c0453a', '#8e2f27'], pants: '#5a4530', hat: ['#2f3a4a', '#1f2833'], hatKind: 'band', plaid: true },
  fisher: { shirt: ['#4b7fa6', '#335b7a'], pants: '#44444e', hat: ['#2f5f8a', '#20435f'], hatKind: 'cap' },
  builder: { shirt: ['#d98a3d', '#a9652a'], pants: '#5a4530', hat: ['#f0c040', '#c09020'], hatKind: 'cap' },
};

export function lookFor(v) {
  const h = (k) => hash01('look', v.id, v.name, k);
  const [skin, skinShade] = pick(SKINS, h(1));
  const [hair, hairShade] = pick(HAIRS, h(2));
  const o = OUTFITS[v.job] ?? OUTFITS.farmer;
  return { key: `${v.id}:${v.job}:${v.name}`, skin, skinShade, hair, hairShade, ...o, shoes: '#3a2a20', eye: '#1f1a24' };
}

function character(L, dir, frame) {
  const b = new PixelBuf(16, 19);
  const Y = 2;
  const side = dir === 'side';
  const [shirt, shirtShade] = L.shirt;
  // 다리
  if (!side) {
    const lUp = frame === 1 ? 1 : 0;
    const rUp = frame === 2 ? 1 : 0;
    b.rect(5, Y + 10, 6, 1, L.pants);
    b.rect(5, Y + 11, 2, 3 - lUp, L.pants).rect(5, Y + 14 - lUp, 2, 1, L.shoes);
    b.rect(9, Y + 11, 2, 3 - rUp, L.pants).rect(9, Y + 14 - rUp, 2, 1, L.shoes);
  } else if (frame === 0) {
    b.rect(6, Y + 10, 4, 4, L.pants).rect(6, Y + 14, 5, 1, L.shoes);
  } else {
    const [front, back] = frame === 1 ? [9, 5] : [6, 8];
    b.rect(6, Y + 10, 4, 1, L.pants);
    b.rect(back, Y + 11, 2, 3, L.shoes === '#000' ? L.pants : shirtShade === '' ? L.pants : L.pants).rect(back, Y + 14, 2, 1, L.shoes);
    b.rect(front, Y + 11, 2, 3, L.pants).rect(front, Y + 14, 3, 1, L.shoes);
  }
  // 몸통과 팔
  if (!side) {
    b.rect(4, Y + 7, 8, 3, shirt).rect(11, Y + 7, 1, 3, shirtShade);
    const swing = frame === 0 ? 0 : 1;
    b.rect(3, Y + 7, 1, 3, shirtShade).rect(12, Y + 7, 1, 3, shirtShade);
    b.set(3, Y + 10 - (frame === 1 ? swing : 0), L.skin).set(12, Y + 10 - (frame === 2 ? swing : 0), L.skin);
  } else {
    b.rect(5, Y + 7, 6, 3, shirt).rect(10, Y + 7, 1, 3, shirtShade);
    b.rect(7, Y + 7, 2, 3, shirtShade).set(frame === 1 ? 9 : frame === 2 ? 6 : 8, Y + 10, L.skin);
  }
  if (L.plaid) b.shade((x, y, c) => (c === shirt && y >= Y + 7 && (x + y) % 3 === 0 ? shirtShade : null));
  // 머리
  b.rect(4, Y + 1, 8, 6, L.skin);
  b.rect(5, Y, 6, 1, L.hair).rect(4, Y + 1, 8, 2, L.hair);
  if (dir === 'down') {
    b.rect(4, Y + 3, 1, 2, L.hair).rect(11, Y + 3, 1, 2, L.hair).set(5, Y + 3, L.hair).set(10, Y + 3, L.hair);
    b.set(6, Y + 4, L.eye).set(9, Y + 4, L.eye).set(5, Y + 5, '#f0a090').set(10, Y + 5, '#f0a090');
    b.rect(5, Y + 6, 6, 1, L.skinShade).set(4, Y + 6, null).set(11, Y + 6, null);
  } else if (dir === 'up') {
    b.rect(4, Y + 1, 8, 5, L.hair).rect(5, Y + 6, 6, 1, L.hairShade).set(4, Y + 6, null).set(11, Y + 6, null);
  } else {
    b.rect(4, Y + 3, 3, 3, L.hair).set(7, Y + 3, L.hair).rect(4, Y + 6, 2, 1, L.hairShade);
    b.set(10, Y + 4, L.eye).set(12, Y + 4, L.skin).set(9, Y + 5, '#f0a090');
    b.rect(6, Y + 6, 5, 1, L.skinShade).set(11, Y + 6, null);
  }
  // 모자(직업 표시)
  const [hat, hatShade] = L.hat;
  if (L.hatKind === 'straw') {
    b.rect(5, Y - 1, 6, 3, hat).rect(5, Y + 1, 6, 1, '#b5463a');
    if (side) b.rect(3, Y + 2, 11, 1, hatShade);
    else b.rect(3, Y + 2, 10, 1, hatShade);
  } else if (L.hatKind === 'cap') {
    b.rect(4, Y, 8, 2, hat).rect(5, Y - 1, 6, 1, hat);
    if (dir === 'down') b.rect(5, Y + 2, 6, 1, hatShade);
    if (side) b.rect(11, Y + 2, 3, 1, hatShade);
  } else {
    b.rect(4, Y + 1, 8, 1, hat);
    if (dir !== 'down') b.set(dir === 'up' ? 11 : 3, Y + 2, hat).set(dir === 'up' ? 12 : 3, Y + 3, hatShade);
  }
  return b.outline(PAL.outline);
}

const charCache = new Map();
/** dir: down | up | left | right, frame: 0(서기) 1·2(걷기) */
export function characterSprite(look, dir, frame) {
  const key = `${look.key}|${dir}|${frame}`;
  let cv = charCache.get(key);
  if (!cv) {
    const buf = character(look, dir === 'left' || dir === 'right' ? 'side' : dir, frame);
    cv = (dir === 'left' ? buf.mirror() : buf).toCanvas();
    charCache.set(key, cv);
  }
  return cv;
}
