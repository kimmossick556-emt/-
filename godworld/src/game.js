// 게임 런타임: 세계(world) + 시간 제어 + 스냅샷 슬롯 + 되감기 기록 + 두뇌 스케줄러.
// world는 순수 데이터, game은 그 데이터를 굴리는 런타임 상태다.
import { CONFIG } from './config.js';
import { createWorld, stepWorld } from './sim/world.js';
import { BrainScheduler } from './brain/scheduler.js';
import { MockBrain } from './brain/mockBrain.js';

const S = CONFIG.sim;

export const cloneWorld = (world) => structuredClone(world);

/**
 * @param {object} o
 * @param {number} [o.seed]
 * @param {number} [o.villagers]
 * @param {{decide(input):Promise<{text:string,model:string}>, kind?:string}} [o.brain]
 * @param {() => number} [o.clock] 실제 시간(ms). 테스트에서 가짜 시계를 넣는다
 * @param {{load():any, save(slots):void}} [o.storage] 스냅샷 슬롯 영구 저장소(브라우저: localStorage)
 */
export function createGame({ seed = 1, villagers = 1, brain = new MockBrain(), clock = () => Date.now(), storage = null } = {}) {
  const game = {
    world: createWorld({ seed, villagers }),
    time: { paused: false, speed: 1, acc: 0 },
    slots: Array(S.snapshotSlots).fill(null),
    checkpoints: [],
    epoch: 0,
    clock,
    storage,
    scheduler: new BrainScheduler({ brain, clock }),
  };
  const saved = storage?.load?.();
  if (Array.isArray(saved)) saved.slice(0, S.snapshotSlots).forEach((s, i) => (game.slots[i] = s ?? null));
  pushCheckpoint(game);
  return game;
}

function pushCheckpoint(game) {
  const cps = game.checkpoints;
  if (cps.length && cps[cps.length - 1].tick === game.world.tick) return;
  cps.push({ tick: game.world.tick, data: cloneWorld(game.world) });
  if (cps.length > S.checkpointKeep) cps.splice(0, cps.length - S.checkpointKeep);
}

// 틱을 n번 진행(일시정지와 무관하게 강제로 굴린다: 테스트·내부용)
export function stepGame(game, n = 1) {
  for (let i = 0; i < n; i++) {
    stepWorld(game.world);
    if (game.world.tick % S.checkpointEvery === 0) pushCheckpoint(game);
    game.scheduler.update(game);
  }
}

// 실제 경과 시간만큼 배속을 반영해 진행. 진행한 틱 수를 돌려준다
export function advance(game, realDtMs) {
  if (game.time.paused) return 0;
  game.time.acc += (realDtMs / 1000) * S.ticksPerSecond * game.time.speed;
  const n = Math.min(Math.floor(game.time.acc), S.maxStepsPerFrame);
  game.time.acc = Math.min(game.time.acc - n, 1); // 너무 밀리면 따라잡지 않고 버린다
  stepGame(game, n);
  return n;
}

// 세계를 통째로 교체(불러오기·되감기). 기다리던 AI 응답은 버려진다
export function replaceWorld(game, data) {
  game.world = cloneWorld(data);
  game.epoch++;
  game.time.acc = 0;
  game.scheduler.onEpochChange();
}

export function persistSlots(game) {
  game.storage?.save?.(game.slots);
}
