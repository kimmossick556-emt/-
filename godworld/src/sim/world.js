// 세계 상태와 틱 진행. world는 순수 JSON 데이터라서 그대로 복제·저장·되감기할 수 있다.
import { CONFIG } from '../config.js';
import { logEvent, timeOf, WEATHER } from './common.js';
import { generateMap, TILE } from './map.js';
import { nextRandom } from './rng.js';
import { spawnVillager, updateVillager } from './villager.js';

export { timeOf, darknessAt, logEvent, WEATHER } from './common.js';

const { startHour } = CONFIG.sim;

// 날씨 자연 변화(2시간마다)
const WEATHER_NEXT = {
  sunny: [
    ['sunny', 0.75],
    ['rain', 0.15],
    ['drought', 0.06],
    ['storm', 0.04],
  ],
  rain: [
    ['rain', 0.55],
    ['sunny', 0.35],
    ['storm', 0.1],
  ],
  storm: [
    ['storm', 0.3],
    ['rain', 0.45],
    ['sunny', 0.25],
  ],
  drought: [
    ['drought', 0.85],
    ['sunny', 0.15],
  ],
};

export const DEFAULT_RULES = {
  hungerRate: 1, // 배고픔 속도 배율
  moveSpeed: 1, // 이동 속도 배율
  resourceRegen: 1, // 자원 재생 배율
  death: true, // 죽음 허용
};

export function createWorld({ seed = 1, villagers = 1 } = {}) {
  const map = generateMap(seed);
  const world = {
    version: 1,
    seed,
    tick: startHour * 60,
    rngState: (seed * 2654435761) >>> 0,
    map: { size: map.size, tiles: map.tiles, res: map.res, deco: map.deco, version: 0, village: map.village, houses: map.houses },
    weather: 'sunny',
    stock: { food: 20, wood: 10 },
    rules: { ...DEFAULT_RULES },
    villagers: [],
    nextVillagerId: 1,
    log: [],
  };
  for (let i = 0; i < villagers; i++) spawnVillager(world);
  logEvent(world, `세계가 시작되었다 (시드 ${seed})`, 'world');
  return world;
}

function updateWeather(world) {
  if (world.tick % 120 !== 0) return;
  const table = WEATHER_NEXT[world.weather] ?? WEATHER_NEXT.sunny;
  let r = nextRandom(world);
  let next = table[table.length - 1][0];
  for (const [type, p] of table) {
    if (r < p) {
      next = type;
      break;
    }
    r -= p;
  }
  if (next !== world.weather) {
    world.weather = next;
    logEvent(world, `날씨가 ${WEATHER[next].name}(으)로 바뀌었다`, 'weather');
  }
}

function growResources(world) {
  const { tiles, res } = world.map;
  const night = timeOf(world.tick).isNight;
  const regen = world.rules.resourceRegen;
  const crop = 0.5 * WEATHER[world.weather].crop * (night ? 0.5 : 1) * regen;
  const wood = 0.2 * regen;
  for (let i = 0; i < tiles.length; i++) {
    if (tiles[i] === TILE.FARM) res[i] = Math.min(100, Math.round((res[i] + crop) * 100) / 100);
    else if (tiles[i] === TILE.FOREST) res[i] = Math.min(100, Math.round((res[i] + wood) * 100) / 100);
  }
}

export function stepWorld(world) {
  world.tick++;
  updateWeather(world);
  if (world.tick % 10 === 0) growResources(world);
  for (const v of world.villagers) if (v.alive) updateVillager(world, v);
}
