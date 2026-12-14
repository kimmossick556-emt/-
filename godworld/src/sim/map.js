// 64×64 타일 맵: 타입 정의, 마을 생성, 조회 도우미.
// 타일 종류는 설계대로 6가지(풀·숲·물·산·밭·집)만 쓴다.
// 길·광장·다리·우물 같은 마을 꾸밈은 별도 deco 층에 두고, 길 위는 조금 빨리 걷는 것 말고는 규칙에 영향이 없다.
import { CONFIG } from '../config.js';
import { nextRandom } from './rng.js';

export const TILE = { GRASS: 0, FOREST: 1, WATER: 2, MOUNTAIN: 3, FARM: 4, HOUSE: 5 };
export const TILE_NAMES = ['풀밭', '숲', '물', '산', '밭', '집'];
export const DECO = { NONE: 0, ROAD: 1, PLAZA: 2, BRIDGE: 3, WELL: 4, LAMP: 5, FLOWER: 6, CRATE: 7, HAY: 8 };
const DECO_PLACE = { [DECO.ROAD]: '길', [DECO.PLAZA]: '광장', [DECO.BRIDGE]: '다리', [DECO.WELL]: '우물가', [DECO.LAMP]: '광장' };
export const MAP_SIZE = CONFIG.sim.mapSize;
export const MIN_STEP_COST = 0.8; // 길 위 한 칸 비용(A* 휴리스틱 기준)

export const idx = (x, y) => y * MAP_SIZE + x;
export const inBounds = (x, y) => x >= 0 && y >= 0 && x < MAP_SIZE && y < MAP_SIZE;
export const isPassableType = (t) => t !== TILE.WATER && t !== TILE.MOUNTAIN;
export const isRoadDeco = (d) => d === DECO.ROAD || d === DECO.PLAZA || d === DECO.BRIDGE || d === DECO.WELL || d === DECO.LAMP;

export const NEIGHBORS4 = [
  [1, 0],
  [-1, 0],
  [0, 1],
  [0, -1],
];

export function tileAt(world, x, y) {
  return inBounds(x, y) ? world.map.tiles[idx(x, y)] : -1;
}

export function decoAt(world, x, y) {
  return inBounds(x, y) ? world.map.deco[idx(x, y)] : DECO.NONE;
}

export function isPassable(world, x, y) {
  return inBounds(x, y) && isPassableType(world.map.tiles[idx(x, y)]);
}

// 한 칸 들어가는 비용: 숲 2, 길 0.8, 나머지 1
export function stepCost(world, x, y) {
  const i = idx(x, y);
  if (world.map.tiles[i] === TILE.FOREST) return 2;
  return isRoadDeco(world.map.deco[i]) ? MIN_STEP_COST : 1;
}

// 사람이 부르는 장소 이름(길·광장·다리는 꾸밈 층 이름을 쓴다)
export function placeLabel(world, x, y) {
  const name = DECO_PLACE[decoAt(world, x, y)];
  return name ?? TILE_NAMES[tileAt(world, x, y)] ?? '?';
}

export function setTile(world, x, y, type) {
  if (!inBounds(x, y)) return false;
  const i = idx(x, y);
  world.map.tiles[i] = type;
  world.map.res[i] = initialRes(type);
  world.map.deco[i] = DECO.NONE;
  world.map.version++;
  return true;
}

export function isShore(world, x, y) {
  if (!isPassable(world, x, y)) return false;
  return NEIGHBORS4.some(([dx, dy]) => tileAt(world, x + dx, y + dy) === TILE.WATER);
}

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

