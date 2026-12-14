// 64×64 타일 맵: 타입 정의, 생성, 조회 도우미.
import { CONFIG } from '../config.js';
import { nextRandom } from './rng.js';

export const TILE = { GRASS: 0, FOREST: 1, WATER: 2, MOUNTAIN: 3, FARM: 4, HOUSE: 5 };
export const TILE_NAMES = ['풀밭', '숲', '물', '산', '밭', '집'];
export const MAP_SIZE = CONFIG.sim.mapSize;

export const idx = (x, y) => y * MAP_SIZE + x;
export const inBounds = (x, y) => x >= 0 && y >= 0 && x < MAP_SIZE && y < MAP_SIZE;
export const isPassableType = (t) => t !== TILE.WATER && t !== TILE.MOUNTAIN;
export const moveCostOf = (t) => (t === TILE.FOREST ? 2 : 1);

export function tileAt(world, x, y) {
  return inBounds(x, y) ? world.map.tiles[idx(x, y)] : -1;
}

export function isPassable(world, x, y) {
  return inBounds(x, y) && isPassableType(world.map.tiles[idx(x, y)]);
}

export function setTile(world, x, y, type) {
  if (!inBounds(x, y)) return false;
  const i = idx(x, y);
  world.map.tiles[i] = type;
  world.map.res[i] = initialRes(type);
  world.map.version++;
  return true;
}

export function isShore(world, x, y) {
  if (!isPassable(world, x, y)) return false;
  return NEIGHBORS4.some(([dx, dy]) => tileAt(world, x + dx, y + dy) === TILE.WATER);
}

export const NEIGHBORS4 = [
  [1, 0],
  [-1, 0],
  [0, 1],
  [0, -1],
];

function initialRes(type) {
  if (type === TILE.FARM) return 60;
  if (type === TILE.FOREST) return 80;
  return 0;
}

// 값 노이즈: 격자점마다 난수를 두고 부드럽게 보간
function valueNoise(rng, cell) {
  const n = Math.ceil(MAP_SIZE / cell) + 2;
  const grid = Array.from({ length: n * n }, () => nextRandom(rng));
  const smooth = (t) => t * t * (3 - 2 * t);
  const out = new Float64Array(MAP_SIZE * MAP_SIZE);
  for (let y = 0; y < MAP_SIZE; y++) {
    for (let x = 0; x < MAP_SIZE; x++) {
      const gx = x / cell;
      const gy = y / cell;
      const x0 = Math.floor(gx);
      const y0 = Math.floor(gy);
      const tx = smooth(gx - x0);
      const ty = smooth(gy - y0);
      const v = (xx, yy) => grid[yy * n + xx];
      const a = v(x0, y0) * (1 - tx) + v(x0 + 1, y0) * tx;
      const b = v(x0, y0 + 1) * (1 - tx) + v(x0 + 1, y0 + 1) * tx;
      out[idx(x, y)] = a * (1 - ty) + b * ty;
    }
  }
  return out;
}

function quantile(values, q) {
  const sorted = Array.from(values).sort((a, b) => a - b);
  return sorted[Math.min(sorted.length - 1, Math.floor(q * sorted.length))];
}

// 통행 가능한 땅의 연결 덩어리 중 가장 큰 것을 찾는다
function largestLandComponent(tiles) {
  const comp = new Int32Array(tiles.length).fill(-1);
  let best = -1;
  let bestSize = 0;
  let id = 0;
  for (let start = 0; start < tiles.length; start++) {
    if (comp[start] !== -1 || !isPassableType(tiles[start])) continue;
    const queue = [start];
    comp[start] = id;
    let size = 0;
    while (queue.length) {
      const cur = queue.pop();
      size++;
      const cx = cur % MAP_SIZE;
      const cy = (cur / MAP_SIZE) | 0;
      for (const [dx, dy] of NEIGHBORS4) {
        const nx = cx + dx;
        const ny = cy + dy;
        if (!inBounds(nx, ny)) continue;
        const ni = idx(nx, ny);
        if (comp[ni] === -1 && isPassableType(tiles[ni])) {
          comp[ni] = id;
          queue.push(ni);
        }
      }
    }
    if (size > bestSize) {
      bestSize = size;
      best = id;
    }
    id++;
  }
  return { comp, best };
}

export function generateMap(seed) {
  const rng = { rngState: seed >>> 0 };
  const e1 = valueNoise(rng, 16);
  const e2 = valueNoise(rng, 6);
  const m1 = valueNoise(rng, 10);
  const elev = e1.map((v, i) => v * 0.7 + e2[i] * 0.3);

  // 분위수로 경계를 정해 어떤 시드에서도 지형 비율이 비슷하게 나온다
  const waterLine = quantile(elev, 0.16);
  const mountainLine = quantile(elev, 0.9);
  const forestLine = quantile(m1, 0.66);

  const tiles = new Array(MAP_SIZE * MAP_SIZE);
  for (let i = 0; i < tiles.length; i++) {
    if (elev[i] < waterLine) tiles[i] = TILE.WATER;
    else if (elev[i] > mountainLine) tiles[i] = TILE.MOUNTAIN;
    else if (m1[i] > forestLine) tiles[i] = TILE.FOREST;
    else tiles[i] = TILE.GRASS;
  }

  // 마을 자리: 가장 큰 땅덩어리 안에서 맵 중앙에 가깝고 주변이 넓게 트인 곳
  const { comp, best } = largestLandComponent(tiles);
  const c = MAP_SIZE / 2;
  let village = null;
  let bestScore = Infinity;
  for (let y = 5; y < MAP_SIZE - 5; y++) {
    for (let x = 5; x < MAP_SIZE - 5; x++) {
      if (comp[idx(x, y)] !== best) continue;
      let open = 0;
      for (let dy = -4; dy <= 4; dy++)
        for (let dx = -4; dx <= 4; dx++) if (isPassableType(tiles[idx(x + dx, y + dy)])) open++;
      if (open < 72) continue;
      const score = Math.abs(x - c) + Math.abs(y - c);
      if (score < bestScore) {
        bestScore = score;
        village = { x, y };
      }
    }
  }
  if (!village) village = { x: c, y: c };

  // 마을 주변 숲을 개간하고 집과 밭을 놓는다
  for (let dy = -4; dy <= 4; dy++)
    for (let dx = -4; dx <= 4; dx++) {
      const i = idx(village.x + dx, village.y + dy);
      if (tiles[i] === TILE.FOREST) tiles[i] = TILE.GRASS;
    }
  const houses = [];
  for (const [dx, dy] of [
    [-2, -2],
    [0, -3],
    [2, -2],
  ]) {
    const i = idx(village.x + dx, village.y + dy);
    if (tiles[i] === TILE.GRASS) {
      tiles[i] = TILE.HOUSE;
      houses.push({ x: village.x + dx, y: village.y + dy });
    }
  }
  if (!houses.length) {
    tiles[idx(village.x, village.y)] = TILE.HOUSE;
    houses.push({ ...village });
  }
  for (let dy = 2; dy <= 4; dy++)
    for (let dx = -1; dx <= 1; dx++) {
      const i = idx(village.x + dx, village.y + dy);
      if (tiles[i] === TILE.GRASS) tiles[i] = TILE.FARM;
    }

  const res = tiles.map(initialRes);
  return { size: MAP_SIZE, tiles, res, version: 0, village, houses };
}
