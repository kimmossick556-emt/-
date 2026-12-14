// 시간 권능: 일시정지, 배속, 스냅샷 저장/불러오기(저장 시점에서 다시 시작), 되감기
import { CONFIG } from '../config.js';
import { timeOf, logEvent } from '../sim/common.js';
import { cloneWorld, persistSlots, replaceWorld } from '../game.js';

const S = CONFIG.sim;

const slotError = (slot) =>
  Number.isInteger(slot) && slot >= 0 && slot < S.snapshotSlots ? null : `슬롯 번호는 0~${S.snapshotSlots - 1} 사이 정수여야 한다`;

export const timeCommands = {
  'time.pause': {
    label: '일시정지/재개',
    params: '{paused?: boolean} — 생략하면 전환',
    validate: (g, p) => (p.paused === undefined || typeof p.paused === 'boolean' ? null : 'paused는 true/false여야 한다'),
    apply(game, p) {
      game.time.paused = p.paused ?? !game.time.paused;
      game.time.acc = 0;
      return { paused: game.time.paused };
    },
  },

  'time.speed': {
    label: '배속',
    params: `{speed: ${S.minSpeed}~${S.maxSpeed} 정수}`,
    validate: (g, p) =>
      Number.isInteger(p.speed) && p.speed >= S.minSpeed && p.speed <= S.maxSpeed
        ? null
        : `배속은 ${S.minSpeed}~${S.maxSpeed} 사이 정수여야 한다`,
    apply(game, p) {
      game.time.speed = p.speed;
      return { speed: p.speed };
    },
  },

  'time.save': {
    label: '스냅샷 저장',
    params: `{slot: 0~${S.snapshotSlots - 1}}`,
    validate: (g, p) => slotError(p.slot),
    apply(game, p) {
      const w = game.world;
      game.slots[p.slot] = { tick: w.tick, timeText: timeOf(w.tick).text, savedAt: game.clock(), data: cloneWorld(w) };
      persistSlots(game);
      logEvent(w, `신이 세계를 슬롯 ${p.slot + 1}에 기록했다`, 'god');
      return { slot: p.slot, tick: w.tick };
    },
  },

  'time.load': {
    label: '저장 시점에서 다시 시작',
    params: `{slot: 0~${S.snapshotSlots - 1}}`,
    validate: (g, p) => slotError(p.slot) ?? (g.slots[p.slot] ? null : `슬롯 ${p.slot + 1}은(는) 비어 있다`),
    apply(game, p) {
      const from = game.world.tick;
      replaceWorld(game, game.slots[p.slot].data);
      // 다른 시간선의 되감기 기록은 버리고 불러온 시점부터 새로 쌓는다
      game.checkpoints = [{ tick: game.world.tick, data: cloneWorld(game.world) }];
      logEvent(game.world, `신이 슬롯 ${p.slot + 1}의 시점으로 세계를 되돌렸다`, 'god');
      return { slot: p.slot, from, tick: game.world.tick };
    },
  },

  'time.rewind': {
    label: '되감기',
    params: '{hours: 양수} 또는 {toTick: 정수}',
    validate(game, p) {
      const target = rewindTarget(game, p);
      if (target === null) return '되감을 시간(hours 또는 toTick)을 정확히 지정해야 한다';
      if (target >= game.world.tick) return '지금보다 과거로만 되감을 수 있다';
      if (!findCheckpoint(game, target)) {
        const oldest = game.checkpoints[0];
        const hrs = oldest ? Math.floor((game.world.tick - oldest.tick) / 60) : 0;
        return `기록이 남아 있는 건 최대 ${hrs}시간 전(${oldest ? timeOf(oldest.tick).text : '-'})까지다`;
      }
      return null;
    },
    apply(game, p) {
      const from = game.world.tick;
      const cp = findCheckpoint(game, rewindTarget(game, p));
      replaceWorld(game, cp.data);
      game.checkpoints = game.checkpoints.filter((c) => c.tick <= cp.tick);
      logEvent(game.world, `신이 시간을 되감았다 (${timeOf(from).text} → ${timeOf(cp.tick).text})`, 'god');
      return { from, tick: cp.tick };
    },
  },
};

function rewindTarget(game, p) {
  if (p.toTick !== undefined) return Number.isInteger(p.toTick) ? p.toTick : null;
  if (typeof p.hours === 'number' && Number.isFinite(p.hours) && p.hours > 0) return game.world.tick - Math.round(p.hours * 60);
  return null;
}

// target 이전(같거나 작은) 기록 중 가장 최근 것
function findCheckpoint(game, target) {
  for (let i = game.checkpoints.length - 1; i >= 0; i--) if (game.checkpoints[i].tick <= target) return game.checkpoints[i];
  return null;
}

// 되감기 가능한 범위(UI 표시용)
export function rewindRange(game) {
  const oldest = game.checkpoints[0];
  return oldest ? { oldestTick: oldest.tick, hours: Math.floor((game.world.tick - oldest.tick) / 60) } : { oldestTick: null, hours: 0 };
}