// 자연 지형: 가장자리로 갈수록 높아져 산이 테두리를 두르고, 안쪽은 풀밭·숲·호수
function naturalTerrain(rng) {
  const e1 = valueNoise(rng, 16);
  const e2 = valueNoise(rng, 6);
  const m1 = valueNoise(rng, 10);
  const elev = new Float64Array(MAP_SIZE * MAP_SIZE);
  for (let y = 0; y < MAP_SIZE; y++)
    for (let x = 0; x < MAP_SIZE; x++) {
      const edge = Math.min(x, y, MAP_SIZE - 1 - x, MAP_SIZE - 1 - y);
      const i = idx(x, y);
      elev[i] = e1[i] * 0.7 + e2[i] * 0.3 + Math.max(0, (7 - edge) / 7) * 0.45;
    }
  const waterLine = quantile(elev, 0.07);
  const mountainLine = quantile(elev, 0.88);
  const forestLine = quantile(m1, 0.6);
  const tiles = new Array(MAP_SIZE * MAP_SIZE);
  for (let i = 0; i < tiles.length; i++) {
    if (elev[i] < waterLine) tiles[i] = TILE.WATER;
    else if (elev[i] > mountainLine) tiles[i] = TILE.MOUNTAIN;
    else if (m1[i] > forestLine) tiles[i] = TILE.FOREST;
    else tiles[i] = TILE.GRASS;
  }
  return tiles;
}

