// 두뇌 입력 = 성격 + 관련 기억(2단계에서 상위 8개 검색) + 현재 관찰
import { timeOf, WEATHER, manhattan } from '../sim/common.js';
import { tileAt, TILE_NAMES } from '../sim/map.js';
import { ACTION_NAMES } from '../sim/actions.js';
import { jobName } from '../sim/villager.js';

const round = (n) => Math.round(n);

export function buildBrainInput(world, v) {
  const t = timeOf(world.tick);
  const nearby = world.villagers
    .filter((o) => o !== v && o.alive && manhattan(o, v) <= 8)
    .map((o) => ({ name: o.name, dist: manhattan(o, v), doing: o.plan ? o.plan.action : 'idle', affinity: v.relations[o.id] ?? 0 }));
  return {
    villager: {
      id: v.id,
      name: v.name,
      job: v.job,
      jobName: jobName(v.job),
      personality: v.personality,
      needs: { hunger: round(v.needs.hunger), fatigue: round(v.needs.fatigue), health: round(v.needs.health) },
      x: v.x,
      y: v.y,
      atHome: v.x === v.home.x && v.y === v.home.y,
      here: TILE_NAMES[tileAt(world, v.x, v.y)] ?? '?',
    },
    memories: [], // 2단계: 최신성+중요도+관련성 상위 8개
    observation: {
      tick: world.tick,
      time: t.text,
      isNight: t.isNight,
      weather: world.weather,
      stock: { food: Math.floor(world.stock.food), wood: Math.floor(world.stock.wood) },
      nearby,
      inbox: v.inbox.map((m) => ({ ...m })),
      lastResult: v.lastResult ? { ...v.lastResult } : null,
      current: v.plan ? { action: v.plan.action, label: v.plan.label } : null,
      reason: v.wantsThink ?? '계획 종료',
    },
  };
}

// 실제 LLM에게 줄 관찰 문장(모의 모드에서는 화면 표시용)
export function observationText(input) {
  const { villager: me, observation: o } = input;
  const lines = [
    `지금: ${o.time} (${o.isNight ? '밤' : '낮'}), 날씨 ${WEATHER[o.weather]?.name ?? o.weather}`,
    `나: ${me.name}, ${me.jobName}, 위치 (${me.x},${me.y}) ${me.here}${me.atHome ? '(집)' : ''}`,
    `몸 상태: 배고픔 ${me.needs.hunger}/100, 피로 ${me.needs.fatigue}/100, 건강 ${me.needs.health}/100`,
    `마을 창고: 식량 ${o.stock.food}, 나무 ${o.stock.wood}`,
    o.nearby.length
      ? `근처 주민: ${o.nearby.map((n) => `${n.name}(${n.dist}칸, ${ACTION_NAMES[n.doing] ?? '쉬는 중'})`).join(', ')}`
      : '근처 주민: 없음',
  ];
  if (o.current) lines.push(`하던 일: ${ACTION_NAMES[o.current.action]} → ${o.current.label}`);
  if (o.lastResult) lines.push(`직전 결과: ${o.lastResult.note}`);
  if (o.inbox.length) lines.push('새로 겪은 일:', ...o.inbox.map((m) => `- ${m.text}`));
  lines.push(`생각하는 이유: ${o.reason}`);
  return lines.join('\n');
}
