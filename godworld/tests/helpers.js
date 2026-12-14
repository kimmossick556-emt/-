// 테스트용 도우미: 문자 그림으로 맵을 만든다(나머지 칸은 풀밭)
//   . 풀밭  T 숲  ~ 물  ^ 산  F 밭  H 집
import { createWorld } from '../src/sim/world.js';
import { TILE, setTile, idx } from '../src/sim/map.js';
import { spawnVillager } from '../src/sim/villager.js';

const CH = { '.': TILE.GRASS, T: TILE.FOREST, '~': TILE.WATER, '^': TILE.MOUNTAIN, F: TILE.FARM, H: TILE.HOUSE };

export function worldFromAscii(rows) {
  const world = createWorld({ seed: 7, villagers: 0 });
  world.map.tiles.fill(TILE.GRASS);
  world.map.res.fill(0);
  world.map.deco.fill(0);
  world.map.houses = [];
  rows.forEach((row, y) =>
    [...row].forEach((ch, x) => {
      setTile(world, x, y, CH[ch]);
      if (ch === 'H') world.map.houses.push({ x, y });
    }),
  );
  world.map.village = world.map.houses[0] ?? { x: 0, y: 0 };
  world.stock = { food: 10, wood: 0 };
  world.weather = 'sunny';
  world.log = [];
  return world;
}

export function addVillager(world, opts = {}) {
  return spawnVillager(world, {
    name: opts.name ?? '아린',
    job: opts.job ?? 'farmer',
    personality: opts.personality ?? '부지런하고 말수가 적다.',
    home: opts.home ?? world.map.houses[0],
    ...opts,
  });
}

export const resAt = (world, x, y) => world.map.res[idx(x, y)];

// 수동으로 응답 시점을 조절할 수 있는 가짜 두뇌
export class ManualBrain {
  constructor() {
    this.kind = 'test';
    this.calls = [];
  }
  decide(input) {
    return new Promise((resolve) => this.calls.push({ input, resolve }));
  }
  reply(i, decision) {
    this.calls[i].resolve({ text: typeof decision === 'string' ? decision : JSON.stringify(decision), model: 'test' });
  }
}