/** 시드 하나로 마을이 있는 세계 지도를 만든다 */
export function generateMap(seed) {
  const rng = { rngState: seed >>> 0 };
  const rand = () => nextRandom(rng);
  const tiles = naturalTerrain(rng);
  const deco = new Array(MAP_SIZE * MAP_SIZE).fill(DECO.NONE);
  const c = { x: 32 + Math.floor(rand() * 7) - 3, y: 31 + Math.floor(rand() * 5) - 2 };
  const ok = (x, y) => inBounds(x, y);
  const setT = (x, y, t) => ok(x, y) && (tiles[idx(x, y)] = t);
  const setD = (x, y, d) => ok(x, y) && (deco[idx(x, y)] = d);
  const tAt = (x, y) => (ok(x, y) ? tiles[idx(x, y)] : -1);
  const dAt = (x, y) => (ok(x, y) ? deco[idx(x, y)] : -1);

  // 1) 마을 터 닦기: 중심 반경 약 12칸을 풀밭으로, 가장자리에는 나무 몇 그루를 남긴다
  for (let y = 0; y < MAP_SIZE; y++)
    for (let x = 0; x < MAP_SIZE; x++) {
      const d = Math.hypot(x - c.x, y - c.y) + (rand() - 0.5) * 3;
      if (d >= 12.5) continue;
      const keepTree = tAt(x, y) === TILE.FOREST && d > 7 && rand() < 0.18;
      if (!keepTree) setT(x, y, TILE.GRASS);
    }

  // 2) 강: 지도 위에서 아래로 굽이쳐 흐르고, 마을 옆을 지난다
  const side = c.x < MAP_SIZE / 2 ? 1 : -1;
  const p1 = rand() * Math.PI * 2;
  const p2 = rand() * Math.PI * 2;
  let prev = null;
  for (let y = 0; y < MAP_SIZE; y++) {
    const x = Math.round(c.x + side * 15 + 3 * Math.sin(y / 8 + p1) + 1.5 * Math.sin(y / 3.3 + p2));
    const from = prev === null ? x : Math.min(prev, x);
    const to = prev === null ? x : Math.max(prev, x);
    for (let xx = from; xx <= to + 1; xx++) setT(xx, y, TILE.WATER);
    prev = x;
  }

  // 3) 광장과 우물, 네 갈래 큰길(강을 만나면 다리를 놓는다)
  for (let dy = -2; dy <= 2; dy++)
    for (let dx = -2; dx <= 2; dx++) {
      setT(c.x + dx, c.y + dy, TILE.GRASS);
      setD(c.x + dx, c.y + dy, DECO.PLAZA);
    }
  setD(c.x, c.y, DECO.WELL);
  for (const [dx, dy] of [
    [-2, -2],
    [2, -2],
    [-2, 2],
    [2, 2],
  ])
    setD(c.x + dx, c.y + dy, DECO.LAMP);

  const arms = [
    [side, 0, 21],
    [-side, 0, 13],
    [0, -1, 13],
    [0, 1, 12],
  ];
  for (const [dx, dy, len] of arms) {
    for (let k = 3; k <= len; k++) {
      const x = c.x + dx * k;
      const y = c.y + dy * k;
      if (!ok(x, y) || tAt(x, y) === TILE.MOUNTAIN) break;
      if (tAt(x, y) === TILE.WATER) {
        let n = 0;
        while (tAt(x + dx * n, y + dy * n) === TILE.WATER && n < 6) n++;
        const after = tAt(x + dx * n, y + dy * n);
        if (n >= 6 || after === TILE.MOUNTAIN || after === -1) break;
        for (let j = 0; j < n; j++) {
          setT(x + dx * j, y + dy * j, TILE.GRASS);
          setD(x + dx * j, y + dy * j, DECO.BRIDGE);
        }
        k += n - 1;
        continue;
      }
      setT(x, y, TILE.GRASS);
      setD(x, y, DECO.ROAD);
    }
  }

  // 4) 밭 두 곳(남서·남동)
  const fields = [
    { x0: c.x - 10, y0: c.y + 3 },
    { x0: c.x + 6, y0: c.y + 3 },
  ];
  for (const f of fields)
    for (let y = f.y0; y < f.y0 + 3; y++)
      for (let x = f.x0; x < f.x0 + 5; x++) if (dAt(x, y) === DECO.NONE) setT(x, y, TILE.FARM);

  // 5) 집: 큰길을 따라 늘어선다(문은 남쪽)
  const spots = [
    [-5, -2],
    [5, -2],
    [-9, -2],
    [9, -2],
    [-2, -6],
    [2, -6],
    [-2, -10],
    [2, -10],
    [-2, 7],
    [2, 7],
    [-2, 10],
    [2, 10],
  ];
  const houses = [];
  for (const [dx, dy] of spots) {
    const x = c.x + dx;
    const y = c.y + dy;
    if (!ok(x, y) || !ok(x, y + 1) || tAt(x, y) !== TILE.GRASS || dAt(x, y) !== DECO.NONE) continue;
    setT(x, y, TILE.HOUSE);
    houses.push({ x, y });
  }
  if (!houses.length) {
    setT(c.x, c.y - 3, TILE.HOUSE);
    houses.push({ x: c.x, y: c.y - 3 });
  }

  // 6) 집 문 앞·밭 입구에서 가장 가까운 길까지 오솔길을 낸다
  const connect = (sx, sy) => {
    if (!ok(sx, sy) || tAt(sx, sy) !== TILE.GRASS) return;
    const seen = new Map([[idx(sx, sy), -1]]);
    const queue = [idx(sx, sy)];
    while (queue.length) {
      const cur = queue.shift();
      const cx = cur % MAP_SIZE;
      const cy = (cur / MAP_SIZE) | 0;
      if (isRoadDeco(deco[cur]) && cur !== idx(sx, sy)) {
        for (let p = seen.get(cur); p !== -1; p = seen.get(p)) if (deco[p] === DECO.NONE) deco[p] = DECO.ROAD;
        if (deco[idx(sx, sy)] === DECO.NONE) deco[idx(sx, sy)] = DECO.ROAD;
        return;
      }
      for (const [dx, dy] of NEIGHBORS4) {
        const nx = cx + dx;
        const ny = cy + dy;
        const ni = idx(nx, ny);
        if (!ok(nx, ny) || seen.has(ni) || tAt(nx, ny) !== TILE.GRASS) continue;
        seen.set(ni, cur);
        queue.push(ni);
      }
    }
  };
  houses.forEach((h) => connect(h.x, h.y + 1));
  for (const f of fields) connect(f.x0 + 2, f.y0 - 1);

  // 7) 작은 꾸밈: 집 양옆 꽃밭, 일부 집 앞 나무통, 밭 옆 건초더미
  const free = (x, y) => tAt(x, y) === TILE.GRASS && dAt(x, y) === DECO.NONE;
  for (const h of houses) {
    for (const dx of [-1, 1]) if (free(h.x + dx, h.y) && rand() < 0.7) setD(h.x + dx, h.y, DECO.FLOWER);
    if (free(h.x + 1, h.y + 1) && rand() < 0.4) setD(h.x + 1, h.y + 1, DECO.CRATE);
  }
  for (const f of fields) if (free(f.x0 - 1, f.y0 + 1)) setD(f.x0 - 1, f.y0 + 1, DECO.HAY);

  houses.sort((a, b) => Math.abs(a.x - c.x) + Math.abs(a.y - c.y) - (Math.abs(b.x - c.x) + Math.abs(b.y - c.y)));
  const res = tiles.map(initialRes);
  return { size: MAP_SIZE, tiles, res, deco, version: 0, village: { ...c }, houses };
}
